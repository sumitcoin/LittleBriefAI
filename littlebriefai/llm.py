"""Send one JSON generation request to the OpenAI Responses API."""

import os

from openai import OpenAI


def request_json(model: str | None, instructions: str, payload: str) -> str:
    if not model:
        raise ValueError("Set OPENAI_MODEL or pass --model")
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Set OPENAI_API_KEY")

    with OpenAI(timeout=45.0) as client:
        result = client.responses.create(
            model=model,
            instructions=instructions,
            input=f"Return one JSON object for this request.\n\n{payload}",
            text={"format": {"type": "json_object"}},
            max_output_tokens=2000,
            store=False,
        )

    if result.status != "completed" or not result.output_text:
        raise ValueError("The model did not return a complete JSON response")
    return result.output_text
