"""Tests for token_counter — estimate_tokens, calculate_budget."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.token_counter import estimate_tokens, format_tokens


class TestEstimateTokens:
    """estimate_tokens — rough token count estimate."""

    def test_empty_string(self):
        assert estimate_tokens("") == 0

    def test_english_text(self):
        # cl100k_base: ~1250 chars English ≈ 200-250 tokens
        text = "The durability of concrete is a critical concern. " * 25
        tokens = estimate_tokens(text)
        assert 150 < tokens < 350, f"got {tokens}"

    def test_chinese_text(self):
        # cl100k_base: ~300 Chinese chars → ~500 tokens
        text = "混凝土" * 100
        tokens = estimate_tokens(text)
        assert 400 < tokens < 650, f"got {tokens}"

    def test_mixed_text(self):
        text = "English text " * 20 + "混凝土" * 20
        tokens = estimate_tokens(text)
        assert tokens > 0


class TestFormatTokens:
    """format_tokens — human-readable token counts."""

    def test_zero(self):
        assert "0" in format_tokens(0)

    def test_less_than_1000(self):
        assert "500" in format_tokens(500)

    def test_thousands(self):
        result = format_tokens(5000)
        assert "K" in result

    def test_millions(self):
        result = format_tokens(1_500_000)
        assert "M" in result
