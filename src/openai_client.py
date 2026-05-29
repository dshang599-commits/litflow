"""OpenAI text generation via native OpenAI SDK."""

from .clients.base_openai_compatible import OpenAICompatibleClient
from .text_provider import (
    register_provider, TextProvider,
    AuthenticationError, RateLimitError, ContextLengthError, APIError,
)


class OpenAIAuthenticationError(AuthenticationError): ...
class OpenAIRateLimitError(RateLimitError): ...
class OpenAIContextLengthError(ContextLengthError): ...
class OpenAIAPIError(APIError): ...


_client = OpenAICompatibleClient(
    auth_error_cls=OpenAIAuthenticationError,
    rate_error_cls=OpenAIRateLimitError,
    ctx_error_cls=OpenAIContextLengthError,
    api_error_cls=OpenAIAPIError,
)


def create_client(api_key: str, base_url: str | None = None):
    from openai import OpenAI
    kwargs = {"api_key": api_key, "timeout": 120.0}
    if base_url:
        kwargs["base_url"] = base_url
    return OpenAI(**kwargs)


def stream_generate(client, system_prompt: str, messages: list,
                    model: str = "gpt-4o-mini", max_tokens: int = 16000):
    yield from _client.stream(client, system_prompt, messages, model, max_tokens)


def generate_sync(client, system_prompt: str, messages: list,
                  model: str = "gpt-4o-mini", max_tokens: int = 16000) -> str:
    return _client.generate(client, system_prompt, messages, model, max_tokens)


register_provider(TextProvider(
    id="openai",
    display_name="OpenAI",
    description="GPT-4.1 / GPT-4o — native OpenAI SDK",
    base_url="https://api.openai.com/v1",
    api_key_url="https://platform.openai.com/api-keys",
    api_key_help="apikey.help_openai",
    env_var="OPENAI_API_KEY",
    models=[
        "gpt-5.5", "gpt-5.4", "gpt-5.4-mini", "gpt-5.4-nano",
        "gpt-4.1", "gpt-4.1-mini", "gpt-4.1-nano",
        "gpt-4o", "gpt-4o-mini",
    ],
    context_limits={
        "gpt-5.5": 1_050_000, "gpt-5.4": 1_050_000,
        "gpt-5.4-mini": 400_000, "gpt-5.4-nano": 400_000,
        "gpt-4.1": 1_047_576, "gpt-4.1-mini": 1_047_576, "gpt-4.1-nano": 1_047_576,
        "gpt-4o": 128_000, "gpt-4o-mini": 128_000,
    },
    sdk_type="openai_compatible",
    _client_module="src.openai_client",
))
