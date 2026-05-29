# LitFlow v2.0 — 可执行任务清单

> 来源: Architecture Review + TDD Strategy + Review Report + 之前的审查
> 每个 Issue 是一个垂直切片 — 独立可完成、可验证

---

## 🔴 Phase 1: 打地基（Bug 修复 + 安全网）

### Issue #1: 修复 i18n.py TRANSLATIONS 字典注释异常
- **文件**: `src/i18n.py:645`
- **问题**: 注释 `# ===== 通用 / Common =====` 缩进异常地出现在字典内部
- **操作**: 将注释移到字典外, 或正确加入 `"common.tokens"` 的上面
- **验证**: `python -c "from src.i18n import t; print(t('common.tokens'))"` 不报错
- **预计**: 5 分钟

### Issue #2: 修复 image_generator PROVIDERS 冻结变量
- **文件**: `src/image_generator.py:144`
- **问题**: `PROVIDERS = get_providers()` 在 import 时执行, 语言切换后不更新
- **操作**: 删除第 144 行, 所有引用处直接调用 `get_providers()`
- **验证**: `grep -n "PROVIDERS" src/image_generator.py` 确认不会误用过期变量
- **预计**: 10 分钟

### Issue #3: Session Key 字符串全部常量化
- **文件**: `src/session_manager.py` + `app.py`
- **问题**: app.py 有 ~40+ 处裸 session key 字符串
- **操作**: 
  1. 在 `session_manager.py` 新增缺失的 KEY_* 常量 (~10 个)
  2. 在 `app.py` 全局替换裸字符串为 KEY_* 引用
- **验证**: `grep -nP 'session_state\["[a-z_]' app.py` 应返回空
- **预计**: 30 分钟

### Issue #4: 建立 tests/ 基础设施 + 测 pdf_processor
- **文件**: 新建 `tests/conftest.py`, `tests/test_pdf_processor.py`
- **内容**: clean_text 6 个测试 + detect_language 4 个测试 + extract_pdf 基本测试
- **工具**: `pip install pytest pytest-cov`
- **验证**: `pytest tests/ -v` 全部通过
- **预计**: 1 小时

### Issue #5: 测 exporter.py
- **文件**: 新建 `tests/test_exporter.py`
- **内容**: export_text → export_markdown → _latex_escape (提为 public)
- **验证**: `pytest tests/ -v` 全部通过
- **预计**: 45 分钟

### Issue #6: 修复 Google Fonts 被墙
- **文件**: `src/styles.py:7`
- **问题**: `@import url('https://fonts.googleapis.com/css2?...')` 国内无法加载
- **操作**: 删除 @import, 改用系统字体栈 `system-ui, -apple-system, ...` 或用国内 CDN
- **验证**: 打开页面, 检查开发者工具 Network 标签 — 无 Google Fonts 请求
- **预计**: 5 分钟

---

## 🟡 Phase 2: 拆分巨石 app.py

### Issue #7: 创建 CLAUDE.md
- **文件**: 新建 `CLAUDE.md`
- **内容**: 项目约定 (目录结构, 命名规范, 添加新 Provider 的步骤, 安全规则)
- **验证**: CC 打开项目时自动加载
- **预计**: 20 分钟

### Issue #8: 提取 src/services/llm.py
- **内容**: 将 `_call_llm()` + `_track_api_call()` 从 app.py 移到独立的 service 模块
- **验证**: 所有 Tab 的 API 调用仍正常工作
- **预计**: 30 分钟

### Issue #9: 提取 src/components/ (UI 组件)
- **内容**: `render_sidebar()` → `src/components/sidebar.py`, 
  `_render_brand_bar()` → `src/components/brand_bar.py`,
  `_render_disclaimer()` → `src/components/disclaimer.py`
- **验证**: 启动后页面无变化, 侧边栏正常工作
- **预计**: 1 小时

### Issue #10: 拆分 Tab 1-3 (上传/审阅/配置)
- **内容**: app.py → `src/tabs/upload.py`, `review.py`, `configure.py`
- **验证**: 每个 Tab 独立启动测试 (mock session state)
- **预计**: 1.5 小时

### Issue #11: 拆分 Tab 4-6 (生成/导出/翻译)
- **内容**: app.py → `src/tabs/generate.py`, `export.py`, `translate.py`
- **验证**: 每个 Tab 独立启动测试
- **预计**: 1.5 小时

### Issue #12: 瘦身 app.py 为纯路由
- **内容**: app.py 缩减到 ~150 行, 只剩 `main()` 调用各 Tab
- **验证**: 功能完全不变, 所有 Tab 正常运行
- **预计**: 30 分钟

---

## 🔵 Phase 3: 消除重复 + 提升

### Issue #13: OpenAI 兼容 client 提取 BaseClient
- **文件**: 新建 `src/clients/base_openai_client.py`
- **内容**: 将 deepseek/qwen/openai/zhipu 四家共享的 stream_generate 逻辑提取为基类
- **每家的差异**: base_url, models, error_parser callback
- **验证**: 5 个 provider 的 4 个功能不变, 测试通过
- **预计**: 2 小时

### Issue #14: 图片生成统一为 registry 模式
- **文件**: `src/image_generator.py`
- **内容**: `generate_image()` 的 if/elif 替换为 registry dispatch (对齐 text_provider 模式)
- **验证**: 4 个图片 provider 功能不变
- **预计**: 1 小时

### Issue #15: i18n → JSON 文件
- **内容**: `src/i18n.py` 的 TRANSLATIONS 字典 → `data/i18n.json`, `FIELD_*` 常量 → `data/fields.json`
- **保留**: `t()` 函数不变, 从 JSON 加载
- **验证**: 所有翻译输出不变, 中英文切换正常
- **预计**: 1 小时

---

## 🏅 Phase 4: 完善

### Issue #16: 版本号统一为 v2.0
- **文件**: `app.py` 底部 footer, `src/i18n.py` sidebar.footer
- **验证**: 页面所有出现版本号的地方都是 v2.0
- **预计**: 5 分钟

### Issue #17: 移动端 @media 适配
- **文件**: `src/styles.py`
- **操作**: 为 `max-width: 768px` 添加媒体查询, 卡片全宽, 字体缩小
- **预计**: 30 分钟

### Issue #18: 暗色模式 (可选)
- **预计**: 2 小时 (Color scheme CSS variables 重构)

---

## 进度追踪

| Issue | 状态 | 优先级 | 预计时间 |
|---|---|---|---|
| #1 fix i18n dict | ⬜ TODO | 🔴 P0 | 5min |
| #2 fix PROVIDERS | ⬜ TODO | 🔴 P0 | 10min |
| #3 KEY_* 常量化 | ⬜ TODO | 🔴 P0 | 30min |
| #4 tests: pdf_processor | ⬜ TODO | 🔴 P0 | 1h |
| #5 tests: exporter | ⬜ TODO | 🔴 P0 | 45min |
| #6 Google Fonts | ⬜ TODO | 🔴 P0 | 5min |
| #7 CLAUDE.md | ⬜ TODO | 🟡 P1 | 20min |
| #8 services/llm.py | ⬜ TODO | 🟡 P1 | 30min |
| #9 components/*.py | ⬜ TODO | 🟡 P1 | 1h |
| #10 tabs 1-3 | ⬜ TODO | 🟡 P1 | 1.5h |
| #11 tabs 4-6 | ⬜ TODO | 🟡 P1 | 1.5h |
| #12 app.py 路由化 | ⬜ TODO | 🟡 P1 | 30min |
| #13 BaseClient | ⬜ TODO | 🔵 P2 | 2h |
| #14 img registry | ⬜ TODO | 🔵 P2 | 1h |
| #15 i18n→JSON | ⬜ TODO | 🔵 P2 | 1h |
| #16 version 统一 | ⬜ TODO | 🏅 P3 | 5min |
| #17 移动端适配 | ⬜ TODO | 🏅 P3 | 30min |
| #18 暗色模式 | ⬜ TODO | 🏅 P3 | 2h |

**总计**: ~14.5 小时
