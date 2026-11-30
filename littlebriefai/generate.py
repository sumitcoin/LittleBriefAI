"""Generate an editorial draft from a local JSON request."""

import argparse
import json
import os
from functools import partial
from pathlib import Path

from jsonschema import ValidationError
from openai import APIStatusError, OpenAIError

# A leading dot imports from the same package, like referencing a neighboring Java class.
from .generation_models import GenerationInput
from .llm import request_json
from .workflow import CONTENT_TYPES, build_workflow


def main() -> None:
    # argparse turns command-line strings into named values and validates the content type.
    # The model option uses OPENAI_MODEL when the caller leaves out --model.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("content_type", choices=CONTENT_TYPES)
    parser.add_argument("input", type=Path)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL"))
    args = parser.parse_args()

    try:
        # Deserialize and validate the file in one call, similar to Jackson plus Bean Validation.
        request = GenerationInput.model_validate_json(args.input.read_text(encoding="utf-8"))

        # Bind the model name now. The workflow supplies the remaining two arguments later.
        # This is like passing (instructions, payload) -> requestJson(model, instructions, payload).
        workflow = build_workflow(partial(request_json, args.model))
        result = workflow.invoke({
            "content_type": args.content_type,
            "request": request,
        })
    except APIStatusError as error:
        # Report the status and structured diagnostics. The raw API message can contain sensitive data.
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

    # dumps serializes a Python object to a JSON string. print writes that string to stdout.
    print(json.dumps(result["response"], indent=2))


# Python runs this block for `python -m littlebriefai.generate`. An import only loads the definitions.
if __name__ == "__main__":
    main()
