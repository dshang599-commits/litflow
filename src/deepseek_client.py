"""DeepSeek API wrapper using OpenAI-compatible SDK with streaming support."""

import time
from typing import Generator, Optional


from .text_provider import (
    ProviderError,
    AuthenticationError,
    RateLimitError,
    ContextLengthError,
    APIError,
)


class DSError(ProviderError):
    """Base exception for DeepSeek client errors."""


class DSAuthenticationError(AuthenticationError):
    pass


class DSRateLimitError(RateLimitError):
    pass


class DSContextLengthError(ContextLengthError):
    pass


class DSAPIError(APIError):
    pass


def create_client(api_key: str, base_url: str = "https://api.deepseek.com"):
    """Create an OpenAI SDK client pointed at DeepSeek API."""
    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=base_url, timeout=120.0)


def stream_generate(
    client,
    system_prompt: str,
    messages: list,
    model: str = "deepseek-chat",
    max_tokens: int = 16000,
) -> Generator[str, None, None]:
    """Stream text generation from DeepSeek. Yields text chunks as they arrive."""
    # DeepSeek uses OpenAI message format: system as a message role
    full_messages = []
    if system_prompt:
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)

    last_exception = None
    for attempt in range(3):
        try:
            stream = client.chat.completions.create(
                model=model,
                messages=full_messages,
                max_tokens=max_tokens,
                stream=True,
                temperature=0.3,
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
            return  # success
        except Exception as e:
            last_exception = e
            err_msg = str(e).lower()

            if "authentication" in err_msg or "401" in err_msg:
                raise DSAuthenticationError(
                    "API Key 无效。请在 https://platform.deepseek.com 获取"
                )
            if "rate" in err_msg or "429" in err_msg:
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue
                raise DSRateLimitError("请求频率超限，请稍后重试。")
            if "context" in err_msg or "token" in err_msg or "length" in err_msg:
                raise DSContextLengthError(
                    f"上下文长度超限。请减少论文数量或缩短输出长度。\n详情: {e}"
                )
            if attempt < 2 and ("timeout" in err_msg or "server" in err_msg or "5" in str(getattr(e, 'status_code', ''))):
                time.sleep(2 ** attempt)
                continue
            raise DSAPIError(f"API 错误: {e}")

    if last_exception:
        raise DSAPIError(f"重试3次后仍然失败: {last_exception}")


def generate_sync(
    client,
    system_prompt: str,
    messages: list,
    model: str = "deepseek-chat",
    max_tokens: int = 16000,
) -> str:
    """Non-streaming generation. Returns complete response text."""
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
    except Exception as e:
        gen = stream_generate(client, system_prompt, messages, model, max_tokens)
        result = []
        try:
            for chunk in gen:
                result.append(chunk)
        except DSError:
            raise
        return "".join(result)


# --- Register with the text provider registry ---
from .text_provider import register_provider, TextProvider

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
