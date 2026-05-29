"""Qwen (通义千问) text generation via DashScope OpenAI-compatible API."""

import time
from typing import Generator, Optional

from .text_provider import (
    ProviderError,
    AuthenticationError,
    RateLimitError,
    ContextLengthError,
    APIError,
)


class QwenError(ProviderError):
    """Base exception for Qwen client errors."""


class QwenAuthenticationError(AuthenticationError):
    pass


class QwenRateLimitError(RateLimitError):
    pass


class QwenContextLengthError(ContextLengthError):
    pass


class QwenAPIError(APIError):
    pass


def create_client(api_key: str, base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"):
    """Create an OpenAI SDK client pointed at DashScope (Qwen) API."""
    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=base_url, timeout=120.0)


def stream_generate(
    client,
    system_prompt: str,
    messages: list,
    model: str = "qwen3-plus",
    max_tokens: int = 16000,
) -> Generator[str, None, None]:
    """Stream text generation via Qwen DashScope API."""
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
                raise QwenAuthenticationError(str(e)) from e
            if "rate" in msg or "429" in msg or "quota" in msg:
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue
                raise QwenRateLimitError(str(e)) from e
            if "context" in msg or "token" in msg or "length" in msg or "maximum" in msg:
                raise QwenContextLengthError(str(e)) from e
            if "timeout" in msg or "server" in msg or "500" in msg or "502" in msg or "503" in msg:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise QwenAPIError(str(e)) from e
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise QwenAPIError(str(e)) from e

    if last_exception:
        raise QwenAPIError(str(last_exception)) from last_exception


def generate_sync(
    client,
    system_prompt: str,
    messages: list,
    model: str = "qwen3-plus",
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
        except QwenError:
            raise
        return "".join(result)


# --- Register with the text provider registry ---
from .text_provider import register_provider, TextProvider

register_provider(TextProvider(
    id="qwen",
    display_name="Qwen (通义千问)",
    description="Qwen3 — DashScope API, strong Chinese comprehension",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    api_key_url="https://dashscope.console.aliyun.com/apiKey",
    api_key_help="apikey.help_qwen",
    env_var="QWEN_API_KEY",
    models=[
        "qwen3-max",
        "qwen3-plus",
        "qwen3-turbo",
        "qwen3-flash",
        "qwq-32b",
    ],
    context_limits={
        "qwen3-max": 131_072,
        "qwen3-plus": 131_072,
        "qwen3-turbo": 131_072,
        "qwen3-flash": 131_072,
        "qwq-32b": 131_072,
    },
    sdk_type="openai_compatible",
    _client_module="src.qwen_client",
))
