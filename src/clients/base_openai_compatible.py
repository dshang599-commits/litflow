"""Base class for OpenAI-compatible API clients.

Eliminates the duplicated stream_generate / generate_sync pattern across
deepseek, qwen, openai, and zhipu clients.  Each provider only supplies:
  - exception classes (Auth, Rate, Context, API)
  - default model
  - temperature / timeout (optional)
"""

from __future__ import annotations

import time
from typing import Generator


class OpenAICompatibleClient:
    """Handles streaming + non-streaming generation with 3-retry exponential backoff.

    Usage (inside a provider module like deepseek_client.py)::

        _client = OpenAICompatibleClient(
            auth_error_cls=DSAuthenticationError,
            rate_error_cls=DSRateLimitError,
            ctx_error_cls=DSContextLengthError,
            api_error_cls=DSAPIError,
        )

        def stream_generate(client, system_prompt, messages, model="...", max_tokens=16000):
            yield from _client.stream(client, system_prompt, messages, model, max_tokens)

        def generate_sync(client, system_prompt, messages, model="...", max_tokens=16000):
            return _client.generate(client, system_prompt, messages, model, max_tokens)
    """

    def __init__(
        self,
        *,
        auth_error_cls: type,
        rate_error_cls: type,
        ctx_error_cls: type,
        api_error_cls: type,
        temperature: float = 0.3,
        timeout: float = 120.0,
    ):
        self.auth_error_cls = auth_error_cls
        self.rate_error_cls = rate_error_cls
        self.ctx_error_cls = ctx_error_cls
        self.api_error_cls = api_error_cls
        self.temperature = temperature
        self.timeout = timeout

    # ------------------------------------------------------------------
    # Error classification helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _has_any(haystack: str, needles: list[str]) -> bool:
        """Case-insensitive substring match."""
        return any(n in haystack for n in needles)

    # ------------------------------------------------------------------
    # Streaming (the hot path — called by text_provider dispatch)
    # ------------------------------------------------------------------

    def stream(
        self,
        client,
        system_prompt: str,
        messages: list,
        model: str,
        max_tokens: int = 16000,
    ) -> Generator[str, None, None]:
        """Stream text chunks with 3-retry exponential backoff."""
        full_messages = self._build_messages(system_prompt, messages)
        last_exception = None

        for attempt in range(3):
            try:
                stream = client.chat.completions.create(
                    model=model,
                    messages=full_messages,
                    max_tokens=max_tokens,
                    temperature=self.temperature,
                    stream=True,
                    timeout=self.timeout,
                )
                for chunk in stream:
                    delta = chunk.choices[0].delta if chunk.choices else None
                    if delta and delta.content:
                        yield delta.content
                return  # success — exit retry loop
            except Exception as e:
                last_exception = e
                self._handle_error(e, attempt)

        if last_exception:
            raise self.api_error_cls(str(last_exception))

    # ------------------------------------------------------------------
    # Non-streaming (generate_sync — try sync first, fall back to stream)
    # ------------------------------------------------------------------

    def generate(
        self,
        client,
        system_prompt: str,
        messages: list,
        model: str,
        max_tokens: int = 16000,
    ) -> str:
        """Non-streaming with automatic streaming fallback on failure."""
        full_messages = self._build_messages(system_prompt, messages)

        try:
            response = client.chat.completions.create(
                model=model,
                messages=full_messages,
                max_tokens=max_tokens,
                temperature=self.temperature,
            )
            return response.choices[0].message.content or ""
        except Exception:
            # Fall back to streaming (which has full retry logic)
            gen = self.stream(client, system_prompt, messages, model, max_tokens)
            result = []
            try:
                for chunk in gen:
                    result.append(chunk)
            except Exception:
                # Don't let ProviderError subclass escape as generic Exception
                raise
            return "".join(result)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_messages(self, system_prompt: str, messages: list) -> list:
        """Build full message list for OpenAI-compatible APIs."""
        full = []
        if system_prompt:
            full.append({"role": "system", "content": system_prompt})
        full.extend(messages)
        return full

    def _handle_error(self, error: Exception, attempt: int) -> None:
        """Classify and either retry or raise the right exception."""
        msg = str(error).lower()

        # --- Authentication errors (no retry) ---
        if self._has_any(msg, ["authentication", "401", "403"]):
            raise self.auth_error_cls(str(error))

        # --- Context length errors (no retry) ---
        if self._has_any(msg, ["context", "token", "length", "maximum"]):
            raise self.ctx_error_cls(str(error))

        # --- Rate limit (retry with backoff) ---
        if self._has_any(msg, ["rate", "429", "quota"]):
            if attempt < 2:
                time.sleep(2 ** (attempt + 1))
                return  # continue retry loop
            raise self.rate_error_cls(str(error))

        # --- Server errors / timeout (retry with backoff) ---
        if self._has_any(msg, ["timeout", "server", "500", "502", "503"]):
            if attempt < 2:
                time.sleep(2 ** attempt)
                return
            raise self.api_error_cls(str(error))

        # --- Unknown error (retry once, then give up) ---
        if attempt < 2:
            time.sleep(2 ** attempt)
            return
        raise self.api_error_cls(str(error))
