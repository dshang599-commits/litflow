"""Tab 2: Review & select papers with AI summaries."""
import streamlit as st
from src.i18n import t, get_lang
from src.session_manager import (
    KEY_PAPERS, KEY_API_KEY, KEY_PROVIDER, KEY_MODEL,
    KEY_PAPER_SUMMARIES, KEY_OUTPUT_CONFIG,
)
from src.token_counter import estimate_tokens, format_tokens, MODEL_CONTEXT_LIMITS, FALLBACK_CONTEXT_LIMIT
from src.prompt_templates import FIELD_OPTIONS, FIELD_ENGLISH
from src.services.llm import call_llm, track_api_call


def _generate_paper_summary(paper, paper_idx: int, target_lang: str) -> str:
    """为单篇论文生成摘要。返回摘要文本，失败返回错误信息。"""
    api_key = st.session_state[KEY_API_KEY]
    provider = st.session_state[KEY_PROVIDER]
    model = st.session_state[KEY_MODEL]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    field_name = FIELD_OPTIONS.get(config.field, "材料科学与工程")

    # 取论文全文的摘要片段（前 8000 字符，控制成本）
    text_sample = paper.full_text if paper.full_text else paper.abstract

    if target_lang == "zh":
        prompt = (
            f"你是{field_name}领域的研究员。请用中文总结以下论文的核心内容，300-500字：\n\n"
            f"标题：{paper.title}\n作者：{paper.authors}\n\n"
            f"请包括：1)研究目的 2)方法 3)主要发现 4)结论。不要编造信息。\n\n"
            f"原文：\n{text_sample}"
        )
        system = f"你是{field_name}领域的学术助手。请用简洁的中文回复。"
    else:
        prompt = (
            f"You are a researcher in {FIELD_ENGLISH.get(config.field, 'materials science')}. "
            f"Summarize the following paper in English, 200-300 words:\n\n"
            f"Title: {paper.title}\nAuthors: {paper.authors}\n\n"
            f"Include: 1) Objective 2) Methods 3) Key Findings 4) Conclusions. Do not fabricate.\n\n"
            f"Text:\n{text_sample}"
        )
        system = "You are an academic assistant. Reply concisely in English."

    messages = [{"role": "user", "content": prompt}]

    try:
        text = call_llm(provider, api_key, system, messages, model, max_tokens=1024)
        track_api_call(system + prompt, text)
        return text
    except Exception as e:
        return f"生成失败: {e}"


def render():
    st.header(t("review.header"))
    st.caption(t("review.caption"))

    papers = st.session_state[KEY_PAPERS]

    if not papers:
        st.info(t("review.no_papers"))
        return

    # 批量操作
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button(t("review.select_all"), use_container_width=True):
            for p in papers:
                p.selected = True
            st.rerun()
    with col2:
        if st.button(t("review.deselect_all"), use_container_width=True):
            for p in papers:
                p.selected = False
            st.rerun()
    with col3:
        selected = sum(1 for p in papers if p.selected)
        total_tokens = sum(p.token_count for p in papers if p.selected)
        st.metric(t("review.selected_label"), f"{selected}/{len(papers)}", delta=f"{format_tokens(total_tokens)} tokens")

    st.divider()

    # 论文卡片网格（每行2张卡片）
    for row_start in range(0, len(papers), 2):
        row_papers = papers[row_start:row_start+2]
        cols = st.columns(2, gap="medium")
        for col_idx, paper in enumerate(row_papers):
            i = row_start + col_idx
            status_icon = "❌" if paper.error else ("⚠️" if paper.warning else "📄")
            title_display = paper.title[:60] + ("…" if len(paper.title) > 60 else "")
            lang_label = t("review.lang_zh") if paper.language == "zh" else (t("review.lang_mixed") if paper.language == "mixed" else t("review.lang_en"))

            with cols[col_idx]:
                # 卡片容器
                with st.container():
                    # 卡片头部：序号 + 勾选 + 状态
                    top_cols = st.columns([0.08, 0.7, 0.22])
                    with top_cols[0]:
                        st.caption(f"#{i+1}")
                    with top_cols[1]:
                        paper.selected = st.checkbox(
                            title_display,
                            value=paper.selected,
                            key=f"sel_card_{i}",
                            help=f"作者：{paper.authors}",
                        )
                    with top_cols[2]:
                        if paper.token_count > 0:
                            st.caption(f"≈{format_tokens(paper.token_count)}")

                    # Meta 信息行
                    st.caption(f"{status_icon} {paper.authors[:40]} · {paper.page_count} {t('review.paper_pages')} · {lang_label}")

                    # 详情
                    with st.expander(t("review.expander_detail")):
                        if paper.error:
                            st.error(paper.error)
                        if paper.warning:
                            st.warning(paper.warning)
                        st.text(t("review.paper_file_info", filename=paper.filename, size=paper.file_size_kb, chars=len(paper.full_text)))

                        st.divider()
                        st.caption(f"**{t('review.ai_summary')}**")
                        summaries = st.session_state[KEY_PAPER_SUMMARIES]
                        paper_sid = f"paper_{i}"
                        summary_lang = st.radio(
                            t("review.summary_lang"), options=["zh", "en"],
                            format_func=lambda x: t("review.summary_lang_zh") if x == "zh" else t("review.summary_lang_en"),
                            horizontal=True, key=f"lang_{i}",
                            label_visibility="collapsed",
                        )
                        existing = summaries.get(paper_sid, {}).get(summary_lang, "")
                        if existing:
                            if existing.startswith("生成失败") or existing.startswith("Generation failed"):
                                st.error(existing)
                            else:
                                st.success(existing)
                            if st.button(t("review.regen_btn"), key=f"regen_{i}"):
                                if paper_sid not in summaries:
                                    summaries[paper_sid] = {}
                                summaries[paper_sid][summary_lang] = ""
                                st.rerun()
                        else:
                            gen_disabled = not st.session_state[KEY_API_KEY]
                            if st.button(t("review.gen_summary_btn"), key=f"sum_{i}", disabled=gen_disabled):
                                with st.spinner(t("review.summary_running")):
                                    result = _generate_paper_summary(paper, i, summary_lang)
                                    if paper_sid not in summaries:
                                        summaries[paper_sid] = {}
                                    summaries[paper_sid][summary_lang] = result
                                    st.session_state[KEY_PAPER_SUMMARIES] = summaries
                                    st.rerun()
                            if gen_disabled:
                                st.caption(t("review.need_api_key"))
    st.divider()

    # Token 汇总
    selected_papers = [p for p in papers if p.selected]
    if selected_papers:
        total = sum(p.token_count for p in selected_papers)
        limit = MODEL_CONTEXT_LIMITS.get(st.session_state[KEY_MODEL], FALLBACK_CONTEXT_LIMIT)
        pct = total / limit * 100 if limit > 0 else 0
        st.markdown(
            t("review.token_summary", used=format_tokens(total), limit=format_tokens(limit), pct=pct)
        )
        st.progress(min(pct / 100, 1.0))
        if pct > 90:
            st.error(t("review.token_too_high"))


# ============================================================
# 标签页 4：生成
# ============================================================
