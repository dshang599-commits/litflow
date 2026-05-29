"""Unified text provider registry with dynamic dispatch.

Replaces the hardcoded if/elif provider routing with a data-driven registry.
New providers register via `register_provider()` and are auto-discovered by the
sidebar UI and all generation call sites.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass, field
from typing import Generator, Optional


# ============================================================================
# Unified exception hierarchy — all provider-specific exceptions inherit these
# ============================================================================

class ProviderError(Exception):
    """Base for all provider errors."""


class AuthenticationError(ProviderError):
    """API key invalid or expired."""


class RateLimitError(ProviderError):
    """Rate limited or quota exceeded."""


class ContextLengthError(ProviderError):
    """Input exceeds model context window."""


class APIError(ProviderError):
    """Generic server / network / unexpected error."""


# ============================================================================
# Provider metadata
# ============================================================================

@dataclass
class TextProvider:
    """Metadata for a registered text-generation provider."""
    id: str                                    # "deepseek", "claude", "qwen", "openai", "zhipu"
    display_name: str                          # human-readable (i18n-key or literal)
    description: str = ""
    base_url: str = ""                         # API base URL
    api_key_url: str = ""                      # where users get a key
    api_key_help: str = ""                     # i18n key for help text
    env_var: str = ""                          # e.g. "DEEPSEEK_API_KEY"
    models: list[str] = field(default_factory=list)
    context_limits: dict[str, int] = field(default_factory=dict)
    sdk_type: str = "openai_compatible"        # "openai_compatible" | "anthropic"
    _client_module: str = ""                   # "src.deepseek_client" etc.


# ============================================================================
# Registry
# ============================================================================

_REGISTRY: dict[str, TextProvider] = {}


def register_provider(provider: TextProvider) -> None:
    """Register a text provider. Called at module-bottom in each client module."""
    _REGISTRY[provider.id] = provider


def get_text_providers() -> dict[str, TextProvider]:
    """Return all registered text providers (used by sidebar UI)."""
    return dict(_REGISTRY)


def get_provider(provider_id: str) -> Optional[TextProvider]:
    """Look up a single provider by id."""
    return _REGISTRY.get(provider_id)


def get_all_models() -> dict[str, list[str]]:
    """Return {provider_id: [model_ids]} for all registered providers."""
    return {pid: p.models for pid, p in _REGISTRY.items()}


def get_all_context_limits() -> dict[str, int]:
    """Return merged {model_id: context_limit} across all providers."""
    limits: dict[str, int] = {}
    for p in _REGISTRY.values():
        limits.update(p.context_limits)
    return limits


def get_env_var_name(provider_id: str) -> str:
    """Return the .env variable name for a provider's API key, or ''."""
    p = _REGISTRY.get(provider_id)
    return p.env_var if p else ""


def get_provider_display_name(provider_id: str) -> str:
    """Return a human-readable label for the provider."""
    p = _REGISTRY.get(provider_id)
    if p is None:
        return provider_id
    return p.display_name


# ============================================================================
# Dynamic dispatch — eliminates all if/elif blocks in app.py
# ============================================================================

def create_client(provider_id: str, api_key: str):
    """Create an API client for the given provider.

    Dynamically imports the provider's client module and calls its create_client().
    """
    p = _REGISTRY.get(provider_id)
    if p is None:
        raise ValueError(f"Unknown text provider: {provider_id}")

    mod = importlib.import_module(p._client_module)
    return mod.create_client(api_key)


def stream_generate(
    provider_id: str,
    client,
    system_prompt: str,
    messages: list,
    model: str = "",
    max_tokens: int = 16000,
) -> Generator[str, None, None]:
    """Stream text generation for the given provider.

    Dynamically imports the provider's module and calls its stream_generate().
    """
    p = _REGISTRY.get(provider_id)
    if p is None:
        raise ValueError(f"Unknown text provider: {provider_id}")

    mod = importlib.import_module(p._client_module)
    return mod.stream_generate(client, system_prompt, messages, model, max_tokens)


def get_provider_exceptions(provider_id: str) -> tuple:
    """Return (AuthErr, RateErr, CtxErr, ApiErr) for the given provider.

    All returned classes are subclasses of the unified base classes above,
    so they can be caught by `except AuthenticationError`, etc.
    """
    p = _REGISTRY.get(provider_id)
    if p is None:
        raise ValueError(f"Unknown text provider: {provider_id}")

    mod = importlib.import_module(p._client_module)
    return (
        getattr(mod, "AuthenticationError", AuthenticationError),
        getattr(mod, "RateLimitError", RateLimitError),
        getattr(mod, "ContextLengthError", ContextLengthError),
        getattr(mod, "APIError", APIError),
    )
