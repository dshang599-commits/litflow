"""DeepSeek API — OpenAI-compatible.  Uses the shared OpenAICompatibleClient base."""

from .clients.base_openai_compatible import OpenAICompatibleClient
from .text_provider import (
    register_provider,
    TextProvider,
    AuthenticationError,
    RateLimitError,
    ContextLengthError,
    APIError,
)


# --- Provider-specific exceptions (subclass the unified hierarchy) ---
class DSAuthenticationError(AuthenticationError):
    """DeepSeek authentication error."""


class DSRateLimitError(RateLimitError):
    """DeepSeek rate limit error."""


class DSContextLengthError(ContextLengthError):
    """DeepSeek context length error."""


class DSAPIError(APIError):
    """DeepSeek generic API error."""


# --- Shared streaming client ---
_client = OpenAICompatibleClient(
    auth_error_cls=DSAuthenticationError,
    rate_error_cls=DSRateLimitError,
    ctx_error_cls=DSContextLengthError,
    api_error_cls=DSAPIError,
)


# --- Public API (called by text_provider dispatch) ---
def create_client(api_key: str, base_url: str = "https://api.deepseek.com"):
    """Create an OpenAI SDK client pointed at DeepSeek."""
    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=base_url, timeout=120.0)


def stream_generate(client, system_prompt: str, messages: list,
                    model: str = "deepseek-v4-flash", max_tokens: int = 16000):
    """Stream text generation — delegates to shared base."""
    yield from _client.stream(client, system_prompt, messages, model, max_tokens)


def generate_sync(client, system_prompt: str, messages: list,
                  model: str = "deepseek-v4-flash", max_tokens: int = 16000) -> str:
    """Non-streaming generation — delegates to shared base."""
    return _client.generate(client, system_prompt, messages, model, max_tokens)


# --- Registration ---
register_provider(TextProvider(
    id="deepseek",
    display_name="DeepSeek",
    description="DeepSeek V4 — 1M context, cost-effective, OpenAI-compatible",
    base_url="https://api.deepseek.com",
    api_key_url="https://platform.deepseek.com/api_keys",
    api_key_help="apikey.help_deepseek",
    env_var="DEEPSEEK_API_KEY",
    models=[
        "deepseek-v4-pro",
        "deepseek-v4-flash",
        "deepseek-chat",
        "deepseek-reasoner",
    ],
    context_limits={
        "deepseek-v4-pro": 1_000_000,
        "deepseek-v4-flash": 1_000_000,
        "deepseek-chat": 1_000_000,
        "deepseek-reasoner": 64_000,
    },
    sdk_type="openai_compatible",
    _client_module="src.deepseek_client",
))
