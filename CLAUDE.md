# CLAUDE.md — LitFlow v1.4

AI 驱动的学术写作助手。Streamlit Web 应用，上传 PDF 论文 → 生成文献综述/SCI 论文。

## 项目架构

```
app.py                      # 98行 纯路由 — main() 调 6个Tab + 3个组件
src/
├── tabs/                   # 6 个业务页面, 每个一个 render() 函数
│   ├── upload.py           # Tab 1: PDF 上传 & 文本提取
│   ├── review.py           # Tab 2: 论文审阅 & AI摘要
│   ├── configure.py        # Tab 3: 输出配置 (模式/语言/学科/字数)
│   ├── generate.py         # Tab 4: 大纲生成 → 正文流式生成
│   ├── export.py           # Tab 5: 格式解析/配图生成/文本优化/多格式导出
│   └── translate.py        # Tab 6: 分块翻译引擎 (术语审核/表格保护)
├── components/             # UI 组件
│   ├── sidebar.py          # 侧边栏 (API Key/Provider/Token仪表盘/图片设置)
│   ├── brand_bar.py        # 品牌栏 + 步骤进度条
│   └── disclaimer.py       # 首次启动免责弹窗
├── services/
│   └── llm.py              # 统一 LLM 调用 + Token追踪 + Mermaid渲染
├── clients/
│   └── base_openai_compatible.py  # OpenAI兼容Client基类 (模板方法模式)
├── deepseek_client.py      # 5 个文本Provider, 每个 ~55-82行
├── claude_client.py        # Claude (Anthropic SDK, 独立实现)
├── qwen_client.py / openai_client.py / zhipu_client.py
├── exporter.py             # 5 格式导出 (MD/Word/PDF/LaTeX/TXT)
├── image_generator.py      # 4 家图片生成 API
├── pdf_processor.py        # PDF 文本提取 (PyMuPDF + pdfplumber 双引擎)
├── token_counter.py        # Token 估算 (tiktoken cl100k) + 预算管理
├── prompt_templates.py     # 提示词构建 (综述/论文/翻译/大纲)
├── optimize_prompts.py     # 文本优化 (润色/缩写/扩写/去AI味)
├── session_manager.py      # 所有 KEY_* 常量 + init_session()
├── i18n.py                 # ~800 条中英翻译
├── config_manager.py       # API Key 本地加密存储 (Fernet)
└── styles.py               # 蓝白 SaaS 主题 CSS
tests/                      # 36 个测试, 3 个模块
review/                     # 架构审查文档
```

## 核心约定

### 添加新 Provider 的步骤
1. 在 `src/` 下创建 `xxx_client.py`
2. 定义异常类（继承 text_provider 的统一基类）
3. 如果用 OpenAI 兼容 API：创建 `OpenAICompatibleClient` 实例，委托 `stream`/`generate`
4. 如果用自有 SDK（如 Claude）：手写完整的 `stream_generate()` + `generate_sync()`
5. 模块底部调用 `register_provider(TextProvider(...))`
6. 在 `app.py` 加一行 `import src.xxx_client`
7. 什么都不用改——sidebar 自动发现新 Provider

### Session State
- 所有 KEY_* 常量定义在 `src/session_manager.py`
- **禁止**在任何其他文件中使用裸字符串访问 session state
- 新增 session key 必须先在 session_manager.py 添加常量

### Tab 开发
- 每个 Tab 文件只有一个 public 函数：`render()`
- 内部辅助函数用 `_` 前缀（如 `_process_pdfs`）
- Tab 之间通过 `st.session_state` 通信，不直接互相调用

### 样式
- 系统字体栈，不用 Google Fonts（国内被墙）
- 所有 CSS 在 `src/styles.py` 的 `SAAS_CSS` 字符串中
- Streamlit 主题色通过 `.streamlit/config.toml` 设置

## 安全规则

- **API Key**: Fernet 加密存储到 `~/.litreview/.keyfile`, chmod 0o600
- **PDF 上传**: 100MB 上限
- **图片下载**: 流式 10MB 上限
- **所有 LLM/图片 API 调用**: 统一 120s 超时, 3 次重试
- **首次启动**: 显示免责弹窗，用户同意后才进入主界面
- **License Key**: 未实现 (在 issues.md 中标记为待办)

## 测试

```bash
pytest tests/ -v          # 36 个测试
pytest tests/ --cov=src   # 带覆盖率
```

## 启动

```bash
cd litflow/
streamlit run app.py       # http://localhost:8501
```

## 联系方式

Designed by SHANGDI · shangdi6215@163.com
