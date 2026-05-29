# LitFlow v1.4 — Review (双轴审查)

> Methodology: mattpocock/review skill — Standards 轴 + Spec 轴

---

## Spec 轴: 是否实现了预期功能

| 需求 (来自记忆文件/使用指南) | 状态 | 证据 |
|---|---|---|
| 上传 PDF 批量提取 | ✅ 完成 | `process_pdfs()` + PyMuPDF/pdfplumber 双引擎 |
| 审阅筛选 + AI 摘要 | ✅ 完成 | `render_tab_review()` + `_generate_paper_summary()` |
| 输出类型配置 (综述/论文/自定义) | ✅ 完成 | `OutputConfig` + 3 种 mode |
| 41 学科级联选择 | ⚠️ 部分 | `prompt_templates.py` 只有约 20 个学科, 记忆说 41 个 |
| 大纲生成 + 架构图 (Mermaid) | ✅ 完成 | `_run_outline_generation()` + `_render_mermaid()` |
| 正文流式生成 + 断点续写 | ✅ 完成 | 流式输出 + `_gen_partial` 保存 |
| 5 格式导出 (MD/Word/PDF/LaTeX/TXT) | ✅ 完成 | `export_markdown`/`docx`/`pdf`/`latex`/`text` |
| 配图生成 (4 家 API) | ✅ 完成 | Nano Banana/GPT/Recraft/Wanx |
| 翻译 (中↔英 + 术语提取) | ✅ 完成 | 分块翻译 + 表格保护 + 术语审核 |
| 文本优化 (润色/缩写/扩写/去AI) | ✅ 完成 | `optimize_prompts.py` 4 个操作 |
| 中英文 i18n | ✅ 完成 | `i18n.py` ~800 条翻译 |
| License Key 系统 | ❌ 未实现 | 记忆文件标记为 `[ ]` 待办 |
| README (API 申请教程) | ❌ 未实现 | 记忆文件标记为 `[ ]` 待办 |
| 会话持久化 (自动存档) | ❌ 未实现 | 记忆文件标记为设计阶段 |
| CLAUDE.md | ❌ 缺失 | 无项目级 AI 辅助规范 |

---

## Standards 轴: 是否遵循项目自己的编码规范

### 从代码推断的 convention (项目没有明确的 CLAUDE.md/STYLE.md, 只能从代码一致性推导)

| 规范 | 遵守情况 |
|---|---|
| **Provider 统一接口** (create_client + stream_generate) | ✅ 5/5 一致 |
| **Client 注册模式** (register_provider 在模块底部) | ✅ 5/5 一致 |
| **Typing** (Generator、Optional、dataclass) | ⚠️ 部分 — `zhipu_client.py` typing 比 deepseek 少 `: list`, 见下方 |
| **异常层次** (ProviderError → AuthenticationError → 具体) | ✅ 5/5 一致 |
| **Session key 常量化** (KEY_* 在 session_manager) | ❌ 不遵守 — app.py 大量裸字符串, 见下方 |
| **i18n key 命名** (module.section_description) | ✅ 整体一致, 但 `img_provider.*` 键对应不同的格式风格 |
| **Docstring** (模块顶部 `"""..."""` ) | ✅ 所有 src/ 模块有 |
| **Timeout 统一 (120s)** | ✅ 所有 client |
| **Model default 一致性** | ❌ deepseek 默认 `deepseek-chat` 但 registry 说 `deepseek-v4-flash` |

### 具体违规

| 位置 | 问题 | 严重度 |
|---|---|---|
| `app.py` ~40+ 处 | 使用裸 session key 字符串而非 KEY_* 常量 | 🟡 Medium |
| `i18n.py:645` | TRANSLATIONS 字典内注释缩进异常 | 🔴 High |
| `image_generator.py:144` | 模块级 PROVIDERS 变量在 import 时冻结, 语言切换不更新 | 🔴 High |
| `deepseek_client.py:46` | 参数默认 model="deepseek-chat" 与 registry 不一致 | 🟡 Medium |
| `zhipu_client.py` | typing 较其他 3 个 openai_compatible client 缺少一些类型标注 | 🟢 Low |
| `styles.py:98-143` | .litflow-paper-card 定义但从未使用 | 🟢 Low |
| 侧边栏 footer | 写 v1.3, 其他位置写 v1.4 | 🟢 Low |
| 没有 `tests/` | 零测试覆盖率 | 🔴 High |

---

## 总结

| 轴 | 通过/失败 | 发现数 |
|---|---|---|
| **Spec** | ⚠️ 核心功能 13/15 完成, 商用 0/4 完成 | 5 gaps |
| **Standards** | ⚠️ 整体一致但有 8 处偏离 | 8 findings |

**最严重问题**: i18n.py 字典结构异常 (可能导致运行时 key 丢失) + PROVIDERS 冻结变量 (语言切换后图片 API 名称不更新) + 零测试 (改动不可验证)。
