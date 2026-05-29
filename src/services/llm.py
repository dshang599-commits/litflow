"""Unified LLM call helpers + Mermaid rendering.

Extracted from app.py so every tab can import these without circular dependencies.
"""

import re
import json

import streamlit as st

from src.token_counter import estimate_tokens
from src.text_provider import create_client as unified_create_client
from src.text_provider import stream_generate as unified_stream_generate
from src.session_manager import KEY_TOTAL_INPUT_TOKENS, KEY_TOTAL_OUTPUT_TOKENS


# ---------------------------------------------------------------------------
# LLM call
# ---------------------------------------------------------------------------

def call_llm(provider: str, api_key: str, system: str, messages: list,
             model: str, max_tokens: int = 16000) -> str:
    """Unified LLM call — create client, stream, join."""
    client = unified_create_client(provider, api_key)
    parts = []
    for chunk in unified_stream_generate(provider, client, system, messages, model, max_tokens):
        parts.append(chunk)
    return "".join(parts)


# ---------------------------------------------------------------------------
# Token tracking
# ---------------------------------------------------------------------------

def track_api_call(input_text: str, output_text: str = ""):
    """Accumulate API call token consumption into global counters."""
    in_tokens = estimate_tokens(input_text)
    out_tokens = estimate_tokens(output_text) if output_text else 0
    st.session_state[KEY_TOTAL_INPUT_TOKENS] = \
        st.session_state.get(KEY_TOTAL_INPUT_TOKENS, 0) + in_tokens
    if out_tokens:
        st.session_state[KEY_TOTAL_OUTPUT_TOKENS] = \
            st.session_state.get(KEY_TOTAL_OUTPUT_TOKENS, 0) + out_tokens
    return in_tokens, out_tokens


# ---------------------------------------------------------------------------
# Mermaid diagram helpers (used by generate tab)
# ---------------------------------------------------------------------------

def sanitize_mermaid(code: str) -> str:
    """Clean AI-generated Mermaid code to avoid common parse errors."""
    code = re.sub(r'<br\s*/?>', '<br/>', code)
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


def render_mermaid(code: str, height: int = 480):
    """Render Mermaid diagram via CDN in an iframe."""
    safe_code = json.dumps(sanitize_mermaid(code))
    html_str = f"""<!DOCTYPE html>
<html>
<head>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <style>
        body {{ margin: 0; padding: 12px; background: #FAFAFE;
               font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }}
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
