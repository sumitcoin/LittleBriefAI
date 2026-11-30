"""Validate a news response against its schema and original input."""

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError


def validate_response_context(source_input: dict, response: dict) -> None:
    # The schema checks each document's shape. These rules compare the response with the request.
    if response["age_band"] != source_input["age_band"] or response["topic"] != source_input["topic"]:
        raise ValueError("The response must match the requested age band and topic")

    # Collect the supplied IDs and flatten the citations across claims into a second set.
    # dict.get(key, default) is like Map.getOrDefault. A review response can have no claims.
    supplied_ids = {source["id"] for source in source_input["sources"]}
    cited_ids = {source_id for claim in response.get("claims", []) for source_id in claim["source_ids"]}
    # Set subtraction gives the cited IDs missing from the input, like removeAll on a Java copy.
    unknown_ids = cited_ids - supplied_ids
    if unknown_ids:
        raise ValueError(f"Unknown source IDs: {', '.join(sorted(unknown_ids))}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_input", type=Path)
    parser.add_argument("response", type=Path)
    parser.add_argument("--schema", type=Path, default=Path("schemas/news_brief.schema.json"))
    args = parser.parse_args()

    try:
        source_input = json.loads(args.source_input.read_text(encoding="utf-8"))
        response = json.loads(args.response.read_text(encoding="utf-8"))
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
        # Start with the JSON structure so the later checks can rely on the required fields.
        Draft202012Validator(schema).validate(response)
        validate_response_context(source_input, response)
    except (OSError, ValueError, KeyError, TypeError, ValidationError) as error:
        parser.error(str(error))

    print(f"Valid news response ({response['status']})")


if __name__ == "__main__":
    main()
