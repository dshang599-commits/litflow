"""Tests for exporter — export_text, export_markdown, _latex_escape."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.exporter import export_text, export_markdown, _latex_escape


class TestExportText:
    """export_text — plain UTF-8 bytes."""

    def test_basic(self):
        assert export_text("Hello") == b"Hello"

    def test_chinese(self):
        result = export_text("你好世界")
        assert result == "你好世界".encode("utf-8")

    def test_empty(self):
        assert export_text("") == b""


class TestExportMarkdown:
    """export_markdown — YAML frontmatter + content."""

    def test_with_metadata(self):
        result = export_markdown(
            "## Introduction\nSome text.",
            metadata={"title": "Test Review", "date": "2025-01-01", "model": "claude", "paper_count": "3", "mode": "lit_review"},
        )
        decoded = result.decode("utf-8")
        assert decoded.startswith("---")
        assert 'title: "Test Review"' in decoded
        assert "## Introduction" in decoded
        assert "Some text." in decoded

    def test_no_metadata(self):
        result = export_markdown("Just text.", metadata=None)
        decoded = result.decode("utf-8")
        assert "---" in decoded
        assert "Just text." in decoded

    def test_chinese_content(self):
        result = export_markdown("混凝土耐久性", metadata={"title": "综述"})
        decoded = result.decode("utf-8")
        assert "混凝土耐久性" in decoded


class TestLatexEscape:
    """_latex_escape — escape special LaTeX characters."""

    def test_ampersand(self):
        assert "&" not in _latex_escape("a & b") or "\\&" in _latex_escape("a & b")

    def test_percent(self):
        escaped = _latex_escape("100%")
        assert "\\%" in escaped or escaped != "100%"

    def test_underscore(self):
        escaped = _latex_escape("foo_bar")
        assert "\\_" in escaped or escaped != "foo_bar"

    def test_braces(self):
        escaped = _latex_escape("{text}")
        assert "\\{" in escaped or "\\}" in escaped

    def test_plain_text_unchanged(self):
        # Text without special chars should remain mostly unchanged
        result = _latex_escape("Hello World 123")
        assert "Hello World 123" in result or result == "Hello World 123"

    def test_empty_string(self):
        assert _latex_escape("") == ""
