"""Brand bar with step progress indicator."""
import streamlit as st
from src.i18n import t
from src.session_manager import (
    KEY_PAPERS, KEY_OUTLINE, KEY_GENERATED_TEXT, KEY_OUTLINE_CONFIRMED,
)


def render():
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


