"""Generate an editorial draft from a local JSON request."""

import argparse
import json
import os
from functools import partial
from pathlib import Path

from jsonschema import ValidationError
from openai import APIStatusError, OpenAIError

from .generation_models import GenerationInput
from .llm import request_json
from .workflow import CONTENT_TYPES, build_workflow


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("content_type", choices=CONTENT_TYPES)
    parser.add_argument("input", type=Path)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL"))
    args = parser.parse_args()

    try:
        request = GenerationInput.model_validate_json(args.input.read_text(encoding="utf-8"))

        workflow = build_workflow(partial(request_json, args.model))
        result = workflow.invoke({
            "content_type": args.content_type,
            "request": request,
        })
    except APIStatusError as error:
        details = [f"HTTP {error.status_code}"]
        if error.code:
            details.append(f"code: {error.code}")
        if error.param:
            details.append(f"parameter: {error.param}")
        parser.error(f"Model API request failed ({', '.join(details)})")
    except OpenAIError as error:
        parser.error(f"Model API request failed ({type(error).__name__})")
    except ValidationError as error:
        parser.error(f"The news response failed schema validation: {error.validator}")
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(json.dumps(result["response"], indent=2))


if __name__ == "__main__":
    main()
