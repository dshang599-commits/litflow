"""Qwen (通义千问) — DashScope OpenAI-compatible API."""

from .clients.base_openai_compatible import OpenAICompatibleClient
from .text_provider import (
    register_provider, TextProvider,
    AuthenticationError, RateLimitError, ContextLengthError, APIError,
)


class QwenAuthenticationError(AuthenticationError): ...
class QwenRateLimitError(RateLimitError): ...
class QwenContextLengthError(ContextLengthError): ...
class QwenAPIError(APIError): ...


_client = OpenAICompatibleClient(
    auth_error_cls=QwenAuthenticationError,
    rate_error_cls=QwenRateLimitError,
    ctx_error_cls=QwenContextLengthError,
    api_error_cls=QwenAPIError,
)


def create_client(api_key: str, base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"):
    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=base_url, timeout=120.0)


def stream_generate(client, system_prompt: str, messages: list,
                    model: str = "qwen3-plus", max_tokens: int = 16000):
    yield from _client.stream(client, system_prompt, messages, model, max_tokens)


def generate_sync(client, system_prompt: str, messages: list,
                  model: str = "qwen3-plus", max_tokens: int = 16000) -> str:
    return _client.generate(client, system_prompt, messages, model, max_tokens)


register_provider(TextProvider(
    id="qwen",
    display_name="Qwen (通义千问)",
    description="Qwen3 — DashScope API, strong Chinese comprehension",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    api_key_url="https://dashscope.console.aliyun.com/apiKey",
    api_key_help="apikey.help_qwen",
    env_var="QWEN_API_KEY",
    models=["qwen3-max", "qwen3-plus", "qwen3-turbo", "qwen3-flash", "qwq-32b"],
    context_limits={
        "qwen3-max": 131_072, "qwen3-plus": 131_072,
        "qwen3-turbo": 131_072, "qwen3-flash": 131_072, "qwq-32b": 131_072,
    },
    sdk_type="openai_compatible",
    _client_module="src.qwen_client",
))
