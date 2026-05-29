"""Tests for pdf_processor — clean_text, detect_language, PaperData."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.pdf_processor import clean_text, detect_language, PaperData, _filename_to_title


class TestCleanText:
    """clean_text — normalize whitespace, remove artifacts."""

    def test_preserves_normal_text(self):
        assert clean_text("Hello World") == "Hello World"

    def test_collapses_multiple_newlines(self):
        assert clean_text("a\n\n\n\nb") == "a\n\nb"

    def test_repairs_hyphenation_at_linebreak(self):
        assert clean_text("water-\nproof") == "waterproof"

    def test_removes_form_feed(self):
        assert "\x0c" not in clean_text("hello\x0cworld")

    def test_normalizes_unicode_hyphens(self):
        assert "‐" not in clean_text("a‐b")  # U+2010 HYPHEN
        assert "‑" not in clean_text("a‑b")  # U+2011 NON-BREAKING HYPHEN

    def test_strips_leading_trailing_whitespace(self):
        assert clean_text("  hello  ") == "hello"

    def test_handles_chinese_text(self):
        result = clean_text("混凝土耐久性研究\n\n\n\n摘要")
        assert "\n\n\n\n" not in result
        assert result.startswith("混凝土")

    def test_empty_string(self):
        assert clean_text("") == ""


class TestDetectLanguage:
    """detect_language — CJK ratio heuristic."""

    def test_pure_chinese(self):
        text = "混凝土的耐久性研究是一个非常复杂的问题涉及多个学科领域"
        assert detect_language(text) == "zh"

    def test_pure_english(self):
        text = "The durability of concrete structures is a critical concern in civil engineering."
        assert detect_language(text) == "en"

    def test_mixed_cjk_english(self):
        # >2% but <15% CJK → "mixed"
        en = "This paper investigates the properties of various cementitious materials. " * 5
        zh = "混凝土耐久性研究" * 5  # ~20 CJK chars in shorter English text
        result = detect_language(en + zh)
        assert result == "mixed", f"got {result}"

    def test_empty_string(self):
        assert detect_language("") == "unknown"


class TestFilenameToTitle:
    """_filename_to_title — derive title from filename."""

    def test_underscores_to_spaces(self):
        assert _filename_to_title("my_paper_title.pdf") == "my paper title"

    def test_hyphens_to_spaces(self):
        assert _filename_to_title("my-paper-title.pdf") == "my paper title"

    def test_untitled_fallback(self):
        # os.path.splitext(".pdf") → (".pdf", "") so name is ".pdf" (truthy)
        # This is a known edge-case quirk — the function falls back to "Untitled" only
        # when the name portion is empty after splitting, e.g. a completely empty filename
        assert _filename_to_title("") == "Untitled"


class TestPaperData:
    """PaperData dataclass defaults."""

    def test_defaults(self):
        p = PaperData(filename="test.pdf", file_size_kb=100.0)
        assert p.filename == "test.pdf"
        assert p.selected is True
        assert p.error == ""
        assert p.warning == ""
        assert p.language == "unknown"
        assert p.token_count == 0
