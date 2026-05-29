"""PDF text extraction and metadata parsing."""

import os
import re
from dataclasses import dataclass, field


@dataclass
class PaperData:
    filename: str
    file_size_kb: float
    page_count: int = 0
    title: str = ""
    authors: str = ""
    abstract: str = ""
    full_text: str = ""
    language: str = "unknown"
    token_count: int = 0
    selected: bool = True
    warning: str = ""
    error: str = ""
    metadata_raw: dict = field(default_factory=dict)


MAX_PDF_SIZE_MB = 100  # Maximum PDF file size before warning


def extract_pdf(file_path: str) -> PaperData | None:
    """Extract text and metadata from a PDF. Returns None on complete failure."""
    filename = os.path.basename(file_path)
    file_size_kb = round(os.path.getsize(file_path) / 1024, 1)

    if file_size_kb > MAX_PDF_SIZE_MB * 1024:
        paper = PaperData(filename=filename, file_size_kb=file_size_kb)
        paper.error = f"PDF 文件过大（{file_size_kb / 1024:.0f} MB），超过上限 {MAX_PDF_SIZE_MB} MB，请拆分后上传。"
        return paper

    paper = PaperData(filename=filename, file_size_kb=file_size_kb)

    # --- Primary extraction: PyMuPDF ---
    try:
        import fitz
        doc = fitz.open(file_path)
    except Exception as e:
        return _try_pdfplumber_fallback(file_path, paper)

    try:
        if doc.is_encrypted:
            paper.error = "Password-protected PDF"
            doc.close()
            return paper

        paper.page_count = doc.page_count
        paper.metadata_raw = doc.metadata or {}
        _parse_metadata(paper, doc)

        full_text = _extract_text_pymupdf(doc)
        doc.close()

        if not full_text or len(full_text.strip()) < 50:
            if paper.page_count > 3:
                paper.warning = "Possibly scanned PDF (image-only), no extractable text"
            # Try pdfplumber fallback
            return _try_pdfplumber_fallback(file_path, paper)

        paper.full_text = clean_text(full_text)
        paper.abstract = paper.full_text[:500]
        paper.language = detect_language(paper.full_text)

    except Exception as e:
        paper.error = f"Extraction failed: {e}"

    return paper


def _try_pdfplumber_fallback(file_path: str, paper: PaperData) -> PaperData:
    """Fallback extraction using pdfplumber."""
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            paper.page_count = len(pdf.pages)
            if not paper.metadata_raw:
                paper.metadata_raw = pdf.metadata or {}
                _parse_metadata(paper, None)
            texts = []
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    texts.append(t)
            full_text = "\n".join(texts)
            if full_text.strip():
                paper.full_text = clean_text(full_text)
                paper.abstract = paper.full_text[:500]
                paper.language = detect_language(paper.full_text)
            elif not paper.warning:
                paper.warning = "No extractable text found"
    except Exception as e:
        if not paper.error:
            paper.error = f"Both extractors failed: {e}"
    return paper


def _parse_metadata(paper: PaperData, doc) -> None:
    """Extract title and authors from PDF metadata or filename fallback."""
    raw = paper.metadata_raw

    title = raw.get("title", "").strip()
    author = raw.get("author", "").strip()

    # Clean up common PDF metadata artifacts
    if title:
        title = re.sub(r'\s+', ' ', title)
        # Remove trailing junk like "Microsoft Word - "
        title = re.sub(r'^Microsoft Word\s*[-–—]\s*', '', title)
    if author:
        author = re.sub(r'\s+', ' ', author)
        author = re.sub(r';+\s*$', '', author)

    paper.title = title if title else _filename_to_title(paper.filename)
    paper.authors = author if author else "Unknown"


def _filename_to_title(filename: str) -> str:
    """Derive a title from filename when metadata is missing."""
    name = os.path.splitext(filename)[0]
    # Replace common separators
    name = re.sub(r'[-_]+', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name if name else "Untitled"


def _extract_text_pymupdf(doc) -> str:
    """Extract text from PyMuPDF document, handling multi-column layouts."""
    texts = []
    for page in doc:
        blocks = page.get_text("blocks")
        if not blocks:
            texts.append(page.get_text("text"))
            continue

        # Sort blocks by vertical then horizontal position (top-to-bottom, left-to-right)
        blocks_sorted = sorted(blocks, key=lambda b: (round(b[1], 0), b[0]))

        # Detect two-column layout: check if blocks cluster around left/right halves
        page_w = page.rect.width
        left_blocks = [b for b in blocks_sorted if b[0] < page_w * 0.55]
        right_blocks = [b for b in blocks_sorted if b[0] >= page_w * 0.55]

        # If significant content on both sides, treat as two-column
        left_chars = sum(len(b[4]) for b in left_blocks)
        right_chars = sum(len(b[4]) for b in right_blocks)
        if right_chars > 0 and left_chars / max(right_chars, 1) < 5:
            # Two-column reading order
            col1 = [b[4] for b in sorted(left_blocks, key=lambda b: b[1])]
            col2 = [b[4] for b in sorted(right_blocks, key=lambda b: b[1])]
            page_text = "\n".join(col1) + "\n" + "\n".join(col2)
        else:
            page_text = "\n".join(b[4] for b in blocks_sorted if b[4].strip())

        texts.append(page_text)

    return "\n\n".join(texts)


def clean_text(text: str) -> str:
    """Normalize whitespace and remove common PDF artifacts."""
    # Replace form feeds and other control chars (keep newlines, tabs)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
    # Collapse 3+ newlines to 2
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Remove excessive spaces
    text = re.sub(r' {3,}', '  ', text)
    # Remove hyphenation at line breaks (common in justified PDFs)
    text = re.sub(r'(\w)-\n(\w)', r'\1\2', text)
    # Normalize Unicode
    text = text.replace('‐', '-').replace('‑', '-')
    return text.strip()


def detect_language(text: str) -> str:
    """Heuristic language detection based on CJK character ratio."""
    if not text:
        return "unknown"
    sample = text[:2000]
    cjk_count = sum(1 for c in sample if '一' <= c <= '鿿' or '㐀' <= c <= '䶿')
    total = len(sample)
    cjk_ratio = cjk_count / max(total, 1)
    if cjk_ratio > 0.15:
        return "zh"
    elif cjk_ratio > 0.02:
        return "mixed"
    return "en"
