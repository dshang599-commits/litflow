"""Modern SaaS UI styles — Blue gradient theme. Injects custom CSS into Streamlit."""

import streamlit as st

SAAS_CSS = """
/* ===== 全局字体与基础 ===== */
/* System font stack - no Google Fonts (blocked in China) */
html, body, [class*="css"] {
    font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI',
                 'PingFang SC', 'Microsoft YaHei', 'Hiragino Sans GB',
                 sans-serif;
}

/* ===== 品牌顶部栏 ===== */
.litflow-brand-bar {
    background: linear-gradient(135deg, #1E40AF 0%, #2563EB 50%, #3B82F6 100%);
    padding: 16px 28px;
    border-radius: 14px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    box-shadow: 0 4px 20px rgba(37,99,235,0.25);
}
.litflow-brand-bar .logo {
    font-size: 1.5rem;
    font-weight: 700;
    color: white;
    letter-spacing: -0.5px;
}
.litflow-brand-bar .logo .icon {
    margin-right: 8px;
}
.litflow-brand-bar .tagline {
    font-size: 0.85rem;
    color: rgba(255,255,255,0.8);
    font-weight: 400;
}

/* ===== 步骤进度条 ===== */
.litflow-steps {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0;
    padding: 14px 0;
    margin-bottom: 24px;
    background: white;
    border-radius: 12px;
    border: 1px solid #DBEAFE;
}
.litflow-step {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 0.9rem;
    font-weight: 500;
    color: #94A3B8;
    padding: 6px 12px;
    border-radius: 8px;
    transition: all 0.3s ease;
}
.litflow-step .step-num {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.8rem;
    font-weight: 700;
    background: #F1F5F9;
    color: #94A3B8;
    transition: all 0.3s ease;
}
.litflow-step.active {
    color: #2563EB;
    font-weight: 700;
}
.litflow-step.active .step-num {
    background: linear-gradient(135deg, #2563EB, #3B82F6);
    color: white;
    box-shadow: 0 2px 8px rgba(37,99,235,0.3);
}
.litflow-step.done {
    color: #10B981;
}
.litflow-step.done .step-num {
    background: #10B981;
    color: white;
}
.litflow-step-arrow {
    color: #CBD5E1;
    font-size: 1rem;
    margin: 0 2px;
}

/* ===== 论文卡片网格 ===== */
.litflow-paper-card {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 14px;
    margin-bottom: 8px;
    transition: all 0.2s ease;
    display: flex;
    align-items: flex-start;
    gap: 10px;
}
.litflow-paper-card:hover {
    border-color: #93C5FD;
    box-shadow: 0 4px 12px rgba(37,99,235,0.08);
    transform: translateY(-1px);
}
.litflow-paper-card .card-status {
    font-size: 1.2rem;
    flex-shrink: 0;
    margin-top: 2px;
}
.litflow-paper-card .card-body {
    flex: 1;
    min-width: 0;
}
.litflow-paper-card .card-title {
    font-weight: 600;
    color: #1E293B;
    font-size: 0.95rem;
    margin-bottom: 4px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.litflow-paper-card .card-meta {
    font-size: 0.8rem;
    color: #64748B;
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
}
.litflow-paper-card .card-meta span {
    display: flex;
    align-items: center;
    gap: 3px;
}

/* ===== 侧边栏：白色背景 ===== */
[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}
[data-testid="stSidebar"] * {
    color: #1E293B !important;
}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #1E40AF !important;
}
[data-testid="stSidebar"] input, [data-testid="stSidebar"] .stSelectbox select {
    background: #F8FAFC !important;
    border: 1px solid #D1D5DB !important;
    border-radius: 8px !important;
    color: #1E293B !important;
}
[data-testid="stSidebar"] .stButton > button {
    background: white !important;
    border: 1px solid #2563EB !important;
    color: #2563EB !important;
}
[data-testid="stSidebar"] hr {
    border-color: #DBEAFE !important;
}

/* ===== 主标题：蓝色渐变 ===== */
h1 {
    background: linear-gradient(135deg, #1E40AF, #3B82F6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-weight: 700 !important;
    font-size: 2rem !important;
    margin-bottom: 0.25rem !important;
}

/* ===== 二级/三级标题 ===== */
h2 {
    color: #1E293B !important;
    font-weight: 600 !important;
    font-size: 1.35rem !important;
}
h3 {
    color: #1E3A5F !important;
    font-weight: 600 !important;
}

/* ===== 主要按钮：蓝色渐变 pill ===== */
.stButton > button {
    background: linear-gradient(135deg, #2563EB, #1D4ED8) !important;
    color: white !important;
    border: none !important;
    border-radius: 999px !important;
    padding: 0.5rem 1.5rem !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    transition: all 0.25s ease !important;
    box-shadow: 0 2px 8px rgba(37,99,235,0.3) !important;
}
.stButton > button:hover {
    transform: translateY(-1px) scale(1.02);
    box-shadow: 0 4px 16px rgba(37,99,235,0.45) !important;
    background: linear-gradient(135deg, #3B82F6, #2563EB) !important;
}
.stButton > button:active {
    transform: translateY(0) scale(0.98);
}

/* 次要按钮 */
.stButton > button[kind="secondary"] {
    background: white !important;
    color: #2563EB !important;
    border: 2px solid #2563EB !important;
    box-shadow: none !important;
}
.stButton > button[kind="secondary"]:hover {
    background: #EFF6FF !important;
    box-shadow: 0 2px 8px rgba(37,99,235,0.15) !important;
}

/* ===== 展开器（Expander）美化 ===== */
.streamlit-expanderHeader {
    background: white !important;
    border: 1px solid #DBEAFE !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    color: #1E3A5F !important;
    padding: 0.75rem 1rem !important;
}

/* ===== 信息/成功/警告提示框 ===== */
[data-testid="stInfo"], [data-testid="stSuccess"], [data-testid="stWarning"], [data-testid="stError"] {
    border-radius: 10px !important;
    border-left: 4px solid !important;
}
[data-testid="stInfo"] {
    border-left-color: #2563EB !important;
    background: #EFF6FF !important;
}
[data-testid="stSuccess"] {
    border-left-color: #10B981 !important;
    background: #ECFDF5 !important;
}

/* ===== 指标卡片 ===== */
[data-testid="stMetric"] {
    background: white;
    border: 1px solid #DBEAFE;
    border-radius: 12px;
    padding: 1rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    transition: box-shadow 0.2s ease;
}
[data-testid="stMetric"]:hover {
    box-shadow: 0 4px 16px rgba(37,99,235,0.1);
}

/* ===== 进度条 ===== */
.stProgress > div > div {
    background: linear-gradient(90deg, #2563EB, #60A5FA) !important;
    border-radius: 999px !important;
}

/* ===== 选择框/输入框 ===== */
.stSelectbox select, .stTextInput input, .stTextArea textarea {
    border-radius: 8px !important;
    border: 1px solid #D1D5DB !important;
    transition: border-color 0.2s ease !important;
}
.stSelectbox select:focus, .stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #2563EB !important;
    box-shadow: 0 0 0 3px rgba(37,99,235,0.1) !important;
}

/* ===== 表格 ===== */
[data-testid="stTable"] {
    border-radius: 10px !important;
    overflow: hidden !important;
    border: 1px solid #DBEAFE !important;
}
[data-testid="stTable"] th {
    background: #EFF6FF !important;
    color: #1E3A5F !important;
    font-weight: 600 !important;
}

/* ===== 分隔线 ===== */
hr {
    border-color: #DBEAFE !important;
}

/* ===== 滚动条 ===== */
::-webkit-scrollbar {
    width: 6px;
}
::-webkit-scrollbar-track {
    background: transparent;
}
::-webkit-scrollbar-thumb {
    background: rgba(37,99,235,0.2);
    border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
    background: rgba(37,99,235,0.4);
}

/* ===== 复选框美化 ===== */
.stCheckbox label span {
    color: #1E293B !important;
}

/* ===== 文件上传区 ===== */
[data-testid="stFileUploader"] section {
    border: 2px dashed #93C5FD !important;
    border-radius: 12px !important;
    background: #FAFAFE !important;
    transition: border-color 0.2s ease !important;
}
[data-testid="stFileUploader"] section:hover {
    border-color: #2563EB !important;
    background: #EFF6FF !important;
}

/* ===== 生成动画容器 ===== */
.litflow-generating-box {
    background: linear-gradient(135deg, #FAFAFE 0%, #EFF6FF 100%);
    border: 2px solid #DBEAFE;
    border-radius: 14px;
    padding: 24px;
    margin: 16px 0;
    position: relative;
    overflow: hidden;
}
.litflow-generating-box::before {
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 3px;
    background: linear-gradient(90deg, transparent, #2563EB, #60A5FA, transparent);
    animation: litflow-shimmer-bar 2s ease-in-out infinite;
}
@keyframes litflow-shimmer-bar {
    0% { left: -100%; }
    100% { left: 100%; }
}
.litflow-generating-box .gen-status {
    font-size: 0.95rem;
    color: #1E40AF;
    font-weight: 600;
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    gap: 8px;
}

/* ===== 脉冲圆点 ===== */
.litflow-pulse-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #2563EB;
    display: inline-block;
    animation: litflow-pulse 1.2s ease-in-out infinite;
}
@keyframes litflow-pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.4; transform: scale(1.5); }
}

/* ===== 打字光标闪烁 ===== */
.litflow-typing {
    border-right: 3px solid #2563EB;
    padding-right: 4px;
    animation: litflow-blink 0.8s step-end infinite;
}
@keyframes litflow-blink {
    0%, 100% { border-color: #2563EB; }
    50% { border-color: transparent; }
}

/* ===== 骨架屏加载 ===== */
.litflow-skeleton {
    background: linear-gradient(90deg, #E2E8F0 25%, #F1F5F9 50%, #E2E8F0 75%);
    background-size: 200% 100%;
    animation: litflow-shimmer 1.5s ease-in-out infinite;
    border-radius: 6px;
    height: 16px;
    margin: 8px 0;
}
@keyframes litflow-shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
}

/* ===== 淡入动画 ===== */
.litflow-fade-in {
    animation: litflow-fadeIn 0.5s ease-out;
}
@keyframes litflow-fadeIn {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
}

/* ===== 标签页美化 ===== */
[data-testid="stTabs"] {
    margin-top: 8px;
}
[data-testid="stTabs"] [role="tablist"] {
    gap: 4px;
    border-bottom: 2px solid #E2E8F0;
    padding-bottom: 0;
}
[data-testid="stTabs"] button[role="tab"] {
    background: transparent !important;
    border: none !important;
    border-bottom: 3px solid transparent !important;
    border-radius: 8px 8px 0 0 !important;
    color: #64748B !important;
    font-weight: 500 !important;
    font-size: 0.92rem !important;
    padding: 10px 20px !important;
    transition: all 0.2s ease !important;
    margin-bottom: -2px;
}
[data-testid="stTabs"] button[role="tab"]:hover {
    color: #2563EB !important;
    background: rgba(37,99,235,0.04) !important;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: #2563EB !important;
    border-bottom-color: #2563EB !important;
    font-weight: 600 !important;
    background: transparent !important;
}

/* ===== 页面主体居中限宽 ===== */
[data-testid="stAppViewContainer"] > .main > .block-container {
    max-width: 1100px;
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

/* ===== 主内容区卡片化 ===== */
[data-testid="stVerticalBlock"] {
    gap: 0.75rem;
}

/* ===== 底部栏 ===== */
.litflow-footer {
    text-align: center;
    padding: 20px;
    margin-top: 32px;
    border-top: 1px solid #E2E8F0;
    color: #94A3B8;
    font-size: 0.82rem;
}
.litflow-footer a {
    color: #2563EB;
    text-decoration: none;
}

/* ===== 空状态 ===== */
.litflow-empty-state {
    text-align: center;
    padding: 48px 24px;
    color: #94A3B8;
}
.litflow-empty-state .icon {
    font-size: 3rem;
    margin-bottom: 12px;
}
.litflow-empty-state .title {
    font-size: 1.1rem;
    font-weight: 600;
    color: #64748B;
    margin-bottom: 6px;
}
.litflow-empty-state .desc {
    font-size: 0.9rem;
}

/* ===== 容器阴影层次 ===== */
.litflow-card-raised {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.06);
    margin-bottom: 16px;
    transition: box-shadow 0.2s ease;
}
.litflow-card-raised:hover {
    box-shadow: 0 4px 16px rgba(0,0,0,0.06), 0 2px 4px rgba(0,0,0,0.04);
}

/* ===== 无障碍: 焦点指示器 (Critical) ===== */
*:focus-visible {
    outline: 2px solid #2563EB !important;
    outline-offset: 2px !important;
    border-radius: 4px;
}
/* Streamlit 原生按钮/输入框已有焦点样式, 不覆盖 */
.stButton > button:focus-visible,
input:focus-visible,
textarea:focus-visible,
select:focus-visible {
    outline: 2px solid #2563EB !important;
    outline-offset: 2px !important;
}

/* ===== 无障碍: 尊重用户动画偏好 ===== */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
    }
    .litflow-pulse-dot { animation: none !important; opacity: 1; }
    .litflow-generating-box::before { animation: none !important; }
    .litflow-typing { animation: none !important; border-right-color: transparent; }
}

/* ===== 响应式: 平板 (≤768px) ===== */
@media (max-width: 768px) {
    [data-testid="stAppViewContainer"] > .main > .block-container {
        max-width: 100%;
        padding: 0.75rem 0.75rem 1.5rem;
    }
    h1 { font-size: 1.5rem !important; }
    h2 { font-size: 1.15rem !important; }
    h3 { font-size: 1rem !important; }
    .litflow-brand-bar {
        flex-direction: column; gap: 6px; padding: 12px 16px;
    }
    .litflow-steps {
        flex-wrap: wrap; gap: 4px; padding: 10px 6px;
    }
    .litflow-step {
        font-size: 0.78rem; padding: 4px 6px;
    }
    .litflow-step .step-num {
        width: 22px; height: 22px; font-size: 0.7rem;
    }
    .litflow-step-arrow { display: none; }
    .stButton > button {
        padding: 0.4rem 1rem !important;
        font-size: 0.82rem !important;
    }
    /* 指标卡片堆叠 */
    [data-testid="stMetric"] {
        padding: 0.75rem;
    }
}

/* ===== 响应式: 手机 (≤480px) ===== */
@media (max-width: 480px) {
    .litflow-brand-bar { padding: 10px 12px; border-radius: 10px; }
    .litflow-brand-bar .logo { font-size: 1.2rem; }
    .litflow-brand-bar .tagline { font-size: 0.75rem; }
    .litflow-steps { padding: 8px 2px; }
    .litflow-step { font-size: 0.7rem; padding: 3px 4px; }
    .litflow-step .step-num { width: 18px; height: 18px; font-size: 0.65rem; }
    .litflow-generating-box { padding: 16px; }
}

/* ===== 打印优化 ===== */
@media print {
    [data-testid="stSidebar"],
    .litflow-brand-bar,
    .litflow-steps,
    .stButton,
    header { display: none !important; }
    [data-testid="stAppViewContainer"] > .main > .block-container {
        max-width: 100%; padding: 0;
    }
    body { background: white; color: black; }
}
"""


def inject_styles():
    """Inject the Modern SaaS (Blue) CSS into the Streamlit app."""
    st.markdown(f"<style>{SAAS_CSS}</style>", unsafe_allow_html=True)
