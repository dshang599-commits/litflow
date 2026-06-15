"""LitFlow — AI Literature Review Generator.

Upload PDF papers, configure output requirements, auto-generate literature reviews
or SCI conference papers via Claude / DeepSeek / Qwen / OpenAI / Zhipu APIs.
"""

from datetime import datetime

import streamlit as st

# --- Page config (must be first Streamlit call) ---
st.set_page_config(
    page_title="LitFlow — AI Literature Review Generator",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Session init ---
from src.session_manager import init_session
init_session()

# --- Import providers (self-register into text_provider registry) ---
import src.deepseek_client  # noqa: F811
import src.claude_client    # noqa: F811
import src.qwen_client      # noqa: F811
import src.openai_client    # noqa: F811
import src.zhipu_client     # noqa: F811

# --- Load saved config ---
from src.session_manager import KEY_PROVIDER, KEY_MODEL, KEY_API_KEY, KEY_IMG_PROVIDER, KEY_IMG_API_KEY, KEY_REMEMBER
from src.config_manager import load_config

_saved = load_config()
st.session_state[KEY_PROVIDER] = _saved.get("text_provider", st.session_state[KEY_PROVIDER])
st.session_state[KEY_MODEL] = _saved.get("text_model", st.session_state[KEY_MODEL])
st.session_state[KEY_IMG_PROVIDER] = _saved.get("img_provider", st.session_state[KEY_IMG_PROVIDER])
if "remember" not in st.session_state:
    st.session_state[KEY_REMEMBER] = _saved.get(KEY_REMEMBER, False)
if _saved.get(KEY_REMEMBER):
    if _saved.get("text_api_key") and not st.session_state[KEY_API_KEY]:
        st.session_state[KEY_API_KEY] = _saved["text_api_key"]
    if _saved.get("img_api_key") and not st.session_state[KEY_IMG_API_KEY]:
        st.session_state[KEY_IMG_API_KEY] = _saved["img_api_key"]

# --- UI ---
from src.styles import inject_styles
from src.components.sidebar import render_sidebar  # noqa: F401 (imports needed: render_image_sidebar, render_token_gauge called internally)
from src.components.brand_bar import render as render_brand
from src.components.disclaimer import render as render_disclaimer

# --- Tabs ---
from src.tabs.upload import render as render_upload
from src.tabs.review import render as render_review
from src.tabs.configure import render as render_configure
from src.tabs.generate import render as render_generate
from src.tabs.export import render as render_export
from src.tabs.translate import render as render_translate

from src.i18n import t


# ============================================================
# Main
# ============================================================

def main():
    inject_styles()
    render_disclaimer()
    render_sidebar()
    render_brand()

    tabs = st.tabs([
        f"① {t('brand.step_upload')} PDF",
        f"② {t('brand.step_review')}",
        f"③ {t('brand.step_configure')}",
        f"④ {t('brand.step_generate')}",
        f"⑤ {t('brand.step_export')}",
        f"\U0001f310 {t('translate.tab')}",
    ])

    with tabs[0]: render_upload()
    with tabs[1]: render_review()
    with tabs[2]: render_configure()
    with tabs[3]: render_generate()
    with tabs[4]: render_export()
    with tabs[5]: render_translate()

    st.divider()
    st.markdown(f"""
    <div class="litflow-footer">
        {t('footer.text')}
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
