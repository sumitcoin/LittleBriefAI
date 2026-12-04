"""Prepare an image and provenance record for an existing editorial draft."""

import argparse
import base64
import hashlib
import io
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from openai import APIStatusError, OpenAI, OpenAIError
from PIL import Image

from .image_sources import download_image, search_commons


FORMATS = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}


def describe_image(data: bytes) -> dict:
    # Inspect the actual file bytes. A URL suffix or API MIME field alone can be wrong.
    # BytesIO wraps bytes as an in-memory stream, like Java's ByteArrayInputStream.
    # Pillow reads the dimensions and checks the file before we save it.
    with Image.open(io.BytesIO(data)) as image:
        width, height = image.size
        if image.format not in FORMATS or width * height > 24_000_000:
            raise ValueError("Unsupported image format or dimensions")
        extension, mime = FORMATS[image.format]
        image.verify()
    # The hash identifies the exact bytes saved with the metadata, like a Java MessageDigest.
    return {
        "filename": f"image.{extension}",
        "mime_type": mime,
        "width": width,
        "height": height,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def generate_illustration(query: str, model: str) -> tuple[bytes, dict]:
    # Return two related values as a tuple. A Java implementation might use a record for this.
    # Keep the query in the prompt so the illustration and its provenance can be reviewed together.
    prompt = (
        "Create a child-friendly editorial illustration about the subject below. "
        "Use a clearly stylized drawing, without text, logos, graphic details, or recognizable real people. "
        "Illustrate the general topic without depicting a specific real event as it happened. "
        f"Subject: {query}"
    )
    with OpenAI(timeout=120.0, max_retries=0) as client:
        result = client.images.generate(model=model, prompt=prompt, size="1024x1024", n=1)
    # The SDK returns Base64 text. Decode that text back to the image's original bytes.
    if not result.data or not result.data[0].b64_json:
        raise ValueError("The image API returned no illustration")
    return base64.b64decode(result.data[0].b64_json, validate=True), {
        "provider": "OpenAI",
        "model": model,
        "request_id": result._request_id,
        "prompt": prompt,
        "source_url": None,
        "license": None,
        "license_url": None,
        "rights_status": "generated_output_review_required",
        "label": "AI-generated illustration",
        "attribution": "AI-generated illustration using OpenAI",
    }


def prepare_image(client: httpx.Client, query: str, image_model: str | None) -> tuple[bytes | None, dict]:
    # Search results can be skipped independently when a file is unavailable or unreadable.
    try:
        for candidate in search_commons(client, query):
            try:
                data = download_image(client, candidate["asset_url"])
                details = describe_image(data)
            except (httpx.HTTPError, OSError, ValueError, Image.DecompressionBombError):
                continue
            # Inside a dict, ** copies entries from another dict, like Map.putAll in Java.
            return data, {**candidate, **details, "kind": "repository_image"}
    except httpx.HTTPStatusError as error:
        # Distinguish a failed lookup from a successful search with zero eligible results.
        return None, {"reason": f"Wikimedia Commons search returned HTTP {error.response.status_code}."}
    except (httpx.HTTPError, ValueError) as error:
        return None, {"reason": f"Wikimedia Commons search failed ({type(error).__name__})"}

    reason = "No Commons image passed the license, attribution, and file checks."
    # A model name opts into paid fallback. None leaves the draft with a review reason.
    if not image_model:
        return None, {"reason": reason}

    data, provenance = generate_illustration(query, image_model)
    return data, {**provenance, **describe_image(data), "kind": "ai_illustration", "fallback_reason": reason}


def main() -> None:
    # 1. Read the draft path, destination, and optional search or model settings.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--query", help="Visual search phrase, such as 'rain garden at a school'")
    parser.add_argument("--image-model", default=os.getenv("OPENAI_IMAGE_MODEL"),
                        help="Enable the paid illustration fallback with this model")
    args = parser.parse_args()

    try:
        # 2. Read the draft and choose a visual query. Python's or returns the first truthy value.
        # utf-8-sig accepts UTF-8 files with the optional BOM some editors add.
        draft_bytes = args.draft.read_bytes()
        draft = json.loads(draft_bytes.decode("utf-8-sig"))
        if not isinstance(draft, dict) or draft.get("status") != "draft":
            raise ValueError("Supply a draft JSON file with status 'draft'")
        query = args.query or draft.get("title") or draft.get("question") or draft.get("topic")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Provide a draft title or a visual search phrase using --query")
        if args.output_dir.exists():
            raise ValueError("Choose a new output directory")

        contact = os.getenv("WIKIMEDIA_CONTACT", "").strip()
        user_agent = f"LittleBriefAI/0.1 ({contact})" if contact else "LittleBriefAI/0.1"
        # 3. Search for an image. The with block closes the HTTP client like try-with-resources.
        with httpx.Client(timeout=20, headers={"User-Agent": user_agent}) as client:
            data, metadata = prepare_image(client, query.strip(), args.image_model)

        # 4. Save the review record beside the image. The draft hash links the exact input file.
        metadata.update({
            "review_status": "needs_review",
            "query": query.strip(),
            "draft_sha256": hashlib.sha256(draft_bytes).hexdigest(),
            "recorded_at": datetime.now(UTC).isoformat(),
        })
        args.output_dir.parent.mkdir(parents=True, exist_ok=True)
        record = args.output_dir / "image.json"
        # Stage both files in a temporary directory, then rename the bundle into place together.
        with TemporaryDirectory(dir=args.output_dir.parent) as temporary:
            bundle = Path(temporary) / "bundle"
            bundle.mkdir()
            if data is not None:
                (bundle / metadata["filename"]).write_bytes(data)
            (bundle / record.name).write_text(
                json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            bundle.rename(args.output_dir)
    # Convert failures into CLI errors with a useful status and without the raw API response.
    except APIStatusError as error:
        parser.error(f"Image API request failed (HTTP {error.status_code}, code: {error.code})")
    except OpenAIError as error:
        parser.error(f"Image API request failed ({type(error).__name__})")
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        parser.error(str(error))

    print(record)


if __name__ == "__main__":
    main()
