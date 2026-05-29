"""Zhipu GLM (智谱) — OpenAI-compatible API."""

from typing import Generator

from .clients.base_openai_compatible import OpenAICompatibleClient
from .text_provider import (
    register_provider, TextProvider,
    AuthenticationError, RateLimitError, ContextLengthError, APIError,
)


class ZhipuAuthenticationError(AuthenticationError): ...
class ZhipuRateLimitError(RateLimitError): ...
class ZhipuContextLengthError(ContextLengthError): ...
class ZhipuAPIError(APIError): ...


_client = OpenAICompatibleClient(
    auth_error_cls=ZhipuAuthenticationError,
    rate_error_cls=ZhipuRateLimitError,
    ctx_error_cls=ZhipuContextLengthError,
    api_error_cls=ZhipuAPIError,
)


def create_client(api_key: str, base_url: str = "https://open.bigmodel.cn/api/paas/v4"):
    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=base_url, timeout=120.0)


def stream_generate(client, system_prompt: str, messages: list,
                    model: str = "glm-4-flash", max_tokens: int = 16000) -> Generator[str, None, None]:
    yield from _client.stream(client, system_prompt, messages, model, max_tokens)


def generate_sync(client, system_prompt: str, messages: list,
                  model: str = "glm-4-flash", max_tokens: int = 16000) -> str:
    return _client.generate(client, system_prompt, messages, model, max_tokens)


register_provider(TextProvider(
    id="zhipu",
    display_name="Zhipu (智谱 GLM)",
    description="GLM-5.1 — cost-effective, OpenAI-compatible, free Flash tier",
    base_url="https://open.bigmodel.cn/api/paas/v4",
    api_key_url="https://open.bigmodel.cn/usercenter/apikeys",
    api_key_help="apikey.help_zhipu",
    env_var="ZHIPU_API_KEY",
    models=[
        "glm-5.1", "glm-5-turbo", "glm-5",
        "glm-4.7-flash", "glm-4-plus", "glm-4-flash",
    ],
    context_limits={
        "glm-5.1": 200_000, "glm-5-turbo": 200_000, "glm-5": 200_000,
        "glm-4.7-flash": 200_000, "glm-4-plus": 131_072, "glm-4-flash": 131_072,
    },
    sdk_type="openai_compatible",
    _client_module="src.zhipu_client",
))
