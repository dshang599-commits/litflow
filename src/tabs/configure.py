"""Tab 3: Configure output — mode, language, field, content design, token budget."""

import streamlit as st

from src.i18n import t
from src.session_manager import (
    KEY_PAPERS, KEY_OUTPUT_CONFIG, KEY_TOKEN_BUDGET, KEY_MODEL, KEY_FIELD_CATEGORY, KEY_FIELD_SUB,
)
from src.token_counter import format_tokens, calculate_budget, MODEL_CONTEXT_LIMITS, FALLBACK_CONTEXT_LIMIT
from src.prompt_templates import (
    MODE_LABELS_ZH, RESEARCH_FIELDS, FIELD_OPTIONS, FIELD_DEFAULT, FIELD_ENGLISH,
    build_full_request, get_field_display_name, get_field_category_display_name,
)


def render():
    """Render the configure-output tab."""
    st.header(t("configure.header"))
    st.caption(t("configure.caption"))

    config = st.session_state[KEY_OUTPUT_CONFIG]

    col1, col2 = st.columns(2)

    with col1:
        mode_keys = list(MODE_LABELS_ZH.keys())
        default_mode_idx = mode_keys.index(config.mode) if config.mode in mode_keys else 0
        config.mode = st.radio(
            t("configure.mode_label"), options=mode_keys,
            format_func=lambda k: t(f"configure.mode_{k}"),
            index=default_mode_idx, help=t("configure.mode_help"),
        )

        config.language = st.radio(
            t("configure.language_label"), options=["zh", "en"],
            format_func=lambda x: t("configure.language_zh") if x == "zh" else t("configure.language_en"),
            index=0 if config.language == "zh" else 1,
        )

        # Two-level field selector
        if "field_category" not in st.session_state:
            for cat, subfields in RESEARCH_FIELDS.items():
                if config.field in subfields:
                    st.session_state[KEY_FIELD_CATEGORY] = cat
                    break
            else:
                st.session_state[KEY_FIELD_CATEGORY] = "工学"
        if "field_sub" not in st.session_state:
            st.session_state[KEY_FIELD_SUB] = config.field

        categories = list(RESEARCH_FIELDS.keys())
        cat_idx = categories.index(st.session_state[KEY_FIELD_CATEGORY]) if st.session_state[KEY_FIELD_CATEGORY] in categories else 0
        selected_category = st.selectbox(
            t("configure.field_category"), options=categories,
            format_func=lambda c: get_field_category_display_name(c),
            index=cat_idx, key="field_category_select", help=t("configure.field_category_help"),
        )
        if selected_category != st.session_state[KEY_FIELD_CATEGORY]:
            st.session_state[KEY_FIELD_CATEGORY] = selected_category
            new_subfields = RESEARCH_FIELDS.get(selected_category, {})
            st.session_state[KEY_FIELD_SUB] = list(new_subfields.keys())[0] if new_subfields else FIELD_DEFAULT
            config.field = st.session_state[KEY_FIELD_SUB]
            st.rerun()

        subfields = RESEARCH_FIELDS.get(selected_category, {})
        sub_keys = list(subfields.keys())
        current_sub = st.session_state[KEY_FIELD_SUB]
        if current_sub not in sub_keys:
            current_sub = sub_keys[0] if sub_keys else FIELD_DEFAULT
            st.session_state[KEY_FIELD_SUB] = current_sub
        sub_idx = sub_keys.index(current_sub) if current_sub in sub_keys else 0
        selected_sub = st.selectbox(
            t("configure.field_sub"), options=sub_keys,
            format_func=lambda k: get_field_display_name(k),
            index=sub_idx, key="field_sub_select", help=t("configure.field_sub_help"),
        )
        st.session_state[KEY_FIELD_SUB] = selected_sub
        config.field = selected_sub
        st.caption(t("configure.field_english", name=FIELD_ENGLISH.get(config.field, '')))

        config.citation_style = st.selectbox(
            t("configure.citation_style"), options=["numbered", "author_year", "GB/T 7714"],
            format_func=lambda x: {
                "numbered": t("configure.citation_numbered"),
                "author_year": t("configure.citation_author_year"),
                "GB/T 7714": t("configure.citation_gbt"),
            }[x], index=0,
        )

    with col2:
        config.topic = st.text_input(
            t("configure.topic"), value=config.topic,
            placeholder=t("configure.topic_placeholder"), help=t("configure.topic_help"),
        )
        config.focus_area = st.text_area(
            t("configure.focus_area"), value=config.focus_area,
            height=180, placeholder=t("configure.focus_area_placeholder"),
            help=t("configure.focus_area_help"),
        )
        config.target_length = st.slider(
            t("configure.target_length"), min_value=1500, max_value=100000,
            value=config.target_length, step=1000, help=t("configure.target_length_help"),
        )
        config.include_tables = st.checkbox(
            t("configure.include_tables"), value=config.include_tables,
            help=t("configure.include_tables_help"),
        )

    if config.mode == "custom":
        st.divider()
        config.custom_instructions = st.text_area(
            t("configure.custom_instructions"), value=config.custom_instructions,
            height=200, placeholder=t("configure.custom_placeholder"),
        )

    st.session_state[KEY_OUTPUT_CONFIG] = config

    # Token budget preview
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
