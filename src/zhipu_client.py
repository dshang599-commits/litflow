"""Zhipu GLM (智谱) text generation via OpenAI-compatible API."""

import time
from typing import Generator, Optional

from .text_provider import (
    ProviderError,
    AuthenticationError,
    RateLimitError,
    ContextLengthError,
    APIError,
)


class ZhipuError(ProviderError):
    """Base exception for Zhipu client errors."""


class ZhipuAuthenticationError(AuthenticationError):
    pass


class ZhipuRateLimitError(RateLimitError):
    pass


class ZhipuContextLengthError(ContextLengthError):
    pass


class ZhipuAPIError(APIError):
    pass


def create_client(api_key: str, base_url: str = "https://open.bigmodel.cn/api/paas/v4"):
    """Create an OpenAI SDK client pointed at Zhipu (智谱) API."""
    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=base_url, timeout=120.0)


def stream_generate(
    client,
    system_prompt: str,
    messages: list,
    model: str = "glm-5-turbo",
    max_tokens: int = 16000,
) -> Generator[str, None, None]:
    """Stream text generation via Zhipu GLM API."""
    full_messages = []
    if system_prompt:
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)

    last_exception: Optional[Exception] = None

    for attempt in range(3):
        try:
            stream = client.chat.completions.create(
                model=model,
                messages=full_messages,
                max_tokens=max_tokens,
                temperature=0.3,
                stream=True,
                timeout=120,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta if chunk.choices else None
                if delta and delta.content:
                    yield delta.content
            return
        except Exception as e:
            last_exception = e
            msg = str(e).lower()
            if "authentication" in msg or "401" in msg or "403" in msg:
                raise ZhipuAuthenticationError(str(e)) from e
            if "rate" in msg or "429" in msg or "quota" in msg:
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue
                raise ZhipuRateLimitError(str(e)) from e
            if "context" in msg or "token" in msg or "length" in msg or "maximum" in msg:
                raise ZhipuContextLengthError(str(e)) from e
            if "timeout" in msg or "server" in msg or "500" in msg or "502" in msg or "503" in msg:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise ZhipuAPIError(str(e)) from e
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise ZhipuAPIError(str(e)) from e

    if last_exception:
        raise ZhipuAPIError(str(last_exception)) from last_exception


def generate_sync(
    client,
    system_prompt: str,
    messages: list,
    model: str = "glm-5-turbo",
    max_tokens: int = 16000,
) -> str:
    """Non-streaming generation with streaming fallback."""
    full_messages = []
    if system_prompt:
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)

    try:
        response = client.chat.completions.create(
            model=model,
            messages=full_messages,
            max_tokens=max_tokens,
            temperature=0.3,
        )
        return response.choices[0].message.content or ""
    except Exception:
        gen = stream_generate(client, system_prompt, messages, model, max_tokens)
        result = []
        try:
            for chunk in gen:
                result.append(chunk)
        except ZhipuError:
            raise
        return "".join(result)


# --- Register with the text provider registry ---
from .text_provider import register_provider, TextProvider

register_provider(TextProvider(
    id="zhipu",
    display_name="Zhipu (智谱 GLM)",
    description="GLM-5.1 — cost-effective, OpenAI-compatible, free Flash tier",
    base_url="https://open.bigmodel.cn/api/paas/v4",
    api_key_url="https://open.bigmodel.cn/usercenter/apikeys",
    api_key_help="apikey.help_zhipu",
    env_var="ZHIPU_API_KEY",
    models=[
        # GLM-5 family (current)
        "glm-5.1",
        "glm-5-turbo",
        "glm-5",
        # GLM-4 family (legacy, free tier)
        "glm-4.7-flash",
        "glm-4-plus",
        "glm-4-flash",
    ],
    context_limits={
        "glm-5.1": 200_000,
        "glm-5-turbo": 200_000,
        "glm-5": 200_000,
        "glm-4.7-flash": 200_000,
        "glm-4-plus": 131_072,
        "glm-4-flash": 131_072,
    },
    sdk_type="openai_compatible",
    _client_module="src.zhipu_client",
))
