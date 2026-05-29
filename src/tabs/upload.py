"""Tab 1: Upload PDF papers and extract text/metadata."""

import os
import tempfile
import time

import streamlit as st

from src.i18n import t
from src.session_manager import KEY_PAPERS, KEY_EXTRACTION_DONE
from src.pdf_processor import extract_pdf, PaperData
from src.token_counter import estimate_tokens, format_tokens


def render():
    """Render the upload tab."""
    st.header(t("upload.header"))
    st.caption(t("upload.caption"))

    uploaded_files = st.file_uploader(
        t("upload.file_uploader"),
        type=["pdf"],
        accept_multiple_files=True,
        key="pdf_uploader",
        help=t("upload.file_uploader_help"),
    )

    if not uploaded_files:
        st.info(t("upload.no_files"))
        return

    st.write(t("upload.file_count", count=len(uploaded_files)))

    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button(t("upload.extract_btn"), type="primary", use_container_width=True):
            _process_pdfs(uploaded_files)

    # Show extraction results
    papers = st.session_state[KEY_PAPERS]
    if papers:
        st.divider()
        st.subheader(t("upload.extract_result", count=len(papers)))

        ok = sum(1 for p in papers if not p.error)
        warn = sum(1 for p in papers if p.warning and not p.error)
        err = sum(1 for p in papers if p.error)

        cols = st.columns(3)
        cols[0].metric(t("upload.metric_ok"), f"{ok} {t('upload.metric_ok_unit')}".strip())
        cols[1].metric(t("upload.metric_warn"), f"{warn} {t('upload.metric_warn_unit')}".strip())
        cols[2].metric(t("upload.metric_err"), f"{err} {t('upload.metric_err_unit')}".strip())

        if err > 0:
            with st.expander(t("upload.expander_errors")):
                for p in papers:
                    if p.error:
                        st.warning(f"**{p.filename}**：{p.error}")

        if warn > 0:
            with st.expander(t("upload.expander_warnings")):
                for p in papers:
                    if p.warning and not p.error:
                        st.info(f"**{p.filename}**：{p.warning}")


def _process_pdfs(uploaded_files):
    """Batch-extract PDF text with progress bar."""
    papers = []
    progress = st.progress(0, t("upload.progress_extracting"))
    status = st.empty()

    for i, file in enumerate(uploaded_files):
        status.text(t("upload.progress_processing", name=file.name, i=i+1, total=len(uploaded_files)))

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(file.read())
            tmp_path = tmp.name

        try:
            paper = extract_pdf(tmp_path)
            if paper:
                paper.token_count = estimate_tokens(paper.full_text)
                papers.append(paper)
                status.text(
                    f"✓ {paper.title[:60]}… — "
                    f"{paper.page_count} 页，约 {format_tokens(paper.token_count)} tokens"
                )
        except Exception as e:
            papers.append(PaperData(
                filename=file.name, file_size_kb=0,
                error=f"提取异常：{e}", selected=False,
            ))
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

        progress.progress((i + 1) / len(uploaded_files))

    st.session_state[KEY_PAPERS] = papers
    st.session_state[KEY_EXTRACTION_DONE] = True
    status.text(t("upload.extract_done", count=len(papers)))
    time.sleep(1)
    status.empty()
