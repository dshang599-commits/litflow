"""Export generated text to Markdown, Word (.docx), or plain text."""

import re
from datetime import datetime
from io import BytesIO


def export_markdown(text: str, metadata: dict | None = None) -> bytes:
    """Wrap generated text with optional YAML frontmatter and return UTF-8 bytes."""
    meta = metadata or {}
    lines = ["---"]
    lines.append(f"title: \"{meta.get('title', 'Literature Review')}\"")
    lines.append(f"date: {meta.get('date', datetime.now().strftime('%Y-%m-%d'))}")
    lines.append(f"model: {meta.get('model', 'Claude')}")
    lines.append(f"papers: {meta.get('paper_count', 'N/A')}")
    lines.append(f"mode: {meta.get('mode', 'literature_review')}")
    lines.append("---\n")
    lines.append(text)
    return "\n".join(lines).encode("utf-8")


def export_docx(text: str, metadata: dict | None = None, format_params: dict | None = None) -> bytes:
    """Convert Markdown-style text to a Word document with optional formatting parameters."""
    from docx import Document
    from docx.shared import Pt, Inches, Cm
    from docx.enum.text import WD_LINE_SPACING

    meta = metadata or {}
    fp = format_params or {}

    doc = Document()

    # --- Apply page margins if specified ---
    section = doc.sections[0]
    if fp.get("margin_top"):
        section.top_margin = Cm(fp["margin_top"])
    if fp.get("margin_bottom"):
        section.bottom_margin = Cm(fp["margin_bottom"])
    if fp.get("margin_left"):
        section.left_margin = Cm(fp["margin_left"])
    if fp.get("margin_right"):
        section.right_margin = Cm(fp["margin_right"])

    # --- Set default font ---
    body_font = fp.get("body_font", "Times New Roman")
    body_font_cn = fp.get("body_font_cn", "宋体")
    body_size = fp.get("body_size", 12)
    line_spacing_val = fp.get("line_spacing", 1.5)
    first_line_indent = fp.get("first_line_indent", 0)

    style = doc.styles["Normal"]
    font = style.font
    font.name = body_font
    font.size = Pt(body_size)
    pf = style.paragraph_format
    pf.line_spacing = line_spacing_val
    pf.space_after = Pt(0)
    pf.space_before = Pt(0)
    if first_line_indent > 0:
        pf.first_line_indent = Cm(first_line_indent * 0.74)

    # --- Heading styles ---
    for level, (hfont_key, hsize_key) in enumerate([
        ("heading1_font", "heading1_size"),
        ("heading2_font", "heading2_size"),
        ("heading3_font", "heading3_size"),
    ], 1):
        hfont = fp.get(hfont_key, "黑体")
        hsize = fp.get(hsize_key, {1: 16, 2: 14, 3: 12}[level])
        hstyle = doc.styles[f"Heading {level}"]
        hstyle.font.name = hfont
        hstyle.font.size = Pt(hsize)
        hstyle.font.bold = True
        hstyle.paragraph_format.line_spacing = line_spacing_val
        hstyle.paragraph_format.space_before = Pt(12)
        hstyle.paragraph_format.space_after = Pt(6)

    # Document title
    title = doc.add_heading(meta.get("title", "Literature Review"), level=0)
    if fp.get("title_page"):
        doc.add_page_break()

    # Parse markdown text line by line
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]

        # Empty line
        if not line.strip():
            i += 1
            continue

        # Heading detection
        heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
        if heading_match:
            level = min(len(heading_match.group(1)), 3)  # cap at h3 in docx
            doc.add_heading(heading_match.group(2), level=level)
            i += 1
            continue

        # Table detection: lines containing | ... |
        if line.strip().startswith("|") and line.strip().endswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            _add_table(doc, table_lines)
            continue

        # Regular paragraph (collect consecutive non-empty, non-special lines)
        para_lines = []
        while i < len(lines) and lines[i].strip() and not lines[i].startswith("#") and not lines[i].strip().startswith("|"):
            para_lines.append(lines[i])
            i += 1

        if para_lines:
            para_text = " ".join(para_lines)
            p = doc.add_paragraph()
            _add_formatted_text(p, para_text)

    # Save to bytes
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()


def _add_table(doc, table_lines: list) -> None:
    """Parse markdown table lines and add a table to the document."""
    if len(table_lines) < 2:
        return

    def parse_row(row_line: str) -> list[str]:
        return [cell.strip() for cell in row_line.strip("|").split("|")]

    # Skip separator line (e.g., |---|---|)
    header = parse_row(table_lines[0])
    data_rows = [parse_row(r) for r in table_lines[1:] if "---" not in r]

    if not header or not data_rows:
        return

    table = doc.add_table(rows=1 + len(data_rows), cols=len(header))
    table.style = "Light Grid Accent 1"

    for j, cell_text in enumerate(header):
        cell = table.rows[0].cells[j]
        cell.text = cell_text
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True

    for row_idx, row_data in enumerate(data_rows, 1):
        for col_idx, cell_text in enumerate(row_data):
            if col_idx < len(header):
                table.rows[row_idx].cells[col_idx].text = cell_text


def _add_formatted_text(paragraph, text: str) -> None:
    """Add text with basic bold/italic formatting to a docx paragraph."""
    # Split on bold (**text**) and italic (*text*)
    pattern = re.compile(r'(\*\*(.+?)\*\*|\*(.+?)\*)')
    last_end = 0
    for match in pattern.finditer(text):
        # Plain text before match
        if match.start() > last_end:
            paragraph.add_run(text[last_end:match.start()])
        if match.group(2):  # bold
            run = paragraph.add_run(match.group(2))
            run.bold = True
        elif match.group(3):  # italic
            run = paragraph.add_run(match.group(3))
            run.italic = True
        last_end = match.end()
    # Remaining text
    if last_end < len(text):
        paragraph.add_run(text[last_end:])


def export_text(text: str) -> bytes:
    """Plain text export."""
    return text.encode("utf-8")


def export_latex(text: str, metadata: dict | None = None) -> bytes:
    """Convert Markdown text to a basic LaTeX article document."""
    import markdown
    from html.parser import HTMLParser

    meta = metadata or {}
    title = meta.get("title", "Literature Review")
    date_str = meta.get("date", datetime.now().strftime("%Y-%m-%d"))

    # Simple Markdown → LaTeX conversion
    latex_body = _markdown_to_latex(text)

    latex_template = (
        "\\documentclass[a4paper,12pt]{{article}}\n"
        "\\usepackage[UTF8]{{ctex}}\n"
        "\\usepackage{{hyperref}}\n"
        "\\usepackage{{geometry}}\n"
        "\\geometry{{margin=2.5cm}}\n"
        "\\usepackage{{booktabs}}\n"
        "\\usepackage{{array}}\n"
        "\\usepackage{{graphicx}}\n\n"
        "\\title{{{title}}}\n"
        "\\date{{{date}}}\n\n"
        "\\begin{{document}}\n"
        "\\maketitle\n\n"
        "{body}\n\n"
        "\\end{{document}}\n"
    ).format(title=title, date=date_str, body=latex_body)

    return latex_template.encode("utf-8")


def _markdown_to_latex(text: str) -> str:
    """Basic Markdown to LaTeX converter for academic papers."""
    import re

    lines = text.split("\n")
    result = []
    in_table = False
    table_rows = []
    in_figure_desc = False

    i = 0
    while i < len(lines):
        line = lines[i]

        # Skip figure descriptions (they're for image generation, not for paper text)
        if line.strip() == "[FIGURE:":
            in_figure_desc = True
            i += 1
            continue
        if in_figure_desc:
            if line.strip() == "[/FIGURE]":
                in_figure_desc = False
            i += 1
            continue

        # Headings
        heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
        if heading_match:
            level = len(heading_match.group(1))
            heading_text = _latex_escape(heading_match.group(2))
            if level == 1:
                result.append(f"\\section{{{heading_text}}}")
            elif level == 2:
                result.append(f"\\subsection{{{heading_text}}}")
            elif level == 3:
                result.append(f"\\subsubsection{{{heading_text}}}")
            elif level >= 4:
                result.append(f"\\paragraph{{{heading_text}}}")
            i += 1
            continue

        # Tables
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(stripped)
            i += 1
            continue
        else:
            if in_table:
                result.append(_table_rows_to_latex(table_rows))
                table_rows = []
                in_table = False
            # Fall through to paragraph handling

        # Empty line
        if not line.strip():
            result.append("")
            i += 1
            continue

        # Protect LaTeX commands with placeholders before escaping plain text
        latex_markers: dict[str, str] = {}
        marker_idx = 0

        def _protect(pattern, repl_template):
            nonlocal marker_idx
            def _repl(m):
                nonlocal marker_idx
                marker = f"\x00LATEX{marker_idx}\x00"
                marker_idx += 1
                latex_markers[marker] = repl_template.format(m.group(1))
                return marker
            return re.sub(pattern, _repl, line)

        line = _protect(r'\*\*(.+?)\*\*', r'\textbf{{{}}}')
        line = _protect(r'\*(.+?)\*', r'\textit{{{}}}')
        line = _protect(r'`(.+?)`', r'\texttt{{{}}}')

        # Escape plain text
        line = _latex_escape(line)

        # Restore LaTeX commands
        for marker, cmd in latex_markers.items():
            line = line.replace(marker, cmd)

        result.append(line)
        i += 1

    # Close any remaining table
    if in_table and table_rows:
        result.append(_table_rows_to_latex(table_rows))

    return "\n".join(result)


def _table_rows_to_latex(rows: list) -> str:
    """Convert Markdown table rows to LaTeX tabular."""
    if len(rows) < 2:
        return ""

    def parse_row(r):
        return [cell.strip() for cell in r.strip("|").split("|")]

    header = parse_row(rows[0])
    data_rows = [parse_row(r) for r in rows[1:] if "---" not in r]
    ncols = len(header)

    latex = ["\\begin{table}[htbp]", "\\centering",
             f"\\begin{{tabular}}{{{'l' * ncols}}}", "\\toprule"]
    latex.append(" & ".join(header) + " \\\\")
    latex.append("\\midrule")
    for row in data_rows:
        latex.append(" & ".join(row[:ncols]) + " \\\\")
    latex.append("\\bottomrule")
    latex.append("\\end{tabular}")
    latex.append("\\end{table}")

    return "\n".join(latex)


def _latex_escape(text: str) -> str:
    """Escape special LaTeX characters."""
    escapes = [
        ('\\', '\\textbackslash{}'),
        ('&', '\\&'),
        ('%', '\\%'),
        ('$', '\\$'),
        ('#', '\\#'),
        ('_', '\\_'),
        ('{', '\\{'),
        ('}', '\\}'),
        ('~', '\\textasciitilde{}'),
        ('^', '\\textasciicircum{}'),
    ]
    # Don't escape backslash if it's already a LaTeX command
    for char, escaped in escapes:
        if char == '\\':
            text = text.replace(char, escaped)
        else:
            text = text.replace(char, escaped)
    return text


def export_pdf(text: str, metadata: dict | None = None, format_params: dict | None = None) -> bytes:
    """Convert Markdown text to PDF — generates a formatted DOCX first, then converts to PDF.

    On Windows, uses Microsoft Word COM automation.
    On other platforms, returns the DOCX as a fallback with a warning.
    """
    import tempfile
    import os

    docx_bytes = export_docx(text, metadata, format_params)

    # Try Word COM automation (Windows only)
    try:
        import pythoncom
        from win32com import client as win32

        pythoncom.CoInitialize()
        word = win32.Dispatch("Word.Application")
        word.Visible = False

        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp_docx:
            tmp_docx.write(docx_bytes)
            docx_path = tmp_docx.name

        pdf_path = docx_path.replace(".docx", ".pdf")

        doc = word.Documents.Open(docx_path)
        doc.SaveAs(pdf_path, FileFormat=17)  # 17 = PDF
        doc.Close()
        word.Quit()

        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()

        os.unlink(docx_path)
        os.unlink(pdf_path)

        return pdf_bytes

    except (ImportError, Exception):
        # Fallback: if Word or pywin32 not available, return a helpful message
        raise RuntimeError(
            "PDF export requires Microsoft Word and pywin32 on Windows. "
            "Run: pip install pywin32"
        )
