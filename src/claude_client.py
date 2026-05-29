"""Anthropic SDK wrapper for Claude API calls with streaming and retry logic."""

import time
from typing import Generator, Optional


from .text_provider import (
    ProviderError,
    AuthenticationError as _BaseAuthenticationError,
    RateLimitError as _BaseRateLimitError,
    ContextLengthError as _BaseContextLengthError,
    APIError as _BaseAPIError,
)


class LitReviewError(ProviderError):
    """Base exception for lit-review-tool errors."""


class AuthenticationError(_BaseAuthenticationError):
    pass


class RateLimitError(_BaseRateLimitError):
    pass


class ContextLengthError(_BaseContextLengthError):
    pass


class APIError(_BaseAPIError):
    pass


def create_client(api_key: str, base_url: Optional[str] = None):
    """Create an Anthropic SDK client instance."""
    from anthropic import Anthropic

    kwargs = {"api_key": api_key, "timeout": 120.0}
    if base_url:
        kwargs["base_url"] = base_url
    return Anthropic(**kwargs)


def stream_generate(
    client,
    system_prompt: str,
    messages: list,
    model: str = "claude-sonnet-4-20250514",
    max_tokens: int = 16000,
) -> Generator[str, None, None]:
    """Stream text generation from Claude. Yields text chunks as they arrive."""
    from anthropic import APIStatusError, APITimeoutError, \
        AuthenticationError as SDKAuthError, BadRequestError, \
        OverloadedError

    last_exception = None
    for attempt in range(3):
        try:
            with client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=messages,
            ) as stream:
                for text in stream.text_stream:
                    yield text
            return  # success
        except SDKAuthError:
            raise AuthenticationError(
                "Invalid API key. Get one at https://console.anthropic.com"
            )
        except BadRequestError as e:
            err_msg = str(e)
            if "context" in err_msg.lower() or "token" in err_msg.lower():
                raise ContextLengthError(
                    f"Context length exceeded. Reduce the number of papers or their length.\n"
                    f"Details: {err_msg}"
                )
            raise APIError(f"Bad request: {err_msg}")
        except OverloadedError:
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise RateLimitError(
                "Claude is currently overloaded. Please try again in a moment."
            )
        except (APIStatusError, APITimeoutError) as e:
            last_exception = e
            status = getattr(e, 'status_code', 0)
            if status == 429:
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue
                raise RateLimitError(
                    "Rate limit exceeded. Please wait a moment and try again."
                )
            if status and status >= 500:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise APIError(
                    "Anthropic API is experiencing server issues. Try again shortly."
                )
            raise APIError(f"API error: {e}")
        except Exception as e:
            raise APIError(f"Unexpected error: {e}")

    if last_exception:
        raise APIError(f"Failed after 3 attempts: {last_exception}")


def generate_sync(
    client,
    system_prompt: str,
    messages: list,
    model: str = "claude-sonnet-4-20250514",
    max_tokens: int = 16000,
) -> str:
    """Non-streaming generation. Returns the complete response text."""
    from anthropic import APIStatusError

    try:
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=messages,
        )
        # response.content is a list of ContentBlock; extract text
        texts = []
        for block in response.content:
            if block.type == "text":
                texts.append(block.text)
        return "\n".join(texts)
    except Exception as e:
        # Reuse streaming error handling by collecting from generator
        gen = stream_generate(client, system_prompt, messages, model, max_tokens)
        result = []
        try:
            for chunk in gen:
                result.append(chunk)
        except LitReviewError:
            raise
        return "".join(result)


def count_tokens_sdk(
    client,
    system_prompt: str,
    messages: list,
    model: str = "claude-sonnet-4-20250514",
) -> int:
    """Precise token count using the Anthropic SDK token counting API."""
    try:
        response = client.beta.messages.count_tokens(
            model=model,
            system=system_prompt,
            messages=messages,
        )
        return response.input_tokens
    except Exception:
        return -1  # signal failure; caller should fall back to estimate


# --- Register with the text provider registry ---
from .text_provider import register_provider, TextProvider

register_provider(TextProvider(
    id="claude",
    display_name="Claude (Anthropic)",
    description="Claude Sonnet 4 / Opus 4 — 1M context, Anthropic SDK",
    base_url="https://api.anthropic.com",
    api_key_url="https://console.anthropic.com/settings/keys",
    api_key_help="apikey.help_claude",
    env_var="ANTHROPIC_API_KEY",
    models=[
        # Latest (4.6+ dateless format)
        "claude-opus-4-7",
        "claude-opus-4-6",
        "claude-sonnet-4-6",
        "claude-haiku-4-5-20251001",
        # Legacy (dated format, keep for compatibility)
        "claude-opus-4-5-20251101",
        "claude-sonnet-4-5-20250929",
        "claude-sonnet-4-20250514",
    ],
    context_limits={
        "claude-opus-4-7": 1_000_000,
        "claude-opus-4-6": 1_000_000,
        "claude-sonnet-4-6": 1_000_000,
        "claude-haiku-4-5-20251001": 1_000_000,
        "claude-opus-4-5-20251101": 200_000,
        "claude-sonnet-4-5-20250929": 200_000,
        "claude-sonnet-4-20250514": 200_000,
    },
    sdk_type="anthropic",
    _client_module="src.claude_client",
))
