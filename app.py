"""文献综述生成器 — Streamlit Web 应用。

上传 PDF 论文，配置输出要求，通过 Claude 或 DeepSeek API 自动生成文献综述或会议论文。
"""

import os
import re
import tempfile
import time
from datetime import datetime

import streamlit as st

# --- 页面配置（必须放在第一个 Streamlit 调用）---
st.set_page_config(
    page_title="LitFlow — AI Literature Review Generator",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- 导入 ---
from src.session_manager import (
    init_session,
    KEY_PAPERS,
    KEY_API_KEY,
    KEY_PROVIDER,
    KEY_MODEL,
    KEY_OUTPUT_CONFIG,
    KEY_GENERATED_TEXT,
    KEY_TOKEN_BUDGET,
    KEY_EXTRACTION_DONE,
    KEY_GENERATION_RUNNING,
    KEY_IMG_PROVIDER,
    KEY_IMG_API_KEY,
    KEY_IMG_GENERATED,
    KEY_IMG_RUNNING,
    KEY_PAPER_SUMMARIES,
    KEY_OUTLINE,
    KEY_ARCHITECTURE_DIAGRAM,
    KEY_OUTLINE_CONFIRMED,
    KEY_TRANSLATED_TEXT,
    KEY_TRANSLATING,
    KEY_TOTAL_INPUT_TOKENS,
    KEY_TOTAL_OUTPUT_TOKENS,
)
from src.pdf_processor import extract_pdf, PaperData
from src.token_counter import (
    estimate_tokens,
    calculate_budget,
    get_budget_color,
    format_tokens,
    MODEL_CONTEXT_LIMITS,
    FALLBACK_CONTEXT_LIMIT,
)
from src.prompt_templates import (
    OutputConfig,
    MODE_LABELS,
    MODE_LABELS_ZH,
    RESEARCH_FIELDS,
    FIELD_OPTIONS,
    FIELD_ENGLISH,
    FIELD_DEFAULT,
    build_full_request,
    build_outline_prompt,
    build_translate_prompt,
    get_field_display_name,
    get_field_category_display_name,
)
from src.optimize_prompts import (
    build_polish_prompt,
    build_expand_shrink_prompt,
    build_deai_prompt,
)
from src.config_manager import load_config, save_config, mask_key
from src.styles import inject_styles
from src.exporter import export_markdown, export_docx, export_text, export_pdf, export_latex
from src.image_generator import (
    get_providers,
    generate_image,
    extract_figure_descriptions,
    build_figure_prompt,
)
from src.i18n import t, get_lang
# Import all provider modules so they self-register into the text_provider registry
import src.deepseek_client  # noqa: F811
import src.claude_client    # noqa: F811
import src.qwen_client      # noqa: F811
import src.openai_client    # noqa: F811
import src.zhipu_client     # noqa: F811

from src.text_provider import (
    get_text_providers,
    get_all_models,
    get_env_var_name,
    get_provider_display_name,
    create_client as unified_create_client,
    stream_generate as unified_stream_generate,
)

# --- 初始化 ---
init_session()

# --- 加载本地配置 ---
_saved = load_config()
st.session_state[KEY_PROVIDER] = _saved.get("text_provider", st.session_state[KEY_PROVIDER])
st.session_state[KEY_MODEL] = _saved.get("text_model", st.session_state[KEY_MODEL])
st.session_state[KEY_IMG_PROVIDER] = _saved.get("img_provider", st.session_state[KEY_IMG_PROVIDER])
if "remember" not in st.session_state:
    st.session_state["remember"] = _saved.get("remember", False)
if _saved.get("remember"):
    if _saved.get("text_api_key") and not st.session_state[KEY_API_KEY]:
        st.session_state[KEY_API_KEY] = _saved["text_api_key"]
    if _saved.get("img_api_key") and not st.session_state[KEY_IMG_API_KEY]:
        st.session_state[KEY_IMG_API_KEY] = _saved["img_api_key"]


# ============================================================
# 侧边栏
# ============================================================
def _render_api_key_input(provider: str, key_id: str, label_map: dict, placeholder_map: dict, help_map: dict):
    """智能 API Key 输入组件：已保存则显示脱敏预览，未保存则显示输入框。

    key_id='text' 对应文本 AI Key，key_id='img' 对应图片 AI Key。
    """
    edit_key = f"editing_{key_id}_key"

    if key_id == "text":
        current_key = st.session_state[KEY_API_KEY]
        key_setter = lambda v: setattr(st.session_state, KEY_API_KEY, v)
        # 尝试从 .env 读取
        if not current_key:
            try:
                from dotenv import load_dotenv
                load_dotenv()
                env_var = get_env_var_name(provider)
                if env_var:
                    env_key = os.getenv(env_var, "")
                    if env_key:
                        current_key = env_key
                        st.session_state[KEY_API_KEY] = env_key
            except Exception:
                pass
    else:
        current_key = st.session_state[KEY_IMG_API_KEY]

    label = label_map.get(provider, "API Key")
    placeholder = placeholder_map.get(provider, "输入 API Key…")
    help_text = help_map.get(provider, "")

    remember_on = st.session_state.get("remember", False)
    has_saved_key = bool(current_key)

    if remember_on and has_saved_key and not st.session_state.get(edit_key, False):
        # 脱敏显示模式
        masked = mask_key(current_key)
        col1, col2 = st.sidebar.columns([3, 1])
        with col1:
            st.text(f"{label}: {masked}")
        with col2:
            if st.button("修改", key=f"edit_btn_{key_id}"):
                st.session_state[edit_key] = True
                st.rerun()
    else:
        # 输入模式
        new_key = st.sidebar.text_input(
            label,
            type="password",
            value=current_key,
            help=help_text,
            placeholder=placeholder,
            key=f"{key_id}_api_key_input",
        )
        if key_id == "text":
            st.session_state[KEY_API_KEY] = new_key
        else:
            st.session_state[KEY_IMG_API_KEY] = new_key

        # 关闭编辑模式
        if st.session_state.get(edit_key, False) and new_key:
            st.session_state[edit_key] = False

    if not current_key and not remember_on:
        label_short = t("sidebar.api_key_warning_text_short") if key_id == "text" else t("sidebar.api_key_warning_img_short")
        st.sidebar.warning(t("sidebar.api_key_warning_text", which=label_short))


def _auto_save_config():
    """当侧边栏状态有变化时，自动保存配置到本地。"""
    config = {
        "text_provider": st.session_state[KEY_PROVIDER],
        "text_api_key": st.session_state[KEY_API_KEY],
        "text_model": st.session_state[KEY_MODEL],
        "img_provider": st.session_state[KEY_IMG_PROVIDER],
        "img_api_key": st.session_state[KEY_IMG_API_KEY],
        "remember": st.session_state.get("remember", False),
    }
    save_config(config)


def render_sidebar():
    st.sidebar.title(t("sidebar.title"))

    # ===== 语言切换 =====
    st.sidebar.radio(
        t("sidebar.language"),
        options=["zh", "en"],
        format_func=lambda x: "中文" if x == "zh" else "English",
        index=0 if get_lang() == "zh" else 1,
        horizontal=True,
        key="language",
    )

    # ===== 文本 AI 设置 =====
    st.sidebar.subheader(t("sidebar.text_ai"))

    text_providers = get_text_providers()
    # 防御：如果 registry 意外为空（新模块导入失败），回退到已知列表
    if not text_providers:
        text_providers = {
            "deepseek": type("P", (), {"display_name": "DeepSeek", "api_key_help": "apikey.help_deepseek", "models": ["deepseek-v4-pro", "deepseek-v4-flash"]})(),
            "claude": type("P", (), {"display_name": "Claude (Anthropic)", "api_key_help": "apikey.help_claude", "models": ["claude-sonnet-4-20250514", "claude-sonnet-4-6"]})(),
            "qwen": type("P", (), {"display_name": "Qwen (通义千问)", "api_key_help": "apikey.help_qwen", "models": ["qwen3-plus"]})(),
            "openai": type("P", (), {"display_name": "OpenAI", "api_key_help": "apikey.help_openai", "models": ["gpt-4o-mini"]})(),
            "zhipu": type("P", (), {"display_name": "Zhipu (智谱 GLM)", "api_key_help": "apikey.help_zhipu", "models": ["glm-4-flash"]})(),
        }

    provider_options = list(text_providers.keys())
    current_provider = st.session_state[KEY_PROVIDER]
    if current_provider not in text_providers:
        current_provider = provider_options[0]

    def _provider_label(pid):
        p = text_providers.get(pid)
        return getattr(p, "display_name", pid) if p else pid

    provider = st.sidebar.selectbox(
        t("sidebar.provider"),
        options=provider_options,
        format_func=_provider_label,
        index=provider_options.index(current_provider),
        help=t("sidebar.model_help"),
    )
    st.session_state[KEY_PROVIDER] = provider

    _render_api_key_input(
        provider=provider,
        key_id="text",
        label_map={pid: _provider_label(pid) + " API Key" for pid in provider_options},
        placeholder_map={pid: "sk-..." for pid in provider_options},
        help_map={pid: t(getattr(text_providers.get(pid), "api_key_help", "")) if getattr(text_providers.get(pid), "api_key_help", "") else "" for pid in provider_options},
    )

    all_models = get_all_models()
    if not all_models:
        all_models = {pid: getattr(p, "models", []) for pid, p in text_providers.items() if p}
    available_models = all_models.get(provider, [])
    if not available_models:
        available_models = ["deepseek-v4-flash"]

    default_model = st.session_state[KEY_MODEL]
    if default_model not in available_models:
        default_model = available_models[0]

    default_idx = available_models.index(default_model) if default_model in available_models else 0
    st.session_state[KEY_MODEL] = st.sidebar.selectbox(
        t("sidebar.model"),
        options=available_models,
        format_func=lambda m: t(f"model.{m}", default=m) if m else m,
        index=default_idx,
    )

    st.sidebar.divider()

    # ===== Token 用量仪表盘 =====
    render_token_gauge()

    st.sidebar.divider()

    # ---- 累计 Token 消耗 ----
    total_in = st.session_state.get(KEY_TOTAL_INPUT_TOKENS, 0)
    total_out = st.session_state.get(KEY_TOTAL_OUTPUT_TOKENS, 0)
    if total_in or total_out:
        st.sidebar.caption(
            f"📊 累计消耗: {format_tokens(total_in)} in / {format_tokens(total_out)} out "
            f"({format_tokens(total_in + total_out)} total)"
        )

    st.sidebar.divider()

    # ===== 图片生成设置 =====
    render_image_sidebar()

    # ===== 记住 API Key =====
    st.sidebar.divider()
    remember = st.sidebar.checkbox(
        t("sidebar.remember"),
        value=st.session_state.get("remember", False),
        help=t("sidebar.remember_help"),
    )
    st.session_state["remember"] = remember

    # 状态改变时自动保存配置
    _auto_save_config()

    st.sidebar.divider()
    st.sidebar.caption(t("sidebar.footer"))


def render_image_sidebar():
    """图片生成提供商选择和 API Key 设置。"""
    st.sidebar.subheader(t("sidebar.image_gen"))

    # 提供商选择
    img_providers = get_providers()
    provider_options = list(img_providers.keys())
    current_provider = st.session_state.get(KEY_IMG_PROVIDER, "nano_banana")
    if current_provider not in provider_options:
        current_provider = provider_options[0]

    selected = st.sidebar.selectbox(
        t("sidebar.image_model"),
        options=provider_options,
        format_func=lambda k: img_providers[k].name,
        index=provider_options.index(current_provider),
        help=t("sidebar.image_model_help"),
    )
    st.session_state[KEY_IMG_PROVIDER] = selected

    provider = img_providers[selected]
    st.sidebar.caption(f"**{'Strengths' if get_lang() == 'en' else '特点'}**: {provider.strengths}")

    # 图片 API Key — 智能输入
    _render_api_key_input(
        provider=selected,
        key_id="img",
        label_map={p.id: p.name + " API Key" for p in img_providers.values()},
        placeholder_map={p.id: t("apikey.placeholder_img") for p in img_providers.values()},
        help_map={p.id: p.api_key_help for p in img_providers.values()},
    )

    # API 获取指引
    with st.sidebar.expander(t("sidebar.api_guide")):
        st.markdown(f"""
**{provider.name}**

- **{'获取地址' if get_lang() == 'zh' else 'Get at'}**: [{provider.api_key_url}]({provider.api_key_url})
- **{'步骤' if get_lang() == 'zh' else 'Steps'}**: {provider.api_key_help}
- **{t('sidebar.api_guide_fee')}**: {'约 $0.03-0.12/张' if get_lang() == 'zh' else '~$0.03-0.12/img'}

---

**{'三家对比' if get_lang() == 'zh' else 'Comparison'}：**

{t('sidebar.api_guide_table_header')}
{t('sidebar.api_guide_nano_row')}
{t('sidebar.api_guide_gpt_row')}
{t('sidebar.api_guide_recraft_row')}
""")


def render_token_gauge():
    """显示 Token 用量彩色进度条。"""
    budget = st.session_state.get(KEY_TOKEN_BUDGET)
    papers = st.session_state[KEY_PAPERS]
    selected_count = sum(1 for p in papers if p.selected)

    st.sidebar.subheader(t("sidebar.token_gauge"))

    if budget:
        color = get_budget_color(budget.pct_used)
        st.sidebar.markdown(
            f"{t('sidebar.token_used')} **{format_tokens(budget.total_used)}** / "
            f"**{format_tokens(budget.context_limit)}** "
            f"（{budget.pct_used:.0f}%）"
        )
        st.sidebar.progress(min(budget.pct_used / 100, 1.0))

        cols = st.sidebar.columns(2)
        with cols[0]:
            st.caption(f"{t('sidebar.token_papers')}: {format_tokens(budget.messages_tokens)}")
        with cols[1]:
            st.caption(f"{t('sidebar.token_remaining')}: {format_tokens(budget.remaining)}")

        if budget.warning == "exceeded":
            st.sidebar.error(t("sidebar.token_exceeded"))
        elif budget.warning == "critical":
            st.sidebar.warning(t("sidebar.token_critical"))
        elif budget.warning == "high":
            st.sidebar.info(t("sidebar.token_high"))
    else:
        total_tokens = sum(p.token_count for p in papers if p.selected)
        if total_tokens > 0:
            limit = MODEL_CONTEXT_LIMITS.get(st.session_state[KEY_MODEL], FALLBACK_CONTEXT_LIMIT)
            st.sidebar.markdown(
                f"{t('sidebar.token_papers')} **{format_tokens(total_tokens)}** / {t('sidebar.token_remaining')} **{format_tokens(limit)}**"
            )
        else:
            st.sidebar.caption(t("sidebar.token_no_papers"))

    if selected_count > 0:
        st.sidebar.caption(t("sidebar.token_selected_count", count=selected_count))


# ============================================================
# 标签页 1：上传
# ============================================================
def render_tab_upload():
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
        extract_btn = st.button(t("upload.extract_btn"), type="primary", use_container_width=True)

    if extract_btn:
        process_pdfs(uploaded_files)

    # 显示提取结果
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


def process_pdfs(uploaded_files):
    """批量提取 PDF 文本，带进度条。"""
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
                filename=file.name,
                file_size_kb=0,
                error=f"提取异常：{e}",
                selected=False,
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


# ============================================================
# 标签页 2：审阅论文
# ============================================================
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
        text = _call_llm(provider, api_key, system, messages, model, max_tokens=1024)
        _track_api_call(system + prompt, text)
        return text
    except Exception as e:
        return f"生成失败: {e}"


def render_tab_review():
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
# 标签页 3：配置输出
# ============================================================
def _extract_format_text(uploaded_file) -> str:
    """Extract text from an uploaded format requirements file (PDF/Word/TXT)."""
    import tempfile

    suffix = uploaded_file.name.rsplit(".", 1)[-1].lower() if "." in uploaded_file.name else "txt"
    with tempfile.NamedTemporaryFile(suffix=f".{suffix}", delete=False) as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name

    try:
        if suffix == "txt":
            return uploaded_file.read().decode("utf-8", errors="replace")
        elif suffix == "pdf":
            from src.pdf_processor import extract_pdf
            paper = extract_pdf(tmp_path)
            return paper.full_text if paper else ""
        elif suffix == "docx":
            from docx import Document
            doc = Document(tmp_path)
            return "\n".join(p.text for p in doc.paragraphs)
    except Exception as e:
        # Return empty on failure; caller will still show review stage
        return ""
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def render_tab_configure():
    st.header(t("configure.header"))
    st.caption(t("configure.caption"))

    config = st.session_state[KEY_OUTPUT_CONFIG]

    col1, col2 = st.columns(2)

    with col1:
        mode_keys = list(MODE_LABELS_ZH.keys())
        default_mode_idx = mode_keys.index(config.mode) if config.mode in mode_keys else 0
        config.mode = st.radio(
            t("configure.mode_label"),
            options=mode_keys,
            format_func=lambda k: t(f"configure.mode_{k}"),
            index=default_mode_idx,
            help=t("configure.mode_help"),
        )

        config.language = st.radio(
            t("configure.language_label"),
            options=["zh", "en"],
            format_func=lambda x: t("configure.language_zh") if x == "zh" else t("configure.language_en"),
            index=0 if config.language == "zh" else 1,
        )

        # 研究领域选择（大类 → 小类 二级级联）
        # 初始化 session state
        if "field_category" not in st.session_state:
            for cat, subfields in RESEARCH_FIELDS.items():
                if config.field in subfields:
                    st.session_state["field_category"] = cat
                    break
            else:
                st.session_state["field_category"] = "工学"
        if "field_sub" not in st.session_state:
            st.session_state["field_sub"] = config.field

        categories = list(RESEARCH_FIELDS.keys())
        cat_idx = categories.index(st.session_state["field_category"]) if st.session_state["field_category"] in categories else 0
        selected_category = st.selectbox(
            t("configure.field_category"),
            options=categories,
            format_func=lambda c: get_field_category_display_name(c),
            index=cat_idx,
            key="field_category_select",
            help=t("configure.field_category_help"),
        )

        # 大类变化时同步更新二级选项
        if selected_category != st.session_state["field_category"]:
            st.session_state["field_category"] = selected_category
            new_subfields = RESEARCH_FIELDS.get(selected_category, {})
            st.session_state["field_sub"] = list(new_subfields.keys())[0] if new_subfields else FIELD_DEFAULT
            config.field = st.session_state["field_sub"]
            st.rerun()

        # 二级学科选择
        subfields = RESEARCH_FIELDS.get(selected_category, {})
        sub_keys = list(subfields.keys())
        current_sub = st.session_state["field_sub"]
        if current_sub not in sub_keys:
            current_sub = sub_keys[0] if sub_keys else FIELD_DEFAULT
            st.session_state["field_sub"] = current_sub
        sub_idx = sub_keys.index(current_sub) if current_sub in sub_keys else 0
        selected_sub = st.selectbox(
            t("configure.field_sub"),
            options=sub_keys,
            format_func=lambda k: get_field_display_name(k),
            index=sub_idx,
            key="field_sub_select",
            help=t("configure.field_sub_help"),
        )
        st.session_state["field_sub"] = selected_sub
        config.field = selected_sub
        st.caption(t("configure.field_english", name=FIELD_ENGLISH.get(config.field, '')))

        config.citation_style = st.selectbox(
            t("configure.citation_style"),
            options=["numbered", "author_year", "GB/T 7714"],
            format_func=lambda x: {
                "numbered": t("configure.citation_numbered"),
                "author_year": t("configure.citation_author_year"),
                "GB/T 7714": t("configure.citation_gbt"),
            }[x],
            index=0,
        )

    with col2:
        config.topic = st.text_input(
            t("configure.topic"),
            value=config.topic,
            placeholder=t("configure.topic_placeholder"),
            help=t("configure.topic_help"),
        )

        config.focus_area = st.text_area(
            t("configure.focus_area"),
            value=config.focus_area,
            height=180,
            placeholder=t("configure.focus_area_placeholder"),
            help=t("configure.focus_area_help"),
        )

        config.target_length = st.slider(
            t("configure.target_length"),
            min_value=1500,
            max_value=100000,
            value=config.target_length,
            step=1000,
            help=t("configure.target_length_help"),
        )

        config.include_tables = st.checkbox(
            t("configure.include_tables"),
            value=config.include_tables,
            help=t("configure.include_tables_help"),
        )

    # 自定义模式
    if config.mode == "custom":
        st.divider()
        config.custom_instructions = st.text_area(
            t("configure.custom_instructions"),
            value=config.custom_instructions,
            height=200,
            placeholder=t("configure.custom_placeholder"),
        )

    st.session_state[KEY_OUTPUT_CONFIG] = config

    # 预览 Token 用量
    papers = st.session_state[KEY_PAPERS]
    selected = [p for p in papers if p.selected]
    if selected:
        st.divider()
        st.subheader(t("configure.token_preview"))

        system, user = build_full_request(config.mode, papers, config)
        budget = calculate_budget(
            papers, system, user,
            model=st.session_state[KEY_MODEL],
            output_max_tokens=min(config.target_length * 3, 32000),
        )
        st.session_state[KEY_TOKEN_BUDGET] = budget

        cols = st.columns(4)
        cols[0].metric(t("configure.token_paper_content"), format_tokens(budget.messages_tokens))
        cols[1].metric(t("configure.token_system_prompt"), format_tokens(budget.system_prompt_tokens))
        cols[2].metric(t("configure.token_output_reserved"), format_tokens(budget.output_max_tokens))
        cols[3].metric(t("configure.token_remaining_space"), format_tokens(budget.remaining),
                       delta=t("configure.token_used_pct", pct=budget.pct_used))

        if budget.warning == "exceeded":
            st.error(t("configure.token_exceeded"))
        elif budget.warning == "critical":
            st.warning(t("configure.token_critical"))


# ============================================================
# 标签页 4：生成
# ============================================================
def _on_outline_click():
    """大纲生成按钮回调 — 在 widget 重新渲染前设置 flag，避免时序竞争。"""
    st.session_state["_do_outline_gen"] = True


def _on_body_click():
    """正文生成按钮回调 — 同上。"""
    st.session_state["_do_body_gen"] = True


def render_tab_generate():
    st.header(t("generate.header"))

    papers = st.session_state[KEY_PAPERS]
    selected = [p for p in papers if p.selected]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    api_key = st.session_state[KEY_API_KEY]
    provider = st.session_state[KEY_PROVIDER]
    has_outline = bool(st.session_state[KEY_OUTLINE])
    has_confirmed = st.session_state[KEY_OUTLINE_CONFIRMED]

    if not selected:
        st.warning(t("generate.no_papers"))
        return
    if not api_key:
        st.warning(t("generate.no_api_key", provider_name=get_provider_display_name(provider)))
        return

    budget = st.session_state.get(KEY_TOKEN_BUDGET)
    if budget and budget.warning == "exceeded":
        st.error(t("generate.token_exceeded"))
        return

    provider_label = get_provider_display_name(provider)
    st.info(
        t("generate.ready",
          mode=MODE_LABELS_ZH[config.mode],
          lang=t("configure.language_zh") if config.language == "zh" else t("configure.language_en"),
          provider=provider_label,
          count=len(selected))
    )

    # ================================================
    # 阶段 1：生成大纲和架构图
    # ================================================
    st.divider()
    st.subheader(t("generate.phase1_title"))

    col1, col2 = st.columns([1, 3])
    with col1:
        st.button(
            t("generate.outline_btn"),
            type="secondary",
            use_container_width=True,
            disabled=has_confirmed or st.session_state.get(KEY_GENERATION_RUNNING, False),
            on_click=_on_outline_click,
            key="trigger_outline",
        )
    with col2:
        if has_confirmed:
            st.success(t("generate.outline_confirmed"))
        elif has_outline:
            st.info(t("generate.outline_review_hint"))
        else:
            st.caption(t("generate.outline_placeholder"))

    if st.session_state.pop("_do_outline_gen", False):
        st.session_state[KEY_GENERATION_RUNNING] = True
        try:
            with st.spinner(t("generate.generating_outline")):
                _run_outline_generation(papers, config, api_key, provider)
        except Exception as e:
            st.session_state["_outline_error"] = str(e)[:500]
        finally:
            st.session_state[KEY_GENERATION_RUNNING] = False
        st.rerun()

    # 显示大纲生成错误（如有）
    outline_error = st.session_state.pop("_outline_error", "")
    if outline_error:
        st.error(f"大纲生成失败: {outline_error}")

    # 显示并编辑大纲
    if has_outline and not has_confirmed:
        raw_outline = st.session_state[KEY_OUTLINE]
        raw_diagram = st.session_state[KEY_ARCHITECTURE_DIAGRAM]

        # 提取 mermaid 代码
        mermaid_match = re.search(r'```mermaid\s*\n(.*?)```', raw_outline, re.DOTALL)
        mermaid_code = mermaid_match.group(1).strip() if mermaid_match else raw_diagram

        # 纯文本大纲（去掉 mermaid 代码块）
        outline_text = raw_outline
        if mermaid_match:
            outline_text = raw_outline[:mermaid_match.start()] + raw_outline[mermaid_match.end():]
        outline_text = outline_text.strip()

        # 当前生效的大纲（可能是用户编辑过的）
        active_outline = st.session_state.get("active_outline", outline_text)
        active_diagram = st.session_state.get("active_diagram", mermaid_code)

        # ---- 操作按钮（先放按钮，用户进来了直接能看到）----
        edit_mode = st.session_state.get("outline_edit_mode", "")

        st.info(t("generate.outline_review_tip"))
        col1, col2, col3 = st.columns(3)
        with col1:
            if edit_mode != "manual":
                if st.button(t("generate.outline_edit_manual"), use_container_width=True):
                    st.session_state["outline_edit_mode"] = "manual"
                    st.session_state["manual_outline"] = active_outline
                    st.rerun()
        with col2:
            if edit_mode != "ai":
                if st.button(t("generate.outline_regen_ai"), use_container_width=True):
                    st.session_state["outline_edit_mode"] = "ai"
                    st.rerun()
        with col3:
            if st.button(t("generate.outline_confirm_btn"), type="primary", use_container_width=True):
                if edit_mode == "manual":
                    active_outline = st.session_state.get("manual_outline", active_outline)
                st.session_state["active_outline"] = active_outline
                st.session_state["active_diagram"] = active_diagram
                st.session_state[KEY_OUTLINE] = active_outline
                st.session_state[KEY_ARCHITECTURE_DIAGRAM] = active_diagram
                st.session_state[KEY_OUTLINE_CONFIRMED] = True
                st.session_state[KEY_GENERATED_TEXT] = ""
                st.session_state["outline_edit_mode"] = ""
                st.rerun()

        st.divider()

        # 大纲内容
        with st.expander(t("generate.outline_expander"), expanded=True):
            st.markdown(active_outline)

        # 架构图
        with st.expander(t("generate.diagram_expander"), expanded=True):
            if active_diagram:
                _render_mermaid(active_diagram)
            else:
                st.info(t("generate.diagram_not_found"))

        # ---- 手动修改模式 ----
        if edit_mode == "manual":
            st.divider()
            st.caption(t("generate.outline_edit_hint"))
            edited = st.text_area(
                t("generate.outline_edit_area"),
                key="manual_outline",
                height=400,
                label_visibility="collapsed",
            )
            st.session_state["active_outline"] = edited
            c1, c2 = st.columns(2)
            with c1:
                if st.button(t("generate.save_changes"), use_container_width=True):
                    st.session_state["active_outline"] = edited
                    st.session_state[KEY_OUTLINE] = edited
                    st.session_state["outline_edit_mode"] = ""
                    st.rerun()
            with c2:
                if st.button(t("generate.cancel_edit"), use_container_width=True):
                    st.session_state["outline_edit_mode"] = ""
                    st.rerun()

        # ---- AI 重新生成模式 ----
        if edit_mode == "ai":
            st.divider()
            st.caption(t("generate.ai_regen_hint"))
            mod_req = st.text_area(
                t("generate.ai_regen_placeholder"),
                key="outline_mod_req",
                height=120,
                placeholder=t("generate.ai_regen_placeholder"),
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button(t("generate.ai_regen_btn"), type="primary", use_container_width=True, key="trigger_regen_outline"):
                    if mod_req.strip():
                        _regenerate_outline_with_feedback(
                            papers, config, api_key, provider,
                            active_outline, active_diagram, mod_req,
                        )
                        st.session_state["outline_edit_mode"] = ""
                        st.rerun()
            with c2:
                if st.button(t("generate.cancel_edit"), use_container_width=True):
                    st.session_state["outline_edit_mode"] = ""
                    st.rerun()

        # 重置按钮
        if st.button(t("generate.reset_outline_btn")):
            for k in ["active_outline", "active_diagram", "outline_edit_mode",
                       "manual_outline", "outline_mod_req"]:
                st.session_state.pop(k, None)
            st.session_state[KEY_OUTLINE] = ""
            st.session_state[KEY_ARCHITECTURE_DIAGRAM] = ""
            st.session_state[KEY_OUTLINE_CONFIRMED] = False
            st.rerun()

    # ================================================
    # 阶段 2：生成正文
    # ================================================
    if has_confirmed:
        st.divider()
        st.subheader(t("generate.phase2_title"))

        st.caption(t("generate.phase2_hint"))

        col1, col2 = st.columns([1, 3])
        with col1:
            st.button(
                t("generate.body_btn"),
                type="primary",
                use_container_width=True,
                key="trigger_generate_body",
                disabled=st.session_state.get(KEY_GENERATION_RUNNING, False),
                on_click=_on_body_click,
            )

        if st.session_state.pop("_do_body_gen", False):
            st.session_state[KEY_GENERATION_RUNNING] = True
            try:
                confirmed_outline = st.session_state[KEY_OUTLINE]
                _run_generation_with_outline(selected, config, api_key, provider, confirmed_outline)
            except Exception as e:
                st.session_state["_body_error"] = str(e)[:500]
            finally:
                st.session_state[KEY_GENERATION_RUNNING] = False
            st.rerun()

        # 显示正文生成错误（如有）
        body_error = st.session_state.pop("_body_error", "")
        if body_error:
            st.error(f"正文生成失败: {body_error}")

        # 续写触发（在按钮渲染前检查独立 flag，避免被按钮 widget 覆盖）
        if st.session_state.get("_resume_body_gen", False):
            st.session_state["_resume_body_gen"] = False
            st.session_state[KEY_GENERATION_RUNNING] = True
            try:
                confirmed_outline = st.session_state[KEY_OUTLINE]
                _run_generation_with_outline(selected, config, api_key, provider, confirmed_outline)
            except Exception as e:
                st.session_state["_body_error"] = str(e)[:500]
            finally:
                st.session_state[KEY_GENERATION_RUNNING] = False
            st.rerun()

        # 检测中断后未完成的生成
        partial = st.session_state.get("_gen_partial", "")
        if partial and not st.session_state[KEY_GENERATED_TEXT] and \
           not st.session_state.get("_do_body_gen", False):
            st.warning(t("generate.partial_warning"))
            if st.button(t("generate.continue_btn"), type="primary"):
                st.session_state["_resume_body_gen"] = True
                st.session_state[KEY_GENERATED_TEXT] = partial
                st.rerun()

        # 显示生成结果
        if st.session_state[KEY_GENERATED_TEXT]:
            st.divider()
            st.subheader(t("generate.result_title"))
            with st.expander(t("generate.view_full"), expanded=True):
                st.markdown(st.session_state[KEY_GENERATED_TEXT])

        # 重置
        if st.session_state[KEY_GENERATED_TEXT]:
            if st.button(t("generate.reset_all_btn")):
                for k in ["outline_key_val", "diagram_key_val", "_outline_version"]:
                    st.session_state.pop(k, None)
                st.session_state[KEY_OUTLINE] = ""
                st.session_state[KEY_ARCHITECTURE_DIAGRAM] = ""
                st.session_state[KEY_OUTLINE_CONFIRMED] = False
                st.session_state[KEY_GENERATED_TEXT] = ""
                st.rerun()


def _track_api_call(input_text: str, output_text: str = ""):
    """累加 API 调用的 token 消耗到全局计数器。"""
    import streamlit as st
    in_tokens = estimate_tokens(input_text)
    out_tokens = estimate_tokens(output_text) if output_text else 0
    st.session_state[KEY_TOTAL_INPUT_TOKENS] = st.session_state.get(KEY_TOTAL_INPUT_TOKENS, 0) + in_tokens
    if out_tokens:
        st.session_state[KEY_TOTAL_OUTPUT_TOKENS] = st.session_state.get(KEY_TOTAL_OUTPUT_TOKENS, 0) + out_tokens
    return in_tokens, out_tokens


def _call_llm(provider: str, api_key: str, system: str, messages: list, model: str, max_tokens: int = 16000) -> str:
    """Unified LLM call — create client, stream, join. Used by all generation paths."""
    client = unified_create_client(provider, api_key)
    parts = []
    for chunk in unified_stream_generate(provider, client, system, messages, model, max_tokens):
        parts.append(chunk)
    return "".join(parts)


def _sanitize_mermaid(code: str) -> str:
    """Clean AI-generated Mermaid code to avoid common parse errors."""
    import re
    # <br> 未闭合导致解析器混乱 → 统一为 <br/>
    code = re.sub(r'<br\s*/?>', '<br/>', code)
    # [(...)] 和 ([...]) 节点内的括号会与节点语法冲突 → 转义为 HTML 实体
    code = re.sub(
        r'\[\((.*?)\)\]',
        lambda m: '[(' + m.group(1).replace('(', '&#40;').replace(')', '&#41;') + ')]',
        code,
    )
    code = re.sub(
        r'\(\[(.*?)\]\)',
        lambda m: '([' + m.group(1).replace('(', '&#40;').replace(')', '&#41;') + '])',
        code,
    )
    return code


def _render_mermaid(code: str, height: int = 480):
    """用 Mermaid.js CDN 渲染架构图，替代纯文本代码块显示。"""
    import json
    safe_code = json.dumps(_sanitize_mermaid(code))

    html_str = f"""<!DOCTYPE html>
<html>
<head>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <style>
        body {{
            margin: 0; padding: 12px;
            background: #FAFAFE;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }}
        #diagram {{ text-align: center; }}
        #diagram svg {{ max-width: 100%; height: auto; }}
        #error {{ color: #EF4444; padding: 16px; font-size: 14px; white-space: pre-wrap; display: none; }}
    </style>
</head>
<body>
    <div id="diagram"></div>
    <div id="error"></div>
    <script>
        mermaid.initialize({{ startOnLoad: false, theme: 'default', securityLevel: 'loose' }});
        (async () => {{
            try {{
                const {{ svg }} = await mermaid.render('mermaid-out', {safe_code});
                document.getElementById('diagram').innerHTML = svg;
            }} catch (e) {{
                document.getElementById('error').style.display = 'block';
                document.getElementById('error').textContent = '\\u26a0\\ufe0f Diagram render error: ' + e.message;
            }}
        }})();
    </script>
</html>"""
    st.components.v1.html(html_str, height=height, scrolling=True)


def _regenerate_outline_with_feedback(papers, config, api_key, provider, old_outline, old_diagram, feedback):
    """根据用户反馈重新生成大纲。注意：不要在函数内修改 KEY_GENERATION_RUNNING！"""
    try:
        field_name = FIELD_OPTIONS.get(config.field, "材料科学")
        papers_summary = "（论文列表同上一次生成）"

        prompt = (
            f"你是{field_name}领域的研究员。之前生成了以下论文大纲：\n\n"
            f"## 当前大纲\n{old_outline}\n\n"
            f"## 用户修改需求\n{feedback}\n\n"
            f"请根据用户需求修改大纲。保持原有格式，重新输出完整大纲和 Mermaid 架构图。\n"
            f"先输出大纲，再用 ```mermaid 代码块输出架构图。"
        )
        system = f"你是{field_name}领域的研究员。按需求修改大纲。"

        messages = [{"role": "user", "content": prompt}]
        model = st.session_state[KEY_MODEL]
        full_text = ""

        full_text = _call_llm(provider, api_key, system, messages, model, max_tokens=4096)
        _track_api_call(system + prompt, full_text)

        new_diagram = ""
        mermaid_match = re.search(r'```mermaid\s*\n(.*?)```', full_text, re.DOTALL)
        if mermaid_match:
            new_diagram = mermaid_match.group(1).strip()

        new_outline = full_text
        if mermaid_match:
            new_outline = full_text[:mermaid_match.start()] + full_text[mermaid_match.end():]

        st.session_state[KEY_OUTLINE] = new_outline.strip()
        st.session_state[KEY_ARCHITECTURE_DIAGRAM] = new_diagram
        st.session_state.pop("active_outline", None)
        st.session_state.pop("active_diagram", None)

    except Exception as e:
        st.error(t("generate.ai_regen_failed", error=e))


def _run_outline_generation(papers, config, api_key, provider):
    """生成论文大纲和架构图。不在函数内操作 Streamlit widget。"""
    prompt = build_outline_prompt(papers, config)
    system = f"你是{FIELD_OPTIONS.get(config.field, '材料科学')}领域的研究员。请按要求输出大纲和架构图。"
    messages = [{"role": "user", "content": prompt}]
    model = st.session_state[KEY_MODEL]

    full_text = ""

    full_text = _call_llm(provider, api_key, system, messages, model, max_tokens=4096)
    _track_api_call(system + prompt, full_text)

    st.session_state[KEY_OUTLINE] = full_text


def _run_generation_with_outline(papers, config, api_key, provider, outline):
    """基于确认的大纲生成正文，流式输出到页面。"""
    format_req = st.session_state.get("format_requirements", "")
    system_prompt, user_prompt = build_full_request(
        config.mode, papers, config,
        format_requirements=format_req,
    )
    user_prompt += (
        f"\n\n---\n## 已确认的论文大纲（请严格按照此大纲写作）\n{outline}"
    )

    model = st.session_state[KEY_MODEL]
    max_tokens = min(config.target_length * 3, 32000)
    messages = [{"role": "user", "content": user_prompt}]

    # 续写模式：从已有内容后追加
    existing_text = st.session_state[KEY_GENERATED_TEXT] or ""
    if existing_text:
        user_prompt += f"\n\n---\n## 上文已生成的内容（请从下文继续写，不要重复上文）\n{existing_text[-500:]}"

    # 流式输出 — 动效容器包裹
    st.markdown(f"""
    <div class="litflow-generating-box">
        <div class="gen-status"><span class="litflow-pulse-dot"></span> {t('generate.generating_status')}</div>
        <div style="font-size:0.78rem;color:#94A3B8;margin-top:4px;">
            {t('generate.interruption_tip')}
        </div>
    """, unsafe_allow_html=True)

    placeholder = st.empty()
    full_text = existing_text
    chunk_count = 0

    client = unified_create_client(provider, api_key)
    stream = unified_stream_generate(provider, client, system_prompt, messages, model, max_tokens)

    for chunk in stream:
        full_text += chunk
        chunk_count += 1
        if chunk_count % 3 == 0:
            placeholder.markdown(
                f'<div class="litflow-fade-in">{full_text}<span class="litflow-typing"></span></div>',
                unsafe_allow_html=True,
            )
        # 每 20 个片段保存一次，刷新页面后可恢复
        if chunk_count % 20 == 0:
            st.session_state["_gen_partial"] = full_text

    placeholder.markdown(full_text)
    st.markdown("</div>", unsafe_allow_html=True)
    _track_api_call(system_prompt + user_prompt, full_text)
    st.session_state[KEY_GENERATED_TEXT] = full_text
    st.session_state["_gen_partial"] = ""  # 清除部分保存


# ============================================================
# 标签页 5：导出
# ============================================================
def _parse_format_with_ai(format_text: str) -> dict | None:
    """用 AI 将自然语言格式要求解析为结构化排版参数。"""
    api_key = st.session_state[KEY_API_KEY]
    provider = st.session_state[KEY_PROVIDER]
    model = st.session_state[KEY_MODEL]

    if not api_key or not format_text:
        return None

    prompt = (
        "请从以下学术论文格式要求中提取排版参数，仅返回 JSON，不要任何解释。\n\n"
        "JSON 格式：\n"
        '{\n'
        '  "body_font": "正文英文字体",\n'
        '  "body_font_cn": "正文中文字体",\n'
        '  "body_size": 正文字号数字,\n'
        '  "heading1_font": "一级标题字体",\n'
        '  "heading1_size": 一级标题字号,\n'
        '  "heading2_font": "二级标题字体",\n'
        '  "heading2_size": 二级标题字号,\n'
        '  "heading3_font": "三级标题字体",\n'
        '  "heading3_size": 三级标题字号,\n'
        '  "line_spacing": 行距数字(1.0/1.25/1.5/2.0),\n'
        '  "margin_top": 上边距cm数字,\n'
        '  "margin_bottom": 下边距cm数字,\n'
        '  "margin_left": 左边距cm数字,\n'
        '  "margin_right": 右边距cm数字,\n'
        '  "title_page": true或false,\n'
        '  "first_line_indent": 首行缩进字符数(0/2)\n'
        '}\n\n'
        '如果某项没有明确要求，使用常见学术默认值。\n\n'
        f'格式要求原文：\n{format_text[:8000]}'
    )
    system = "你是学术排版专家。只返回JSON，不要其他内容。"

    messages = [{"role": "user", "content": prompt}]

    try:
        raw = _call_llm(provider, api_key, system, messages, model, max_tokens=1024)
        _track_api_call(system + prompt, raw)

        # Extract JSON from response
        import json, re
        json_match = re.search(r'\{.*\}', raw, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        return None
    except Exception:
        return None


def render_tab_export():
    st.header(t("export.header"))
    st.caption(t("export.caption"))

    text = st.session_state[KEY_GENERATED_TEXT]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    papers = st.session_state[KEY_PAPERS]
    selected_count = sum(1 for p in papers if p.selected)

    if not text:
        st.info(t("export.no_content"))
        return

    with st.expander(t("export.preview"), expanded=False):
        st.markdown(text)

    # ===== 格式要求导入与解析 =====
    st.divider()
    st.subheader(t("export.format_section"))

    if "format_params" not in st.session_state:
        st.session_state["format_params"] = None
    if "format_requirements" not in st.session_state:
        st.session_state["format_requirements"] = ""

    # 格式要求文件上传
    format_file = st.file_uploader(
        t("export.format_uploader"),
        type=["pdf", "docx", "txt"],
        key="export_format_uploader",
        help=t("export.format_uploader_help"),
    )

    if format_file is not None:
        format_text = _extract_format_text(format_file)
        if format_text:
            st.session_state["format_requirements"] = format_text[:200000]
            st.success(t("export.format_loaded", chars=len(st.session_state["format_requirements"])))
            with st.expander(t("export.format_preview")):
                st.text(st.session_state["format_requirements"][:1500])
        else:
            st.warning(t("export.format_unrecognized"))

    # 解析格式按钮
    if st.session_state["format_requirements"] and not st.session_state["format_params"]:
        if st.button(t("export.parse_format_btn"), type="secondary"):
            with st.spinner(t("export.parsing_format")):
                parsed = _parse_format_with_ai(st.session_state["format_requirements"])
                if parsed:
                    st.session_state["format_params"] = parsed
                    st.rerun()

    # 显示已解析的格式参数
    if st.session_state["format_params"]:
        fp = st.session_state["format_params"]
        st.success(t("export.format_ready"))
        with st.expander(t("export.view_format_params")):
            st.json(fp)
        if st.button(t("export.clear_format_btn")):
            st.session_state["format_params"] = None
            st.session_state["format_requirements"] = ""
            st.rerun()
    elif st.session_state["format_requirements"]:
        st.info(t("export.format_click_hint"))

    # ===== 图片生成 =====
    st.divider()
    st.subheader(t("export.figure_section"))

    figures = extract_figure_descriptions(text)
    img_key = st.session_state[KEY_IMG_API_KEY]
    img_provider_id = st.session_state[KEY_IMG_PROVIDER]
    img_providers = get_providers()
    img_provider = img_providers.get(img_provider_id)

    if not figures:
        st.info(t("export.figure_no_markers"))
    else:
        st.success(t("export.figure_count", count=len(figures)))

        for i, fig in enumerate(figures):
            with st.expander(f"Fig {i+1}: {fig['title']}" if get_lang() == "en" else f"图 {i+1}: {fig['title']}", expanded=(i == 0)):
                st.caption(f"**{t('export.figure_description')}**{t('export.figure_send_hint')}")
                st.text(fig["description"])

                # Show already generated images for this figure
                existing = [
                    img for img in st.session_state[KEY_IMG_GENERATED]
                    if img.get("fig_index") == i
                ]
                if existing:
                    for j, img_data in enumerate(existing):
                        st.image(img_data["bytes"], caption=t("export.figure_generated", title=fig["title"]), width=600)
                        st.download_button(
                            label=t("export.download_image", i=i+1, j=j+1),
                            data=img_data["bytes"],
                            file_name=f"figure_{i+1}_{j+1}.png",
                            mime="image/png",
                            key=f"dl_{i}_{j}",
                        )

                if not img_key:
                    st.warning(t("export.figure_no_api_key"))
                elif st.button(
                    t("export.gen_fig_btn", i=i+1),
                    key=f"gen_img_{i}",
                    disabled=st.session_state[KEY_IMG_RUNNING],
                ):
                    st.session_state[KEY_IMG_RUNNING] = True
                    with st.spinner(t("export.gen_fig_running", provider=img_provider.name if img_provider else "AI", i=i+1)):
                        try:
                            field_en = FIELD_ENGLISH.get(config.field, "materials science")
                            prompt = build_figure_prompt(fig, field_en)
                            st.caption(f"_Prompt:_ {prompt[:200]}...")
                            image_bytes_list = generate_image(
                                img_provider_id,
                                img_key,
                                prompt,
                                size="1024x1024",
                                style="scientific",
                                n=1,
                            )
                            for img_bytes in image_bytes_list:
                                st.session_state[KEY_IMG_GENERATED].append({
                                    "fig_index": i,
                                    "title": fig["title"],
                                    "bytes": img_bytes,
                                })
                            st.rerun()
                        except Exception as e:
                            st.error(t("export.gen_fig_failed", error=e))
                        finally:
                            st.session_state[KEY_IMG_RUNNING] = False

        # Clear all images button
        if st.session_state[KEY_IMG_GENERATED]:
            st.divider()
            if st.button(t("export.clear_images_btn")):
                st.session_state[KEY_IMG_GENERATED] = []
                st.rerun()

    # ===== 文本优化 =====
    st.divider()
    st.subheader(t("optimize.section"))
    st.caption(t("optimize.caption"))

    api_key = st.session_state[KEY_API_KEY]
    provider = st.session_state[KEY_PROVIDER]
    model = st.session_state[KEY_MODEL]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    field_name = FIELD_OPTIONS.get(config.field, "材料科学与工程")

    opt_col1, opt_col2, opt_col3, opt_col4 = st.columns(4)
    with opt_col1:
        if st.button(t("optimize.polish_btn"), use_container_width=True, help=t("optimize.polish_desc"),
                     disabled=not api_key, key="opt_polish"):
            with st.spinner(t("optimize.running", operation="表达润色" if get_lang() == "zh" else "Polish")):
                try:
                    prompt = build_polish_prompt(text, field_name, config.language)
                    system = f"你是{field_name}领域的资深学术编辑。请按要求润色文本。"
                    new_text = _call_llm(provider, api_key, system, [{"role":"user","content":prompt}], model, max_tokens=16000)
                    if new_text.strip():
                        st.session_state[KEY_GENERATED_TEXT] = new_text
                        st.success(t("optimize.done", operation="润色完成" if get_lang()=="zh" else "Polish", chars=len(new_text)))
                        st.rerun()
                except Exception as e:
                    st.error(t("optimize.failed", operation="润色" if get_lang()=="zh" else "Polish", error=str(e)[:200]))
    with opt_col2:
        if st.button(t("optimize.shrink_btn"), use_container_width=True, help=t("optimize.shrink_desc"),
                     disabled=not api_key, key="opt_shrink"):
            with st.spinner(t("optimize.running", operation="缩写" if get_lang() == "zh" else "Shrink")):
                try:
                    target = f"目标：将文本字数缩减约 {max(15, int(len(text) * 0.15))}-{max(30, int(len(text) * 0.25))} 字，删除冗余表达，保留核心内容。"
                    strategy = ("- 句法压缩：将从句转化为短语，被动语态改为主动语态（如更简练）\n"
                               "- 剔除冗余：删除无意义的填充词和重复表述\n"
                               "- 合并同类：将表达相近的句子合并，避免重复论证")
                    prompt = build_expand_shrink_prompt(text, field_name, config.language, "缩写精简", target, strategy)
                    system = f"你是{field_name}领域的资深编辑。"
                    new_text = _call_llm(provider, api_key, system, [{"role":"user","content":prompt}], model, max_tokens=16000)
                    if new_text.strip():
                        st.session_state[KEY_GENERATED_TEXT] = new_text
                        st.success(t("optimize.done", operation="缩写完成" if get_lang()=="zh" else "Shrink", chars=len(new_text)))
                        st.rerun()
                except Exception as e:
                    st.error(t("optimize.failed", operation="缩写" if get_lang()=="zh" else "Shrink", error=str(e)[:200]))
    with opt_col3:
        if st.button(t("optimize.expand_btn"), use_container_width=True, help=t("optimize.expand_desc"),
                     disabled=not api_key, key="opt_expand"):
            with st.spinner(t("optimize.running", operation="扩写" if get_lang() == "zh" else "Expand")):
                try:
                    target = f"目标：将文本字数扩充约 {max(15, int(len(text) * 0.15))}-{max(30, int(len(text) * 0.25))} 字，增加细节论述和文献支撑。"
                    strategy = ("- 深度论证：对关键论点增加解释和文献支撑\n"
                               "- 细化描述：对方法、结果增加更多细节说明\n"
                               "- 适度重复核心观点：在不同章节用不同角度重申创新点")
                    prompt = build_expand_shrink_prompt(text, field_name, config.language, "扩写丰富", target, strategy)
                    system = f"你是{field_name}领域的资深学者。"
                    new_text = _call_llm(provider, api_key, system, [{"role":"user","content":prompt}], model, max_tokens=16000)
                    if new_text.strip():
                        st.session_state[KEY_GENERATED_TEXT] = new_text
                        st.success(t("optimize.done", operation="扩写完成" if get_lang()=="zh" else "Expand", chars=len(new_text)))
                        st.rerun()
                except Exception as e:
                    st.error(t("optimize.failed", operation="扩写" if get_lang()=="zh" else "Expand", error=str(e)[:200]))
    with opt_col4:
        if st.button(t("optimize.deai_btn"), use_container_width=True, help=t("optimize.deai_desc"),
                     disabled=not api_key, key="opt_deai"):
            with st.spinner(t("optimize.running", operation="去AI味" if get_lang() == "zh" else "De-AI")):
                try:
                    prompt = build_deai_prompt(text, field_name, config.language)
                    system = f"你是严格的学术论文质检员。请检测并消除文本中的AI写作痕迹。"
                    new_text = _call_llm(provider, api_key, system, [{"role":"user","content":prompt}], model, max_tokens=16000)
                    if new_text.strip():
                        st.session_state[KEY_GENERATED_TEXT] = new_text
                        st.success(t("optimize.done", operation="去AI完成" if get_lang()=="zh" else "De-AI", chars=len(new_text)))
                        st.rerun()
                except Exception as e:
                    st.error(t("optimize.failed", operation="去AI" if get_lang()=="zh" else "De-AI", error=str(e)[:200]))

    # ===== 下载选项 =====
    st.divider()
    st.subheader(t("export.download_section"))

    metadata = {
        "title": config.topic or t("export.filename_literature_review"),
        "date": datetime.now().strftime("%Y-%m-%d"),
        "model": st.session_state[KEY_MODEL],
        "paper_count": str(selected_count),
        "mode": config.mode,
    }

    col1, col2, col3, col4, col5 = st.columns(5)

    date_str = datetime.now().strftime('%Y%m%d')
    fp = st.session_state.get("format_params")  # 格式参数
    base_filename = t("export.filename_literature_review")

    with col1:
        md_bytes = export_markdown(text, metadata)
        st.download_button(
            label=t("export.download_md"),
            data=md_bytes,
            file_name=f"{base_filename}_{date_str}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with col2:
        try:
            docx_bytes = export_docx(text, metadata, fp)
            label = t("export.download_docx_formatted") if fp else t("export.download_docx")
            help_text = t("export.download_docx_help") if fp else None
            st.download_button(
                label=label,
                data=docx_bytes,
                file_name=f"{base_filename}_{date_str}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                help=help_text,
            )
        except Exception as e:
            st.error(t("export.docx_failed", error=e))

    with col3:
        try:
            pdf_bytes = export_pdf(text, metadata, fp)
            label = t("export.download_pdf_formatted") if fp else t("export.download_pdf")
            st.download_button(
                label=label,
                data=pdf_bytes,
                file_name=f"{base_filename}_{date_str}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except Exception as e:
            st.error(t("export.pdf_failed", error=e))

    with col4:
        try:
            latex_bytes = export_latex(text, metadata)
            st.download_button(
                label=t("export.download_latex"),
                data=latex_bytes,
                file_name=f"{base_filename}_{date_str}.tex",
                mime="application/x-tex",
                use_container_width=True,
            )
        except Exception as e:
            st.error(t("export.latex_failed", error=e))

    with col5:
        txt_bytes = export_text(text)
        st.download_button(
            label=t("export.download_txt"),
            data=txt_bytes,
            file_name=f"{base_filename}_{date_str}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.divider()
    st.caption(t("common.or_copy"))
    st.code(text, language="markdown", line_numbers=False)


# ============================================================
# Tab 6: 文献翻译
# ============================================================
def _split_text(text: str, max_chars: int = 7000) -> list[tuple[str, str]]:
    """按章节边界 + 段落边界智能分块，返回 [(chunk_text, section_label), ...]

    1. 优先在全文扫描章节标题，精确切分
    2. 无章节标记时，退到按换行分段
    3. 最后兜底按字符数强制切分
    """
    # === 章节标题匹配（行级，支持中英文常见格式）===
    section_line = re.compile(
        r'^\s*'
        r'(?:#{1,3}\s+)?'                                          # 可选 Markdown 标题
        r'(?:(?:\d+\.?\d*|[IVX]+|[A-Z])[.\)\s]\s*)?'               # 可选编号 (1.  I)  1  一、)
        r'(?:Abstract|Introduction|Background|Methods?|Materials?\s*(?:and|&)\s*Methods?|'
        r'Experiments?(?:al)?|Results?(?:\s*(?:and|&)\s*Discussion)?|Discussion|Conclusions?|'
        r'References?|Acknowledgments?|Appendices?|Supplementary|'
        r'摘要|引言|前言|绪论|背景|方法|实验(?:方法|部分)?|材料与方法|结果(?:与讨论|和分析)?|'
        r'讨论|结论(?:与展望)?|参考文献|致谢|附录|补充材料'
        r')\s*$',
        re.IGNORECASE
    )

    # === Step 1: 扫描全文章节边界 ===
    lines = text.split('\n')
    section_positions: list[int] = []  # 字符偏移
    char_pos = 0
    for line in lines:
        if section_line.match(line):
            section_positions.append(char_pos)
        char_pos += len(line) + 1  # +1 for the \n we removed

    # === Step 2: 在章节边界切分原始文本 ===
    if len(section_positions) >= 2:
        raw_sections: list[tuple[str, str]] = []
        for i, start in enumerate(section_positions):
            end = section_positions[i + 1] if i + 1 < len(section_positions) else len(text)
            sec_text = text[start:end].strip()
            label = lines[text[:start].count('\n')].strip()[:60] if start > 0 else ""
            if sec_text:
                raw_sections.append((sec_text, label))
    else:
        # 无章节标记 → 整篇当作一段原始文本
        raw_sections = [(text.strip(), "")]

    # === Step 3: 每段如超长则进一步按段落/字符拆分 ===
    chunks: list[tuple[str, str]] = []
    for sec_text, sec_label in raw_sections:
        if len(sec_text) <= max_chars:
            chunks.append((sec_text, sec_label))
            continue

        # 按双换行分段落
        paras = re.split(r'\n\n+', sec_text)
        if len(paras) == 1:
            paras = re.split(r'\n+', sec_text)
        # 仍然过长 → 强制字符切分
        if len(paras) == 1 and len(paras[0]) > max_chars:
            raw = paras[0]
            paras = [raw[i:i + max_chars] for i in range(0, len(raw), max_chars)]

        current: list[str] = []
        current_len = 0
        sub_label = sec_label
        for para in paras:
            para = para.strip()
            if not para:
                continue
            plen = len(para)
            if current_len + plen > max_chars and current:
                chunks.append(("\n\n".join(current), sub_label))
                current = [para]
                current_len = plen
                sub_label = para[:60]
            else:
                current.append(para)
                current_len += plen
        if current:
            chunks.append(("\n\n".join(current), sub_label))

    # === Step 4: 合并相邻小块，避免碎片化 ===
    if len(chunks) > 1:
        merged = []
        buf_text = chunks[0][0]
        buf_label = chunks[0][1]
        for ctext, clabel in chunks[1:]:
            if len(buf_text) + len(ctext) + 2 <= max_chars:
                buf_text += "\n\n" + ctext
                # 保留第一个有效 label
                if not buf_label and clabel:
                    buf_label = clabel
            else:
                merged.append((buf_text, buf_label))
                buf_text = ctext
                buf_label = clabel
        merged.append((buf_text, buf_label))
        return merged

    return chunks if chunks else [(text, "")]


def _extract_terms(text: str, target_lang: str, provider: str, api_key: str, model: str, field_name: str) -> str:
    """提取关键学术术语的翻译对照表。返回格式化的术语文本。"""
    sample = text[:5000]
    tgt_label = "中文" if target_lang == "zh" else "English"
    term_prompt = (
        "你是" + field_name + "领域的学术翻译专家。请从以下论文摘要中提取 5-15 个核心学术术语，"
        "并给出它们在" + tgt_label + "中的标准译法。" + chr(10) + chr(10) +
        "术语类别包括但不限于：材料名称、化合物、测试方法、性能指标、工艺过程。" + chr(10) + chr(10) +
        "输出格式（每行一个，不要编号）：" + chr(10) +
        "source_term → target_term" + chr(10) + chr(10) +
        "原文：" + chr(10) + sample
    )
    system = "你是一个专业的双语术语提取工具。只输出术语对照表，不要额外说明。"
    messages = [{"role": "user", "content": term_prompt}]
    try:
        raw = _call_llm(provider, api_key, system, messages, model, max_tokens=2048)
        _track_api_call(system + term_prompt, raw)
        if not raw or not raw.strip():
            return "（AI 未返回术语，请手动输入。格式：原文术语 → 译文术语）"
        separators = ("→", "->", "：", ":", "=", chr(9))
        lines = [ln.strip() for ln in raw.split(chr(10))
                 if any(sep in ln for sep in separators) and len(ln) > 3 and not ln.startswith("#")]
        if lines:
            return chr(10).join(lines[:15])
        cleaned = raw.strip()
        return cleaned[:800] if cleaned else "（AI 返回格式无法解析，请手动输入。格式：原文术语 → 译文术语）"
    except Exception as e:
        return "（术语提取失败: " + str(e)[:100] + "。请手动输入术语。格式：原文术语 → 译文术语）"
def _protect_tables(text: str) -> tuple[str, dict[str, str]]:
    """检测文本中的表格区域，替换为占位符。返回 (处理后的文本, {占位符: 原始表格})"""
    table_map: dict[str, str] = {}
    lines = text.split('\n')
    result_lines: list[str] = []
    table_rows: list[str] = []
    in_table = False
    counter = 0

    for line in lines:
        stripped = line.strip()
        # 检测表格行：以 | 开头/结尾，或含多个 | 分隔符，或含制表符 \t 分隔多列
        is_table_row = bool(
            (stripped.startswith('|') and stripped.endswith('|')) or
            stripped.count('|') >= 2 or
            (stripped.count('\t') >= 2)
        )

        if is_table_row:
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(line)
        else:
            if in_table and table_rows:
                # 表格结束，替换为占位符
                counter += 1
                placeholder = f'\n\n[TABLE_{counter}]\n\n'
                table_map[placeholder] = '\n'.join(table_rows)
                result_lines.append(placeholder)
                table_rows = []
                in_table = False
            result_lines.append(line)

    # 处理文末的表格
    if in_table and table_rows:
        counter += 1
        placeholder = f'\n\n[TABLE_{counter}]\n\n'
        table_map[placeholder] = '\n'.join(table_rows)
        result_lines.append(placeholder)

    return '\n'.join(result_lines), table_map


def _restore_tables(text: str, table_map: dict[str, str]) -> str:
    """将翻译后的占位符替换回原始表格。"""
    result = text
    for placeholder, original_table in table_map.items():
        result = result.replace(placeholder, '\n\n' + original_table + '\n\n')
        # 也尝试替换可能被 AI 略微改动的占位符
        # AI 有时会在占位符前后加空格或翻译占位符文字
        alt = placeholder.strip()
        if alt in result:
            result = result.replace(alt, '\n\n' + original_table + '\n\n')
    return result


def render_tab_translate():
    st.header(t("translate.header"))
    st.caption(t("translate.caption"))

    papers = st.session_state[KEY_PAPERS]
    if not papers:
        st.info(t("translate.no_papers"))
        return

    api_key = st.session_state[KEY_API_KEY]
    if not api_key:
        st.warning(t("translate.no_api_key"))
        return

    provider = st.session_state[KEY_PROVIDER]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    field_name = FIELD_OPTIONS.get(config.field, "材料科学与工程")

    # ---- 论文选择 ----
    paper_options = [f"[{i+1}] {p.title[:60]} ({p.language}, ~{format_tokens(p.token_count)})" for i, p in enumerate(papers)]
    paper_idx = st.selectbox(
        t("translate.select_paper"),
        options=range(len(papers)),
        format_func=lambda i: paper_options[i],
        key="translate_paper_selector",
    )
    paper = papers[paper_idx]

    # ---- 语言和范围 ----
    c1, c2, c3 = st.columns(3)
    with c1:
        src_lang = st.selectbox(
            t("translate.source_lang"),
            options=["auto", "zh", "en"],
            format_func=lambda x: { "auto": t("translate.auto_detect"), "zh": t("translate.chinese"), "en": t("translate.english") }[x],
            key="translate_src_lang",
        )
    with c2:
        tgt_lang = st.selectbox(
            t("translate.target_lang"),
            options=["zh", "en"],
            format_func=lambda x: t("translate.chinese") if x == "zh" else t("translate.english"),
            index=1 if paper.language == "zh" else 0,
            key="translate_tgt_lang",
        )
    with c3:
        scope = st.radio(
            t("translate.scope"),
            options=["full", "abstract"],
            format_func=lambda x: t("translate.scope_full") if x == "full" else t("translate.scope_abstract"),
            key="translate_scope",
            horizontal=True,
        )

    # ---- 翻译按钮 ----
    model = st.session_state[KEY_MODEL]
    translating = st.session_state[KEY_TRANSLATING]

    col_btn, col_clear = st.columns([2, 1])
    with col_btn:
        trigger = st.button(
            t("translate.start_btn"),
            type="primary",
            use_container_width=True,
            disabled=translating,
            key="trigger_translate",
        )
    with col_clear:
        if st.button(t("translate.clear_btn"), use_container_width=True, key="clear_translate"):
            st.session_state[KEY_TRANSLATED_TEXT] = ""
            st.rerun()

    # ---- 备注 ----
    st.info(t("translate.note_image"))

    # ---- 显示错误（如有）----
    translate_error = st.session_state.get("_translate_error", "")
    if translate_error:
        st.error(translate_error)
        st.session_state["_translate_error"] = ""

    # ---- 翻译阶段管理 ----
    stage = st.session_state.get("_translate_stage", "ready")

    # ---- 阶段 1：术语提取 ----
    if trigger:
        # 验证：源语言和目标语言不能相同
        effective_src = paper.language if src_lang == "auto" else src_lang
        if effective_src == tgt_lang:
            st.warning("源语言和目标语言相同，无需翻译。" if get_lang() == "zh" else "Source and target languages are the same; no translation needed.")
            st.stop()

        # 验证：源文本不能为空
        if scope == "abstract":
            check_text = paper.abstract if paper.abstract else paper.full_text[:2000]
        else:
            check_text = paper.full_text
        if not check_text or not check_text.strip():
            st.warning("论文文本为空，无法翻译。请检查 PDF 是否提取成功。" if get_lang() == "zh" else "Paper text is empty. Please check if PDF extraction was successful.")
            st.stop()

        st.session_state[KEY_TRANSLATING] = True
        try:
            # 准备源文本和参数
            if scope == "abstract":
                source_text = paper.abstract if paper.abstract else paper.full_text[:2000]
            else:
                source_text = paper.full_text

            src_label_map = {"auto": "the original language", "zh": "中文", "en": "English"}
            src_label = src_label_map.get(src_lang, "the original language")
            scope_label = t("translate.scope_full") if scope == "full" else t("translate.scope_abstract")

            # 缓存参数供后续阶段使用
            st.session_state["_translate_params"] = {
                "source_text": source_text,
                "src_label": src_label,
                "scope_label": scope_label,
                "tgt_lang": tgt_lang,
                "paper_title": paper.title,
                "field_name": field_name,
            }

            # 分块
            chunks = _split_text(source_text)
            total_chunks = len(chunks)
            st.session_state["_translate_chunks"] = chunks

            if total_chunks == 1:
                st.info(t("translate.single_chunk"))
            else:
                st.info(t("translate.split_into", total_chars=len(source_text), n=total_chunks))

            # 提取术语（仅多块翻译时）
            if total_chunks > 1:
                with st.spinner(t("translate.extracting_terms")):
                    raw_glossary = _extract_terms(source_text, tgt_lang, provider, api_key, model, field_name)
                if raw_glossary:
                    st.session_state["_translate_glossary"] = raw_glossary
                    st.success(t("translate.terms_extracted", n=len(raw_glossary.split("\n"))))
                else:
                    st.session_state["_translate_glossary"] = ""
            else:
                st.session_state["_translate_glossary"] = ""

            # 进入术语审核阶段
            st.session_state["_translate_stage"] = "review"

        except Exception as e:
            st.session_state["_translate_error"] = f"术语提取失败: {str(e)[:300]}"
            st.session_state["_translate_stage"] = "ready"

        st.session_state[KEY_TRANSLATING] = False
        st.rerun()

    # ---- 阶段 2：术语审核 ----
    if stage == "review":
        glossary_raw = st.session_state.get("_translate_glossary", "")
        params = st.session_state.get("_translate_params", {})
        chunks = st.session_state.get("_translate_chunks", [])
        total_chunks = len(chunks)

        if total_chunks > 1:
            st.markdown(t("translate.review_glossary"))

            edited_glossary = st.text_area(
                t("translate.glossary_hint"),
                value=glossary_raw if glossary_raw else "",
                height=200,
                key="translate_glossary_editor",
                label_visibility="collapsed",
            )

            col_confirm, col_skip = st.columns([2, 1])
            with col_confirm:
                if st.button(t("translate.confirm_glossary"), type="primary", use_container_width=True, key="confirm_glossary"):
                    st.session_state["_translate_glossary_final"] = edited_glossary
                    st.session_state["_translate_stage"] = "translating"
                    st.rerun()
            with col_skip:
                if st.button(t("translate.skip_glossary"), use_container_width=True, key="skip_glossary"):
                    st.session_state["_translate_glossary_final"] = ""
                    st.session_state["_translate_stage"] = "translating"
                    st.rerun()
        else:
            # 单段翻译或术语提取失败，直接进入翻译阶段
            st.session_state["_translate_glossary_final"] = glossary_raw
            st.session_state["_translate_stage"] = "translating"
            st.rerun()

    # ---- 阶段 3：分块翻译 ----
    if stage == "translating":
        st.session_state[KEY_TRANSLATING] = True
        try:
            params = st.session_state["_translate_params"]
            chunks = st.session_state["_translate_chunks"]
            total_chunks = len(chunks)
            glossary = st.session_state.get("_translate_glossary_final", "")
            source_text = params["source_text"]
            src_label = params["src_label"]
            scope_label = params["scope_label"]
            field_name = params["field_name"]
            tgt_lang = params["tgt_lang"]
            system = f"你是{field_name}领域的资深学术翻译专家。请严格按照要求翻译。"

            progress_bar = st.progress(0)
            status_placeholder = st.empty()
            token_placeholder = st.empty()
            translated_chunks: list[str] = []
            previous_context = ""
            cumulative_input_tokens = 0
            cumulative_output_tokens = 0

            for i, (chunk_text, section_label) in enumerate(chunks):
                loc = f" ({section_label})" if section_label else ""
                status_placeholder.text(
                    t("translate.translating_chunk", i=i+1, n=total_chunks, location=loc)
                )

                chunk_info = f"第 {i+1}/{total_chunks} 段"
                ctx = previous_context[-300:] if previous_context else ""

                # 翻译前：用占位符替换表格，保护数据不被"翻译"
                protected_text, table_map = _protect_tables(chunk_text)

                prompt = build_translate_prompt(
                    paper_title=params["paper_title"],
                    source_text=protected_text,
                    source_lang=src_label,
                    target_lang=tgt_lang,
                    field_name=field_name,
                    scope=scope_label,
                    glossary=glossary,
                    previous_context=ctx,
                    chunk_info=chunk_info if total_chunks > 1 else "",
                )

                messages = [{"role": "user", "content": prompt}]

                try:
                    chunk_result = _call_llm(provider, api_key, system, messages, model, max_tokens=12000)

                    if not chunk_result.strip():
                        raise RuntimeError(f"第 {i+1} 段返回空内容。")

                    # 翻译后：还原原始表格
                    if table_map:
                        chunk_result = _restore_tables(chunk_result, table_map)

                    translated_chunks.append(chunk_result)
                    _track_api_call(system + prompt, chunk_result)
                    previous_context = chunk_result

                except Exception as chunk_err:
                    raise RuntimeError(
                        f"第 {i+1}/{total_chunks} 段翻译失败: {str(chunk_err)[:200]}"
                    ) from chunk_err

                # Token 估算
                chunk_input_tokens = estimate_tokens(system + prompt)
                chunk_output_tokens = estimate_tokens(chunk_result)
                cumulative_input_tokens += chunk_input_tokens
                cumulative_output_tokens += chunk_output_tokens

                progress_bar.progress((i + 1) / total_chunks)
                status_placeholder.text(
                    t("translate.chunk_done", i=i+1, n=total_chunks, chars=len(chunk_result))
                )
                token_placeholder.caption(
                    f"📊 Tokens: +{format_tokens(chunk_input_tokens)} in / "
                    f"+{format_tokens(chunk_output_tokens)} out · "
                    f"累计 {format_tokens(cumulative_input_tokens)} in / "
                    f"{format_tokens(cumulative_output_tokens)} out"
                )

            status_placeholder.text(t("translate.stitching"))
            translated_text = "\n\n".join(translated_chunks)

            if not translated_text.strip():
                raise RuntimeError("翻译结果为空。")

            st.session_state[KEY_TRANSLATED_TEXT] = translated_text
            progress_bar.progress(1.0)
            status_placeholder.success(
                t("translate.all_done", chunks=total_chunks, total_chars=len(translated_text))
            )
            token_placeholder.caption(
                f"📊 总消耗: {format_tokens(cumulative_input_tokens)} input · "
                f"{format_tokens(cumulative_output_tokens)} output · "
                f"{format_tokens(cumulative_input_tokens + cumulative_output_tokens)} total"
            )

        except Exception as e:
            st.session_state[KEY_TRANSLATED_TEXT] = ""
            st.session_state["_translate_error"] = f"翻译失败: {str(e)[:300]}"
        finally:
            # 清理阶段状态
            st.session_state["_translate_stage"] = "ready"
            st.session_state["_translate_glossary"] = ""
            st.session_state["_translate_glossary_final"] = ""
            st.session_state["_translate_chunks"] = []
            st.session_state["_translate_params"] = {}
            st.session_state[KEY_TRANSLATING] = False

        st.rerun()

    # ---- 显示翻译结果 ----
    translated = st.session_state[KEY_TRANSLATED_TEXT]
    if translated:
        st.divider()
        st.success(t("translate.done", chars=len(translated)))

        src_col, tgt_col = st.columns(2)
        with src_col:
            st.subheader(f"📄 {t('translate.original')}")
            src_display = paper.abstract if scope == "abstract" and paper.abstract else paper.full_text[:8000]
            st.text_area(
                "original_text",
                value=src_display,
                height=500,
                key="translate_original_display",
                label_visibility="collapsed",
                disabled=True,
            )

        with tgt_col:
            st.subheader(f"🌐 {t('translate.translated')}")
            st.text_area(
                "translated_text",
                value=translated,
                height=500,
                key="translate_translated_display",
                label_visibility="collapsed",
                disabled=True,
            )

        st.divider()
        dl1, dl2, dl3 = st.columns(3)
        date_str = datetime.now().strftime("%Y%m%d")
        base_name = t("translate.export_filename", title=paper.title[:30], lang=tgt_lang)
        safe_name = re.sub(r'[^\w\-]', '_', base_name)

        with dl1:
            md_bytes = export_markdown(translated, metadata={"title": paper.title, "translated_to": tgt_lang})
            st.download_button(
                t("translate.download_md"), md_bytes, f"{safe_name}_{date_str}.md",
                "text/markdown", use_container_width=True,
            )
        with dl2:
            docx_bytes = export_docx(translated)
            st.download_button(
                t("translate.download_docx"), docx_bytes, f"{safe_name}_{date_str}.docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        with dl3:
            txt_bytes = export_text(translated)
            st.download_button(
                t("translate.download_txt"), txt_bytes, f"{safe_name}_{date_str}.txt",
                "text/plain", use_container_width=True,
            )


# ============================================================
# 主应用
# ============================================================
def _render_brand_bar():
    """渲染品牌顶部栏 + 步骤进度条。"""
    papers = st.session_state[KEY_PAPERS]
    has_papers = len(papers) > 0
    has_selected = any(p.selected for p in papers)
    has_outline = bool(st.session_state[KEY_OUTLINE])
    has_text = bool(st.session_state[KEY_GENERATED_TEXT])
    has_confirmed = st.session_state[KEY_OUTLINE_CONFIRMED]

    steps = [
        ("1", t("brand.step_upload"), has_papers),
        ("2", t("brand.step_review"), has_selected),
        ("3", t("brand.step_configure"), has_selected),
        ("4", t("brand.step_generate"), has_confirmed or has_text),
        ("5", t("brand.step_export"), has_text),
    ]

    st.markdown(f"""
    <div class="litflow-brand-bar">
        <div>
            <div class="logo"><span class="icon">⚡</span>LitFlow</div>
            <div class="tagline">{t('brand.tagline')}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    step_html = '<div class="litflow-steps">'
    for i, (num, label, done) in enumerate(steps):
        is_active = (i == 0 and not has_papers) or \
                    (i == 1 and has_papers and not has_selected) or \
                    (i == 2 and has_selected and not has_confirmed and not has_text) or \
                    (i == 3 and has_confirmed and not has_text) or \
                    (i == 4 and has_text)
        cls = "done" if done else ("active" if is_active else "")
        step_html += f'<div class="litflow-step {cls}"><span class="step-num">{num}</span>{label}</div>'
        if i < len(steps) - 1:
            step_html += '<span class="litflow-step-arrow">→</span>'
    step_html += '</div>'
    st.markdown(step_html, unsafe_allow_html=True)


def _render_disclaimer():
    """首次启动显示免责弹窗，用户同意后才进入主界面。"""
    if st.session_state.get("_disclaimer_accepted", False):
        return

    inject_styles()

    st.markdown("""
    <div style="text-align:center; padding:40px 0 20px 0;">
        <h1 style="font-size:2.5rem;">⚡ LitFlow</h1>
        <p style="font-size:1.1rem; color:#64748B;">AI 驱动的学术写作助手 v1.4</p>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown("""
    ### 📋 使用协议与免责声明

    **1. AI 辅助工具声明**
    LitFlow 是一款 AI 辅助学术写作工具，所有生成内容（包括但不限于文献综述、论文正文、翻译结果）
    均由 AI 模型自动生成，仅供学术参考。

    **2. 用户责任**
    - 您对使用本软件生成的所有内容负完全责任
    - 生成的内容**必须**经过您的人工审核、修改和验证后方可用于学术用途
    - **严禁**将 AI 生成内容直接用于学位论文、期刊投稿或任何需要原创性的学术场景
    - 使用 AI 辅助写作时，请遵守您所在机构的学术诚信政策

    **3. 内容准确性**
    - AI 可能产生不准确、不完整或虚构的信息（包括伪造的引用和数据）
    - 所有数据、引用、事实性陈述必须由您逐一核实
    - 本软件不为因使用 AI 生成内容而导致的学术不端行为承担责任

    **4. API 使用**
    - 本软件需要您自行申请第三方 AI 服务商的 API Key
    - API 调用的费用由您自行承担
    - 请妥善保管您的 API Key，避免泄露

    **5. 软件许可**
    - 本软件仅供授权用户个人使用
    - 禁止逆向工程、破解、转售或未经授权的分发
    """)

    st.divider()

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        agree = st.button(
            "✅ 我已阅读并同意以上条款，进入 LitFlow",
            type="primary",
            use_container_width=True,
            key="disclaimer_agree",
        )
        if agree:
            st.session_state["_disclaimer_accepted"] = True
            st.rerun()

    st.caption("如有疑问，请联系：shangdi6215@163.com")
    st.stop()


def main():
    inject_styles()
    _render_disclaimer()
    render_sidebar()
    _render_brand_bar()

    tabs = st.tabs([
        f"① {t('brand.step_upload')} PDF",
        f"② {t('brand.step_review')}",
        f"③ {t('brand.step_configure')}",
        f"④ {t('brand.step_generate')}",
        f"⑤ {t('brand.step_export')}",
        f"🌐 {t('translate.tab')}",
    ])

    with tabs[0]:
        render_tab_upload()
    with tabs[1]:
        render_tab_review()
    with tabs[2]:
        render_tab_configure()
    with tabs[3]:
        render_tab_generate()
    with tabs[4]:
        render_tab_export()
    with tabs[5]:
        render_tab_translate()


    st.divider()
    st.markdown(f"""
    <div class="litflow-footer">
        {t('footer.text')}
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
