"""Central configuration for the Bedrock prompt cache demo."""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Model ────────────────────────────────────────────────────────────────────
MODEL_ID = "us.anthropic.claude-sonnet-4-20250514-v1:0"  # cross-region inference profile
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_PROFILE = os.getenv("AWS_PROFILE")  # optional; boto3 picks this up automatically
MAX_TOKENS = 1024

# ── Paths ────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT_PATH = "data/system_prompt.txt"

# ── Pricing (USD per 1 000 tokens) ───────────────────────────────────────────
# Source: https://aws.amazon.com/bedrock/pricing/
PRICE_INPUT_PER_1K = 0.003        # standard input tokens
PRICE_CACHE_WRITE_PER_1K = 0.00375  # cache-write tokens (25 % premium)
PRICE_CACHE_READ_PER_1K = 0.0003    # cache-read tokens  (90 % discount)
PRICE_OUTPUT_PER_1K = 0.015       # output tokens

# ── Cache ────────────────────────────────────────────────────────────────────
# Bedrock requires the cached prompt to exceed this threshold.
MIN_CACHEABLE_TOKENS = 1024
