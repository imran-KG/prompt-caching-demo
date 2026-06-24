"""Bedrock chain with prompt caching — uses boto3 directly to preserve raw cache metrics.

ChatBedrock normalises usage fields (renaming them to prompt_tokens/completion_tokens)
and strips the cache-specific fields. We use boto3 so we get the unmodified response
body, including cache_creation_input_tokens and cache_read_input_tokens.
"""

import json

import boto3

from app import config


def _get_client():
    """Build a bedrock-runtime client, honouring AWS_PROFILE when set."""
    session = boto3.Session(
        profile_name=config.AWS_PROFILE,  # None → boto3 uses default credential chain
        region_name=config.AWS_REGION,
    )
    return session.client("bedrock-runtime")


def load_system_prompt() -> str:
    """Read the static system prompt file and return its content as a string."""
    with open(config.SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def ask(question: str) -> dict:
    """Send a question to Bedrock with the system prompt cached, return token usage."""

    system_prompt = load_system_prompt()
    client = _get_client()

    # cache_control marks this system block for prompt caching.
    # type="ephemeral" is the only supported cache type on Bedrock today.
    # On the FIRST call, Bedrock processes and stores this block:
    #   → cache_creation_input_tokens > 0, cache_read_input_tokens = 0
    # On SUBSEQUENT calls with the identical block, Bedrock skips re-processing:
    #   → cache_read_input_tokens > 0, cache_creation_input_tokens = 0  (saves ~90%)
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": config.MAX_TOKENS,
        "system": [
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},  # <-- this is the magic line
            }
        ],
        "messages": [{"role": "user", "content": question}],
    }

    response = client.invoke_model(
        modelId=config.MODEL_ID,
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json",
    )

    data = json.loads(response["body"].read())
    usage = data.get("usage", {})

    return {
        "answer": data["content"][0]["text"],
        "input_tokens": usage.get("input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        # > 0 on first call: cache was populated
        "cache_write_tokens": usage.get("cache_creation_input_tokens", 0),
        # > 0 on subsequent calls: cache was hit
        "cache_read_tokens": usage.get("cache_read_input_tokens", 0),
    }
