"""OpenAI text generation via native OpenAI SDK."""

import time
from typing import Generator, Optional

from .text_provider import (
    ProviderError,
    AuthenticationError,
    RateLimitError,
    ContextLengthError,
    APIError,
)


class OpenAIError(ProviderError):
    """Base exception for OpenAI client errors."""


class OpenAIAuthenticationError(AuthenticationError):
    pass


class OpenAIRateLimitError(RateLimitError):
    pass


class OpenAIContextLengthError(ContextLengthError):
    pass


class OpenAIAPIError(APIError):
    pass


def create_client(api_key: str, base_url: Optional[str] = None):
    """Create a native OpenAI SDK client."""
    from openai import OpenAI
    kwargs = {"api_key": api_key, "timeout": 120.0}
    if base_url:
        kwargs["base_url"] = base_url
    return OpenAI(**kwargs)


def stream_generate(
    client,
    system_prompt: str,
    messages: list,
    model: str = "gpt-4o-mini",
    max_tokens: int = 16000,
) -> Generator[str, None, None]:
    """Stream text generation via native OpenAI API."""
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
                raise OpenAIAuthenticationError(str(e)) from e
            if "rate" in msg or "429" in msg or "quota" in msg:
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue
                raise OpenAIRateLimitError(str(e)) from e
            if "context" in msg or "token" in msg or "length" in msg or "maximum" in msg:
                raise OpenAIContextLengthError(str(e)) from e
            if "timeout" in msg or "server" in msg or "500" in msg or "502" in msg or "503" in msg:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise OpenAIAPIError(str(e)) from e
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise OpenAIAPIError(str(e)) from e

    if last_exception:
        raise OpenAIAPIError(str(last_exception)) from last_exception


def generate_sync(
    client,
    system_prompt: str,
    messages: list,
    model: str = "gpt-4o-mini",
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
        except OpenAIError:
            raise
        return "".join(result)


# --- Register with the text provider registry ---
from .text_provider import register_provider, TextProvider

register_provider(TextProvider(
    id="openai",
    display_name="OpenAI",
    description="GPT-4.1 / GPT-4o — native OpenAI SDK",
    base_url="https://api.openai.com/v1",
    api_key_url="https://platform.openai.com/api-keys",
    api_key_help="apikey.help_openai",
    env_var="OPENAI_API_KEY",
    models=[
        # GPT-5.5 family (current flagship)
        "gpt-5.5",
        "gpt-5.4",
        "gpt-5.4-mini",
        "gpt-5.4-nano",
        # GPT-4.1 family (stable production)
        "gpt-4.1",
        "gpt-4.1-mini",
        "gpt-4.1-nano",
        # Legacy (still available via API)
        "gpt-4o",
        "gpt-4o-mini",
    ],
    context_limits={
        "gpt-5.5": 1_050_000,
        "gpt-5.4": 1_050_000,
        "gpt-5.4-mini": 400_000,
        "gpt-5.4-nano": 400_000,
        "gpt-4.1": 1_047_576,
        "gpt-4.1-mini": 1_047_576,
        "gpt-4.1-nano": 1_047_576,
        "gpt-4o": 128_000,
        "gpt-4o-mini": 128_000,
    },
    sdk_type="openai_compatible",
    _client_module="src.openai_client",
))
