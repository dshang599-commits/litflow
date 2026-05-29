# LitFlow TDD 测试策略

> Methodology: mattpocock/tdd skill — 垂直切片, behavior over implementation, public interface testing

---

## 优先级矩阵

| 优先级 | 模块 | 类型 | 原因 |
|---|---|---|---|
| 🥇 P0 | `exporter.py` | 纯函数 | 5 种导出格式, 零外部依赖, 最易测, 改了最容易出 Bug |
| 🥇 P0 | `pdf_processor.py` | 纯函数 + 文件 I/O | 核心入口, clean_text/detect_language 有 tricky 边缘情况 |
| 🥈 P1 | `token_counter.py` | 纯函数 | estimate_tokens 和 calculate_budget 是 Token 管理的核心 |
| 🥈 P1 | `prompt_templates.py` | 纯函数 | build_full_request 的 prompt 构造是生成质量的关键 |
| 🥉 P2 | `config_manager.py` | 文件 I/O | encrypt/decrypt/mask_key, 影响 API Key 安全 |
| 🏅 P3 | UI (Playwright) | 端到端 | 等模块拆分后每个 Tab 一个 smoke test |

---

## 测试策略 (遵循 TDD 方法论)

### 原则
- ✅ 测试行为 (WHAT), 不测试实现 (HOW)
- ✅ 通过 Public API 测试
- ✅ 垂直切片 — 一个 test → 一个 implement → 重复
- ❌ 不 mock 内部协作者
- ❌ 不测 private 函数
- ❌ 不走过早抽象

---

## 模块 1: pdf_processor.py

### 测试目标 (Public API: `extract_pdf()`, `clean_text()`, `detect_language()`)

#### clean_text (纯函数 — 最高 ROI)

| Test | Input | Expected |
|---|---|---|
| 正常文本不修改 | `"Hello World"` | `"Hello World"` |
| 折叠 3+ 空行 | `"a\n\n\n\nb"` | `"a\n\nb"` |
| 连字符断行修复 | `"water-\nproof"` | `"waterproof"` |
| 表单控制符清除 | `\x0c` 字符 | 被删除 |
| 全角符号标准化 | `‐` (U+2010) | `-` |
| 中文文本 | `"混凝​土"` | 零宽空格被处理 |
| 首尾空白 | `"  hello  "` | `"hello"` |

#### detect_language (纯函数)

| Test | Input | Expected |
|---|---|---|
| 纯中文 | 500 字中文段落 | `"zh"` |
| 纯英文 | 500 字英文段落 | `"en"` |
| 中英混合 30% CJK | 科研论文摘要 | `"mixed"` |
| 空字符串 | `""` | `"unknown"` |
| CJK 边界值 15% | 刚好 15% CJK | `"zh"` / `"mixed"` 边界 |

#### extract_pdf (需要测试 fixtures)

| Test | Fixture | Expected |
|---|---|---|
| 正常 PDF | 2 页学术 PDF | PaperData 有 title/authors/full_text |
| 加密 PDF | 密码保护的 PDF | PaperData.error 不为空 |
| 过大 PDF | >100MB | PaperData.error 含"过大" |
| 扫描版 PDF | 图片 PDF 无文字 | PaperData.warning 含"scan" |
| 文件不存在 | 不存在的路径 | 抛出异常 (需要决定行为) |

### 执行计划

```
SLICE 1: clean_text 的 6 个测试 → 确认当前行为
SLICE 2: detect_language 的 4 个测试 → 确认边界值
SLICE 3: extract_pdf 需要 2 个 fixtures → 正常 + 异常
```

---

## 模块 2: exporter.py

### 测试目标 (Public API: `export_markdown()`, `export_text()`, `_latex_escape()`)

#### export_markdown (纯函数)

| Test | Input | Expected |
|---|---|---|
| 基本输出 | text="Hello", metadata={"title":"T"} | bytes 含 YAML frontmatter + "Hello" |
| 无 metadata | text="Hello", metadata=None | bytes 含默认 YAML frontmatter |
| 中文 | text="你好世界" | UTF-8 bytes, 正确编码 |

#### export_text (纯函数)

| Test | Input | Expected |
|---|---|---|
| 基本输出 | `"Hello"` | `b"Hello"` |
| 中文 | `"你好"` | 正确 UTF-8 bytes |

#### _latex_escape (pure, but currently private — consider exposing)

| Test | Input | Expected |
|---|---|---|
| `&` | `"a & b"` | `"a \\& b"` |
| `%` | `"100%"` | `"100\\%"` |
| `_` | `"foo_bar"` | `"foo\\_bar"` |
| 反斜杠 | `"a\\b"` | 正确处理 |
| 组合 | `"price_$5 & 10%"` | 全部转义 |

### 执行计划

```
SLICE 1: export_text → 最简单, 先测
SLICE 2: export_markdown → 测 frontmatter 结构
SLICE 3: export_docx → 需要 python-docx, 测生成的 docx 有正确段落
SLICE 4: _latex_escape → 提为 public, 测边界
```

---

## 模块 3: token_counter.py (bonus, 高价值)

| Test | Input | Expected |
|---|---|---|
| estimate_tokens 英文 | 750 字英文 | ~1000 tokens |
| estimate_tokens 中文 | 中文段落 | 按字符数比例估算 |
| calculate_budget exceeded | papers 超过 limit | warning="exceeded" |
| calculate_budget safe | papers < 50% limit | warning="" |

---

## 测试工具选型

```python
# 推荐: pytest (轻量, 纯 Python, 已有生态)
# requirements-dev.txt
pytest>=8.0
pytest-cov  # 覆盖率报告
```

---

## 目录结构

```
tests/
├── conftest.py              # 共享 fixtures (测试 PDF 等)
├── test_pdf_processor.py    # SLICE 1-3
├── test_exporter.py          # SLICE 1-4
├── test_token_counter.py    # bonus
└── fixtures/
    ├── sample_2page.pdf      # 正常 2 页 PDF
    └── sample_scanned.pdf    # 扫描版 PDF
```
