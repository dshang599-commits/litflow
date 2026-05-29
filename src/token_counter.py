"""Token estimation and budget management for Claude and DeepSeek context windows."""

from dataclasses import dataclass
from typing import Optional

MODEL_CONTEXT_LIMITS = {
    # Claude models
    "claude-sonnet-4-20250514": 1_000_000,
    "claude-sonnet-4-6": 1_000_000,
    "claude-opus-4-7": 1_000_000,
    "claude-haiku-4-5-20251001": 1_000_000,
    "claude-3-5-sonnet-20241022": 200_000,
    "claude-3-5-haiku-20241022": 200_000,
    "claude-3-opus-20240229": 200_000,
    # DeepSeek models
    "deepseek-v4-pro": 1_000_000,
    "deepseek-v4-flash": 1_000_000,
    "deepseek-chat": 1_000_000,
    "deepseek-reasoner": 64_000,
    # Qwen models
    "qwen3-max": 131_072,
    "qwen3-plus": 131_072,
    "qwen3-turbo": 131_072,
    "qwen3-flash": 131_072,
    "qwq-32b": 131_072,
    # OpenAI models
    "gpt-4.1": 1_000_000,
    "gpt-4.1-mini": 1_000_000,
    "gpt-4o": 128_000,
    "gpt-4o-mini": 128_000,
    # Zhipu GLM models
    "glm-4-plus": 131_072,
    "glm-4-flash": 131_072,
}

# Provider → model list mapping
PROVIDER_MODELS = {
    "claude": [
        "claude-sonnet-4-20250514",
        "claude-sonnet-4-6",
        "claude-opus-4-7",
        "claude-haiku-4-5-20251001",
        "claude-3-5-sonnet-20241022",
        "claude-3-5-haiku-20241022",
        "claude-3-opus-20240229",
    ],
    "deepseek": [
        "deepseek-v4-pro",
        "deepseek-v4-flash",
    ],
    "qwen": [
        "qwen3-max",
        "qwen3-plus",
        "qwen3-turbo",
        "qwen3-flash",
        "qwq-32b",
    ],
    "openai": [
        "gpt-4.1",
        "gpt-4.1-mini",
        "gpt-4o",
        "gpt-4o-mini",
    ],
    "zhipu": [
        "glm-4-plus",
        "glm-4-flash",
    ],
}

FALLBACK_CONTEXT_LIMIT = 200_000
DEFAULT_OUTPUT_MAX_TOKENS = 16000
PER_PAPER_TOKEN_CAP = 15000


@dataclass
class TokenBudget:
    context_limit: int = 200_000
    output_max_tokens: int = DEFAULT_OUTPUT_MAX_TOKENS
    system_prompt_tokens: int = 0
    messages_tokens: int = 0
    total_used: int = 0
    remaining: int = 0
    pct_used: float = 0.0
    warning: str = ""  # "" | "high" | "critical" | "exceeded"


def _get_encoder():
    """Lazy-load the tiktoken encoder (cl100k_base is used by Claude)."""
    import tiktoken
    try:
        return tiktoken.get_encoding("cl100k_base")
    except Exception:
        return tiktoken.get_encoding("o200k_base")


def estimate_tokens(text: str) -> int:
    """Fast local token estimate using tiktoken with cl100k_base."""
    if not text:
        return 0
    try:
        enc = _get_encoder()
        return len(enc.encode(text, allowed_special="all"))
    except Exception:
        # Fallback: ~0.75 tokens per English word, ~1.5 per CJK char
        cjk = sum(1 for c in text if '一' <= c <= '鿿')
        non_cjk = ''.join(c for c in text if not ('一' <= c <= '鿿'))
        alpha_words = len(non_cjk.split()) if non_cjk.strip() else 0
        return int(alpha_words * 0.75 + cjk * 1.5)


def calculate_budget(
    papers: list,
    system_prompt: str,
    user_prompt: str,
    model: str = "claude-sonnet-4-20250514",
    output_max_tokens: int = DEFAULT_OUTPUT_MAX_TOKENS,
) -> TokenBudget:
    """Calculate token budget across selected papers, prompts, and output reserve."""
    context_limit = MODEL_CONTEXT_LIMITS.get(model, FALLBACK_CONTEXT_LIMIT)

    system_tokens = estimate_tokens(system_prompt) if system_prompt else 0
    user_tokens = estimate_tokens(user_prompt) if user_prompt else 0
    messages_tokens = user_tokens

    total = system_tokens + messages_tokens + output_max_tokens
    remaining = context_limit - total
    pct = (total / context_limit * 100) if context_limit > 0 else 100

    warning = ""
    if pct > 95:
        warning = "exceeded"
    elif pct > 85:
        warning = "critical"
    elif pct > 70:
        warning = "high"

    return TokenBudget(
        context_limit=context_limit,
        output_max_tokens=output_max_tokens,
        system_prompt_tokens=system_tokens,
        messages_tokens=messages_tokens,
        total_used=total,
        remaining=remaining,
        pct_used=pct,
        warning=warning,
    )


def get_budget_color(pct: float) -> str:
    """Return CSS color for the token budget gauge."""
    if pct > 95:
        return "#ff4b4b"  # red
    if pct > 85:
        return "#ffa500"  # orange
    if pct > 70:
        return "#ffd700"  # yellow
    return "#00c853"  # green


def format_tokens(n: int) -> str:
    """Human-readable token count."""
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.0f}K"
    return str(n)


def truncate_paper_text(paper, cap: int = PER_PAPER_TOKEN_CAP) -> tuple[str, bool]:
    """Truncate paper full_text to fit within token cap. Returns (text, was_truncated)."""
    text = paper.full_text
    current = estimate_tokens(text)
    if current <= cap:
        return text, False

    # Binary-search truncation by character count
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi) // 2
        chunk = text[:mid]
        if estimate_tokens(chunk + "\n\n[Text truncated...]") <= cap:
            lo = mid + 1
        else:
            hi = mid
    return text[:max(lo - 1, 0)] + "\n\n[Text truncated due to token limit...]", True
