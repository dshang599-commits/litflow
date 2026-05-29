"""Streamlit session state initialization and key constants."""

import streamlit as st

# --- Session state keys ---
KEY_PAPERS = "papers_data"
KEY_API_KEY = "api_key"
KEY_PROVIDER = "provider"
KEY_MODEL = "model"
KEY_OUTPUT_CONFIG = "output_config"
KEY_GENERATED_TEXT = "generated_text"
KEY_TOKEN_BUDGET = "token_budget"
KEY_EXTRACTION_DONE = "extraction_done"
KEY_GENERATION_RUNNING = "generation_running"
# Image generation
KEY_IMG_PROVIDER = "img_provider"
KEY_IMG_API_KEY = "img_api_key"
KEY_IMG_GENERATED = "img_generated"
KEY_IMG_RUNNING = "img_running"
KEY_PAPER_SUMMARIES = "paper_summaries"
KEY_OUTLINE = "outline"
KEY_ARCHITECTURE_DIAGRAM = "architecture_diagram"
KEY_OUTLINE_CONFIRMED = "outline_confirmed"
# Translation
KEY_TRANSLATED_TEXT = "translated_text"
KEY_TRANSLATING = "translating"
# 全局 Token 消耗追踪
KEY_TOTAL_INPUT_TOKENS = "total_input_tokens"
KEY_TOTAL_OUTPUT_TOKENS = "total_output_tokens"


def init_session():
    """Initialize all session state defaults if not already set."""
    defaults = {
        KEY_PAPERS: [],
        KEY_API_KEY: "",
        KEY_PROVIDER: "deepseek",
        KEY_MODEL: "deepseek-v4-flash",
        KEY_GENERATED_TEXT: "",
        KEY_TOKEN_BUDGET: None,
        KEY_EXTRACTION_DONE: False,
        KEY_GENERATION_RUNNING: False,
        # Image generation
        KEY_IMG_PROVIDER: "nano_banana",
        KEY_IMG_API_KEY: "",
        KEY_IMG_GENERATED: [],
        KEY_IMG_RUNNING: False,
        KEY_PAPER_SUMMARIES: {},
        KEY_OUTLINE: "",
        KEY_ARCHITECTURE_DIAGRAM: "",
        KEY_OUTLINE_CONFIRMED: False,
        # Translation
        KEY_TRANSLATED_TEXT: "",
        KEY_TRANSLATING: False,
        # 全局 Token 消耗追踪
        KEY_TOTAL_INPUT_TOKENS: 0,
        KEY_TOTAL_OUTPUT_TOKENS: 0,
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default

    # OutputConfig requires special handling (not a primitive)
    if KEY_OUTPUT_CONFIG not in st.session_state:
        from .prompt_templates import OutputConfig
        st.session_state[KEY_OUTPUT_CONFIG] = OutputConfig()
