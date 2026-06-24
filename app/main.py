"""Streamlit entry point — run with: streamlit run app/main.py"""

import streamlit as st

from app import config
from app.chain import ask, load_system_prompt
from app.utils import calc_savings, format_token_breakdown

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bedrock Prompt Cache Demo",
    page_icon="⚡",
    layout="wide",
)

# ── Session state initialisation ──────────────────────────────────────────────
if "query_count" not in st.session_state:
    st.session_state.query_count = 0
if "total_cache_read_tokens" not in st.session_state:
    st.session_state.total_cache_read_tokens = 0
if "total_tokens_saved" not in st.session_state:
    st.session_state.total_tokens_saved = 0.0  # cumulative USD saved

# ── Load system prompt once for display in sidebar ────────────────────────────
system_prompt_text = load_system_prompt()
# Rough token estimate: 1 token ≈ 4 characters
approx_cached_tokens = len(system_prompt_text) // 4

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚡ Prompt Cache Demo")
    st.caption(f"Model: `{config.MODEL_ID}`")
    st.divider()

    st.metric(
        label="Cached tokens (approx.)",
        value=f"{approx_cached_tokens:,}",
        help="Size of the static system prompt stored in the Bedrock cache.",
    )
    st.metric(
        label="Cache reads this session",
        value=st.session_state.query_count,
        help="Number of times the cached prompt was reused instead of re-processed.",
    )
    st.metric(
        label="Est. USD saved this session",
        value=f"${st.session_state.total_tokens_saved:.6f}",
        help="Cumulative savings vs. sending the full system prompt every call.",
    )

    st.divider()
    with st.expander("View cached system prompt"):
        st.text(system_prompt_text)

# ── Main area ─────────────────────────────────────────────────────────────────
st.header("Ask the AWS Bedrock Expert")
st.markdown(
    "<p style='color:gray;'>System prompt cached — only your question costs full price</p>",
    unsafe_allow_html=True,
)

question = st.text_area("Your question", height=100, placeholder="e.g. How do I enable prompt caching?")
send = st.button("Send", type="primary")

if send and question.strip():
    with st.spinner("Calling Bedrock…"):
        try:
            result = ask(question)
        except Exception as e:
            st.error(f"Bedrock call failed: {e}")
            st.stop()

    savings = calc_savings(result)

    # ── Update session state ──────────────────────────────────────────────────
    st.session_state.query_count += 1
    st.session_state.total_cache_read_tokens += result["cache_read_tokens"]
    st.session_state.total_tokens_saved += savings["cost_saved"]

    # ── Response ──────────────────────────────────────────────────────────────
    st.markdown("### Response")
    st.markdown(result["answer"])

    st.divider()

    # ── Token metrics ─────────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        label="Input tokens",
        value=f"{result['input_tokens']:,}",
        help="Tokens in your question (not cached).",
    )
    col2.metric(
        label="Cache write tokens",
        value=f"{result['cache_write_tokens']:,}",
        delta="first call only" if result["cache_write_tokens"] > 0 else None,
        delta_color="off",
        help="System prompt tokens written to cache on the first call.",
    )
    col3.metric(
        label="Cache read tokens",
        value=f"{result['cache_read_tokens']:,}",
        delta="saves ~90%" if result["cache_read_tokens"] > 0 else None,
        delta_color="normal",
        help="System prompt tokens served from cache — billed at 90% discount.",
    )
    col4.metric(
        label="Output tokens",
        value=f"{result['output_tokens']:,}",
        help="Tokens generated in the response.",
    )

    # ── Cost info bar ─────────────────────────────────────────────────────────
    if savings["cost_saved"] > 0:
        st.info(
            f"💰 **This call saved ${savings['cost_saved']:.6f}** "
            f"({savings['savings_pct']:.1f}% cheaper than without caching)  \n"
            f"{format_token_breakdown(result)}"
        )
    else:
        # First call — cache was written, not read
        st.warning(
            f"📝 Cache written on this call — next call will read from cache.  \n"
            f"Cache write cost: ${savings['cost_with_cache']:.6f}  \n"
            f"{format_token_breakdown(result)}"
        )

elif send and not question.strip():
    st.warning("Please enter a question before clicking Send.")
