# LitFlow 历史记录 / 自动保存设计方案

## 问题

所有数据在 `st.session_state`（Streamlit 会话内存）中。刷新/断网/浏览器崩溃 → **全部丢失**：
- 上传的 PDF 提取结果（重新提取耗时）
- AI 生成的正文（最痛苦）
- 大纲和架构图
- 翻译结果

---

## 存储结构

```
~/.litreview/sessions/
├── auto_save.json            ← 最新自动保存（覆盖式，30s 一次）
├── checkpoint_1.json          ← 关键节点快照（生成完成后）
├── checkpoint_2.json
├── manual_20260529_1430.json  ← 用户手动保存
└── ...
```

每个快照为 JSON，包含：metadata + papers + generated_text + outline + diagram + config + summaries + translated_text。

图片不存入 JSON（体积太大），存本地路径引用。

---

## 保存内容

| 数据 | 保存 | 理由 |
|------|:--:|------|
| 论文列表（标题/作者/全文/选中状态）| 全存 | 重新提取成本最高 |
| 生成的正文 | 全存 | 核心产出 |
| 大纲 + 架构图 | 全存 | 生成成本高 |
| 输出配置 | 全存 | 轻量，恢复体验好 |
| 论文 AI 摘要 | 全存 | API 调用有成本 |
| 翻译结果 | 全存 | 耗时最长 |
| 生成的图片 | 不存 | 10MB+/张，存本地路径引用 |
| API Key | 不存 | 安全，由 config_manager 单独管理 |
| Token 计数 | 不存 | 可重新计算 |
| UI 临时状态（按钮、flag 等）| 不存 | 恢复后无意义 |

---

## 触发时机

| 触发条件 | 目标文件 | 说明 |
|---------|---------|------|
| 定时自动保存（每 30s） | `auto_save.json` | 覆盖写入 |
| PDF 提取完成 | `checkpoint_N.json` | 递增编号 |
| 大纲生成完成 | `checkpoint_N.json` | |
| 正文生成完成 | `checkpoint_N.json` | |
| 翻译完成 | `checkpoint_N.json` | |
| 用户点击"保存"按钮 | `manual_时间戳.json` | 侧边栏按钮 |
| 浏览器关闭/刷新 | `auto_save.json` | 前端 `beforeunload` + 后端快照 |

---

## 恢复流程

```
用户打开 LitFlow
    ↓
检查 auto_save.json 是否存在且时间新鲜（< 24h）
    ↓ 存在
弹窗："检测到未完成的工作（X 分钟前），是否恢复？"
    [恢复] → 加载全部数据到 st.session_state，回到之前进度
    [丢弃] → 清空 auto_save.json，全新会话
    ↓ 不存在
正常启动
```

---

## 技术实现

### 新增文件

**`litFlow-tool/src/auto_save.py`** — 核心模块

```python
def save_snapshot(session_data: dict, name: str = "auto_save")
    """保存当前会话快照到磁盘（JSON + gzip）"""

def load_snapshot(name: str) -> dict | None
    """从磁盘加载快照"""

def list_snapshots() -> list[dict]
    """列出所有可用快照（按时间排序）"""

def get_latest_auto_save() -> dict | None
    """获取最新的 auto_save.json，超过 24h 过期则忽略"""

def clean_old_snapshots(keep: int = 5)
    """清理旧 checkpoint，保留最近 N 个"""

def collect_snapshot_data() -> dict
    """从 st.session_state 收集所有需要保存的数据"""
```

### 改动文件

**`session_manager.py`** — 新增 key：
```python
KEY_LAST_SAVE_TIME = "last_save_time"
KEY_SESSION_ID = "session_id"
```

**`app.py`** — 加钩子：
1. `main()` 启动时 → 调用恢复检测弹窗
2. `render_sidebar()` → 新增"手动保存"按钮
3. 各关键操作完成后 → 调用 `save_snapshot()`
4. 生成/翻译完成后 → 调用 `save_snapshot(name="checkpoint_N")`
5. 定时保存逻辑 → 用 `time.time()` 差值 + `st.rerun()` 实现伪定时器

### 定时保存实现（伪代码）

```python
# 在 main() 中
now = time.time()
if now - st.session_state.get(KEY_LAST_SAVE_TIME, 0) > 30:
    save_snapshot(collect_snapshot_data(), name="auto_save")
    st.session_state[KEY_LAST_SAVE_TIME] = now
```

---

## 存储量估算

| 场景 | 大小 |
|------|------|
| 10 篇 PDF + 正文 + 大纲 | ~2-5 MB（未压缩） |
| 1 个 auto_save + 3 个 checkpoint | ~15 MB |
| gzip 压缩后 | ~3-8 MB |

---

## 不做

- 不自动上传云端（隐私优先）
- 不做多标签页实时同步（Streamlit 单会话天然隔离）
- 不在 auto_save 里存图片 base64（体积爆炸）

---

## 预估工作量

| 步骤 | 文件 | 工作量 |
|------|------|--------|
| 创建 `auto_save.py` 核心模块 | 新文件 | 小 |
| 在 `session_manager.py` 加 key | 修改 | 极小 |
| `main()` 加恢复检测 | app.py | 小 |
| 侧边栏加"手动保存"按钮 | app.py | 小 |
| 关键操作后钩子 | app.py | 中 |
| 定时保存逻辑 | app.py | 小 |
| 清理策略 | auto_save.py | 小 |

总计 ~200 行代码，2 新文件 + 2 现文件。

---

> 创建日期：2026-05-29
