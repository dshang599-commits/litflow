"""Sidebar — API key input, provider selection, token gauge, image settings."""
import os
import streamlit as st
from src.i18n import t, get_lang
from src.session_manager import (
    KEY_PAPERS, KEY_API_KEY, KEY_PROVIDER, KEY_MODEL,
    KEY_TOKEN_BUDGET, KEY_IMG_PROVIDER, KEY_IMG_API_KEY,
    KEY_TOTAL_INPUT_TOKENS, KEY_TOTAL_OUTPUT_TOKENS, KEY_REMEMBER, KEY_LANGUAGE,
)
from src.token_counter import (
    estimate_tokens, calculate_budget, get_budget_color,
    format_tokens, MODEL_CONTEXT_LIMITS, FALLBACK_CONTEXT_LIMIT,
)
from src.text_provider import (
    get_text_providers, get_all_models, get_env_var_name,
    get_provider_display_name,
)
from src.image_generator import get_providers as get_img_providers
from src.config_manager import load_config, save_config, mask_key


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

    remember_on = st.session_state.get(KEY_REMEMBER, False)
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
        "remember": st.session_state.get(KEY_REMEMBER, False),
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
        value=st.session_state.get(KEY_REMEMBER, False),
        help=t("sidebar.remember_help"),
    )
    st.session_state[KEY_REMEMBER] = remember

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
# 标签页 2：审阅论文
# ============================================================
