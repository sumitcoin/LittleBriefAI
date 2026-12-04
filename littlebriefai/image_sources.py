"""Search Wikimedia Commons and screen candidates using repository metadata."""

import html
import re
from urllib.parse import urlsplit

import httpx


COMMONS_API = "https://commons.wikimedia.org/w/api.php"
# This allowlist maps accepted license names to their expected Creative Commons URLs.
LICENSES = {
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
}
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_BYTES = 12 * 1024 * 1024


def trusted_url(url: str, host: str) -> bool:
    # Compare the parsed host as a whole. A URL containing the trusted name can still point elsewhere.
    parts = urlsplit(url)
    return parts.scheme == "https" and parts.netloc == host


def screen_candidate(page: dict) -> dict | None:
    # Commons embeds HTML in these fields. Save plain text for the editorial record.
    # next(iterator, default) takes the first item and uses the default if nothing is available.
    info = next(iter(page.get("imageinfo", [])), {})
    metadata = info.get("extmetadata", {})

    def field(name: str) -> str:
        value = metadata.get(name, {}).get("value", "")
        return " ".join(html.unescape(re.sub(r"<[^>]*>", "", value)).split())

    # 1. Check that the reported license name and URL agree and screen for extra restrictions.
    license_name = field("LicenseShortName")
    license_url = field("LicenseUrl")
    canonical_url = LICENSES.get(license_name)
    if not canonical_url or license_url.rstrip("/") != canonical_url.rstrip("/"):
        return None
    if field("Restrictions") or field("Permission") or field("NonFree").lower() in {"true", "yes", "1"}:
        return None

    # 2. Use the requested attribution when supplied. Otherwise use the creator from the file page.
    creator = field("Artist")
    credit = field("Attribution") or creator
    if license_name == "CC BY 4.0" and (
        not credit or credit.casefold() in {"unknown", "unknown author", "anonymous"}
    ):
        return None

    # 3. Check both destinations and the advertised file type and size before downloading.
    asset_url = info.get("url", "")
    source_url = info.get("descriptionurl", "")
    if not trusted_url(asset_url, "upload.wikimedia.org") or not trusted_url(source_url, "commons.wikimedia.org"):
        return None
    if info.get("mime") not in IMAGE_TYPES or not 0 < info.get("size", 0) <= MAX_BYTES:
        return None

    # 4. Assemble the source and credit for the editor. The draft still needs editorial review.
    title = page["title"].removeprefix("File:")
    attribution = " | ".join(filter(None, (title, credit, source_url, license_name, canonical_url)))
    return {
        "provider": "Wikimedia Commons",
        "source_url": source_url,
        "asset_url": asset_url,
        "source_revision": info.get("timestamp"),
        "title": title,
        "creator": creator or None,
        "license": license_name,
        "license_url": canonical_url,
        "attribution": attribution,
        "rights_status": "repository_metadata_checked",
    }


def search_commons(client: httpx.Client, query: str):
    # Ask Commons for search results and each result's image metadata in the same request.
    response = client.get(COMMONS_API, params={
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,  # MediaWiki namespace 6 contains files.
        "gsrlimit": 8,
        "prop": "imageinfo",
        "iiprop": "url|mime|size|timestamp|extmetadata",
        "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|Attribution|Restrictions|Permission|NonFree",
        "format": "json",
        "formatversion": 2,
    })
    response.raise_for_status()
    result = response.json()
    if "error" in result:
        raise ValueError("Wikimedia Commons returned a search error")

    # The lambda is a sort key, like Comparator.comparing in Java.
    # yield hands back one eligible candidate at a time and resumes when the caller requests another.
    for page in sorted(result.get("query", {}).get("pages", []), key=lambda item: item.get("index", 0)):
        candidate = screen_candidate(page)
        if candidate:
            yield candidate


def download_image(client: httpx.Client, url: str) -> bytes:
    # Stream the original raster image so metadata and attribution describe the saved file.
    data = bytearray()
    with client.stream("GET", url) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes(chunk_size=64 * 1024):
            data.extend(chunk)
            # Enforce the limit on the actual response as well as the advertised file size.
            if len(data) > MAX_BYTES:
                raise ValueError("Repository image exceeds the download size limit")
    return bytes(data)
