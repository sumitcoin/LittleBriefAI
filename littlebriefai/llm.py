"""Send one JSON generation request to the OpenAI Responses API."""

import os

from openai import OpenAI


def request_json(model: str | None, instructions: str, payload: str) -> str:
    # str | None means the caller can pass a string or None, Python's equivalent of Java's null.
    # The API key comes from the current process environment, like System.getenv in Java.
    if not model:
        raise ValueError("Set OPENAI_MODEL or pass --model")
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Set OPENAI_API_KEY")

    # A with block manages cleanup like Java's try-with-resources.
    with OpenAI(timeout=45.0) as client:
        # instructions carries the workflow's rules. input carries the actual request and sources.
        # JSON mode asks for a JSON object. The workflow checks its schema after this call.
        result = client.responses.create(
            model=model,
            instructions=instructions,
            input=f"Return one JSON object for this request.\n\n{payload}",
            text={"format": {"type": "json_object"}},
            max_output_tokens=2000,
            store=False,
        )

    # An HTTP success can still contain an incomplete response or no usable output text.
    if result.status != "completed" or not result.output_text:
        raise ValueError("The model did not return a complete JSON response")
    return result.output_text
