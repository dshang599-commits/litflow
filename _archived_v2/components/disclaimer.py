"""Disclaimer modal — shown on first launch."""
import streamlit as st
from src.styles import inject_styles


def render():
    """首次启动显示免责弹窗，用户同意后才进入主界面。"""
    if st.session_state.get("_disclaimer_accepted", False):
        return

    inject_styles()

    st.markdown("""
    <div style="text-align:center; padding:40px 0 20px 0;">
        <h1 style="font-size:2.5rem;">⚡ LitFlow</h1>
        <p style="font-size:1.1rem; color:#64748B;">AI 驱动的学术写作助手 v2.0</p>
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


