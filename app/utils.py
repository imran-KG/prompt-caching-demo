"""Token savings calculator and human-readable formatting helpers."""

from app import config


def calc_savings(result: dict) -> dict:
    """Calculate the cost delta between a hypothetical no-cache run and the actual cached run."""

    input_tokens = result["input_tokens"]
    cache_write_tokens = result["cache_write_tokens"]
    cache_read_tokens = result["cache_read_tokens"]
    output_tokens = result["output_tokens"]

    # Hypothetical cost if caching were disabled — ALL tokens (question + system prompt)
    # billed at the standard input rate. cache_read_tokens are the system-prompt tokens
    # that WOULD have been regular input without caching; they must be included here.
    cost_without_cache = (
        (input_tokens + cache_write_tokens + cache_read_tokens) * config.PRICE_INPUT_PER_1K / 1_000
    )

    # Actual cost with caching: standard input + write premium + discounted read.
    # Output cost is identical with or without caching, so it cancels out and is excluded.
    cost_with_cache = (
        input_tokens       * config.PRICE_INPUT_PER_1K       / 1_000
        + cache_write_tokens * config.PRICE_CACHE_WRITE_PER_1K / 1_000
        + cache_read_tokens  * config.PRICE_CACHE_READ_PER_1K  / 1_000
    )

    # Guard against divide-by-zero when cost_without_cache rounds to 0
    if cost_without_cache > 0:
        savings_pct = ((cost_without_cache - cost_with_cache) / cost_without_cache) * 100
    else:
        savings_pct = 0.0

    return {
        "cost_without_cache": round(cost_without_cache, 6),
        "cost_with_cache": round(cost_with_cache, 6),
        "cost_saved": round(cost_without_cache - cost_with_cache, 6),
        "savings_pct": round(savings_pct, 2),
    }


def format_token_breakdown(result: dict) -> str:
    """Return a one-line human-readable token summary for display in the UI."""
    return (
        f"Input: {result['input_tokens']:,} tokens"
        f" | Cache write: {result['cache_write_tokens']:,} tokens"
        f" | Cache read: {result['cache_read_tokens']:,} tokens"
        f" | Output: {result['output_tokens']:,} tokens"
    )
