---
name: qianwen-audioread-web-state
description: 用 ego-browser 操作千问「音视频速读」(qianwen.com/discover/audioread) 的状态机：识别登录墙、上传/解析进度、记录列表、详情页、导出、重命名、删除等状态并选择下一步。当用户要处理该网站支持的音频或视频文件、把语音转成文字、转写会议录音、生成会议纪要或会议总结、查看/导出历史转写记录时使用；也支持输入一个目录，把零碎录音合并成长批次再转写。
---

# 千问音视频速读 State Machine

目标：把本地音视频交给千问转写，并在不误删、不重复上传、不误点的前提下读取或导出结果。

`<SKILL PATH>` 表示本技能目录；执行命令前替换为实际绝对路径。

## 范围

**做**：上传 1–50 个音视频；等待上传/解析；列出记录并判断是否转写完成；打开详情读导读/脑图/原文；搜索原文；导出 导读/脑图/原文 的 md；重命名；收藏；写笔记；按门禁删除记录。

**不做**：自动登录/验证码；空间（`/creations/`）的批量管理；直接调后端 API；修改原始媒体文件（批量预处理只生成新文件）；计费或额度管理。

## 输入建议

- **视频只按音频处理**：千问会先把视频转成音频再转写，画面内容不参与总结。需要看 PPT/屏幕时，另外截帧或导出画面，不要指望转写结果覆盖视觉信息。
- **优先单个长音频**：最适合 1 小时左右的连续录音（会议、访谈、课程）。
- **零碎录音直接给目录**：默认合并，不逐条上传。`scripts/batch_folder.py <目录> --out-dir <输出>` 会按文件名自然排序，每段前加同一个非词标记（默认 `哔啵`），自动切成 40–60 分钟批次，并写出精确 `mapping.json`。上传一个批次后，用 `scripts/split_transcript.py` 把千问原文拆回每个源文件。
- **为什么用非词标记**：标题播报在零碎片段里可能比内容还长；固定标记只负责“分段可听、可搜”，精确边界以 `mapping.json` 为准，不依赖 ASR 是否把标记写对。
- **合并后核对**：`batches.json` 里的总时长、`mapping_last_end` 与音频实际时长；超过 500MB（音频）/6GB（视频）先压缩或分更多批。

## 核心规则

1. **真实浏览器**：用用户已登录的 ego-browser，不改 UA、不注入指纹。
2. **单飞**：一个 Page、一个动作；写入前用 `SingleFlight` 加锁。
3. **登录墙即停**：出现 passport iframe 或「登录解锁完整功能」→ `task.handOff()`，请用户登录；不填手机号/验证码。
4. **上传只处理用户给的文件**：先过 `check_upload_gate`；批量上传要单独确认；正在上传时不再点「确认」。
5. **删除必须过门禁**：先列出标题+时间并得到用户明确确认，再核对界面弹窗文案，只点一次「确定删除」；结果未知不重试。
6. **不走 API**：直接 `page.fetch` 调 `api.qianwen.com` 会返回 `NOT_LOGIN`；状态以 DOM 为准。
7. **轮询状态，不靠固定睡眠**：用 `waitForFunction` / 定时读 DOM；只对渲染条件做固定等待。导出完成以文件系统出现新文件为准，不要只等 toast。跨独立 `ego-browser nodejs` 调用不要依赖复用 task space（会过期）；批处理在同一个完整脚本里创建 space 并完成上传、等待、导出。
8. **预算**：每次会话 ≤3 次上传、≤10 次打开、≤5 次导出、≤3 次删除、≤30 分钟；超了就停。
9. **浏览器权限提示**（如「允许下载多个文件」）→ 交给用户处理，不绕过。
10. **列表是工作队列，不是档案库**：导出并核对 `<SKILL PATH>/exports/<日期>_<标题>/` 里的三份 md 后，按删除门禁清理云端记录；这个导出目录才是结果缓存。不要清理尚未导出或用户没确认的记录。注意页面只显示最近 10 条记录（`最近记录 +N` 只是计数，不能展开）；批量上传每批不超过 10 条，否则旧记录会从列表消失。
11. **零碎录音默认合并**：输入是一个目录时，先走 `scripts/batch_folder.py`；不要逐条上传短文件，除非用户明确要求每条独立记录。合并段之间用固定非词标记，逐文件边界以 mapping 为准。

## 快速开始

```js
// 先复用本任务的 task space；首次任务用 taskSpace("qianwen audioread") 并记下 spaceId
const task = await taskSpace(<SPACE ID>);
const page = task.page("p1");
const { PROBE } = await import("<SKILL PATH>/scripts/probe.js");
const fs = await import("node:fs/promises");
const dom = await page.evaluate(PROBE);
await fs.writeFile("/absolute/state_dir/probe.json", JSON.stringify(dom));
console.log(JSON.stringify({ url: dom.url, page: dom.page, rows: dom.rows.length }));
```

```python
import json, sys
sys.path.insert(0, "<SKILL PATH>/scripts")
import qianwen_state as q

dom = json.load(open("/absolute/state_dir/probe.json"))
result = q.classify(dom=dom)
print(result.as_dict())
print(q.list_records(dom))
```

状态名只来自 `qianwen_state.py`，不要在文档或脚本里另造编号。

## 状态表（简表）

| State | 主要信号 | 下一步 |
|---|---|---|
| S0_LOGIN_REQUIRED | passport iframe / 登录弹窗 | handOff，等用户登录 |
| S1_ENTRY_IDLE | audioread 页，无选中文件、无进行中任务 | 上传（用户给文件）或读列表 |
| S2_FILE_SELECTED | 文件数量 n/50，「确认」可用 | 设语言/翻译/发言人，截图后点一次确认 |
| S3_UPLOADING | 最新行状态「上传中 / 上传中 N%」 | 轮询，等待，不重复点确认 |
| S4_PROCESSING | 最新行「解析中/转写中/处理中/生成中」 | 轮询，等待；先不要打开 |
| S5_LIST_READY | 最新行无状态且时长>0 | 打开/导出；失败信号见 rows |
| S6_PROCESS_FAILED | 最新行失败且没有可读记录 | 记录失败文案并停，不盲目重试 |
| S7_ROW_MENU | 行菜单「导出/删除」 | 导出，或走删除门禁 |
| S8_RENAME_INLINE | `textarea.cardTitleTextArea` | 填新标题，Enter，验证 toast |
| S9_EXPORT_PANEL | 导出浮层含「文档格式」 | 勾选项目、设格式、点一次导出 |
| S10_DELETE_CONFIRM | 「确定删除本记录吗？删除后将无法恢复」 | 门禁通过才点「确定删除」，否则「再考虑下」 |
| S11_DETAIL | 详情页，非编辑/搜索 | 按激活的 tab 读导读/原文，或导出 |
| S12_DETAIL_EDIT | 可见「请输入发言人」输入框 | 改标题/发言人，点保存图标，验证 |
| S13_DETAIL_SEARCH | 搜索框「输入内容回车进行搜索」 | 输入并回车，读 1/N，取消关闭 |
| S14_DETAIL_NOTES | 笔记 tab | 点编辑区、粘贴，等「已保存于」 |
| S15_DETAIL_MINDMAP | 脑图 tab | 读图或导出 .md |
| S16_EXPORTING | toast「…导出中…」 | 等「导出成功」；有权限提示就 handOff |
| S17_WORKSPACE | `/creations/` | 越界：返回 audioread 页 |
| S_UNKNOWN | 以上都不匹配 | 截图并停，不写入 |

完整信号、优先级和边界见 `references/states.md`。

## 主要流程

### 批量上传 + 导出 helper

需要连续处理多个音频并逐条导出 `原文.md` 时：

```bash
python3 <SKILL PATH>/scripts/batch_upload_export.py \
  --manifest /abs/batches.json \
  --out-dir /abs/exports/run-name
```

- manifest：`[{"title": "...", "file": "/abs/a.m4a"}]`；也可重复 `--item "标题=/abs/file"`。
- 每批最多 10 个文件（`--chunk-size` 默认 10），因为页面只显示最近 10 条记录。
- 输出 `<out>/<title>/原文.md` 与 `<out>/qwen-batch-report.json`；导出成功按 `~/Downloads` 出现新文件判断，不只看 toast。
- 详情和参数见 `references/operations.md` 第 4.5 节。

### 0. 目录批处理（零碎录音默认）

```bash
python3 <SKILL PATH>/scripts/batch_folder.py "/path/to/folder" \
  --out-dir /tmp/qwen-batch --max-minutes 60
```

- 默认只收目录顶层；要递归加 `--recursive`。
- 要保留完整标题/`aweme_id` 时加 `--manifest items.json`；`file` 可相对输入目录。默认枚举时标题只取文件名 stem。
- 支持音频和视频；视频只取音轨。
- 每段结构：短静音 → 非词标记 → 短静音 → 原音 → 短静音。
- 输出：`batch-01/batch-01.m4a`、`mapping.json`、`mapping.csv`、`batch.md`、`manifest.json`；总览 `batches.json`。
- 先看 `batches.json` 的 `minutes` 和 `warnings`；上传一个批次，不要一次上传多个批次。
- 千问导出 `原文.md` 后：

```bash
python3 <SKILL PATH>/scripts/split_transcript.py \
  --mapping /tmp/qwen-batch/batch-01/mapping.json \
  --transcript "/path/to/原文.md" \
  --out-dir /tmp/qwen-batch/batch-01/transcripts
```

- `split-report.json` 会标出 `uncovered`、`low_coverage`、`shared_blocks`；短片段共享同一段是正常的，不能静默当作每段都有独立原文。

### 1. 上传并等待转写

```python
facts = q.check_upload_gate(path, user_authorized=True)  # 校验存在/扩展名/大小/单飞
# 选择文件 -> 选择语言/翻译/发言人 -> 截图给用户看 -> 点一次「确认」
```

- 提交后 toast：「任务添加成功，请在「我的记录」查看进展」。
- 状态链：`上传中` → `上传中 N%` → `解析中` → 空（完成，时长/大小出现）。
- 用 `waitForFunction` 等待最新行离开 `上传中|解析中|转写中|处理中`；完成条件是状态为空且时长>0。
- 长文件可等更久；不要重复点确认，不要并行上传。

### 2. 列出记录并判断完成

```python
rows = q.list_records(dom)
ready = [r for r in rows if r["state"] == "ready"]
```

- 列表字段：标题、导读关键词、类型、时长、大小、创建时间。
- 没有「已完成」列；**状态为空且时长>0** 才是完成。
- 最新的失败行不会挡住旧记录的阅读，但不要重试同一个文件。

### 3. 阅读顺序（推荐）

1. 导读：关键词 → 全文摘要 → 章节速览（时间点+标题+摘要）。
2. 脑图：看分支结构，决定读哪几段。
3. 原文：按章节时间戳定位段落（每段有发言人+时间）。
4. 需要时再看 发言总结 / 问答 / 待办事项。

短音频（如 11 秒）的导读会显示「抱歉，全文内容太短了，无总结内容哦」；这不是转写失败，直接读原文。

### 4. 导出三份 md（推荐组合）

在详情页点「导出」，取消默认的「原文 docx」，勾选：

| 项目 | 格式 | 用途 |
|---|---|---|
| 导读 | `.md` | 关键词、摘要、章节、发言总结、问答、待办 |
| 脑图 | `.md` | 嵌套大纲（根标题 + 加粗分支） |
| 原文 | `.md` | 发言人 + 时间戳 + 全文 |

```python
items = q.check_export([{"title": "导读", "checked": True, "format": ".md"}, ...])
```

- 一次导出会生成三个文件：`<标题>_导读.md`、`<标题>_思维导图.md`、`<标题>_原文.md`。
- 导出后等 toast「导出成功」，核对 Downloads 或下载事件，然后**移动到技能内**：

```python
dest = q.export_dir("<SKILL PATH>", title, "2026-11-26")   # exports/2026-11-26_<标题>/
dest.mkdir(parents=True, exist_ok=True)
paths = q.export_paths(dest)   # 导读.md / 思维导图.md / 原文.md
q.write_export_meta(dest, title=title, record_time=when, record_id=record_id)
```

- 只保留三份 md + `meta.json`；docx/pdf/xmind/mp3/mp4 核对后可删。
- `exports/` 默认被 `.gitignore` 忽略，避免个人会议内容误推；要随技能同步时先检查远端权限。
- 如果浏览器弹出「允许下载多个文件」，handOff 给用户点允许。

### 5. 重命名 / 收藏 / 笔记

- 重命名：列表行铅笔（或编辑态的标题输入框）→ 填新标题 → Enter → 验证 toast「标题修改成功」。
- 收藏：行/详情页星标 → toast「收藏成功，请在我的收藏中查看」；再点取消。
- 笔记：笔记 tab 是 Cangjie 富文本（shadow DOM）。点编辑区、`keyboard.paste`，等页脚出现「已保存于 HH:MM:SS」；刷新后核对。

### 6. 删除（破坏性）

```python
token = q.check_delete_gate(title, time, user_text,
                            modal_text=modal_text, confirmed_after_listing=True)
q.write_receipt("/absolute/state_dir/delete.json", action="delete", record=title + time)
```

用户确认文本最好带上记录标题或创建时间（例如「删除 qv_test3 12/10 18:19」）。已经逐条列出记录后，用户只回「清理吧/确认删除」时，传 `record_listed=True`；「全部/所有/这些」不适用。

点击脚本里必须：

1. 点击前核对一次性收据：action/record/token 匹配、未用过、≤10 分钟；JS 侧消费后再点。
2. 截图确认弹窗文案是「确定删除本记录吗？删除后将无法恢复」。
3. 只点一次「确定删除」，等 toast「记录删除成功」，并验证该行消失。
4. 结果未知 → 不重试；重新探测列表并询问用户。

### 7. 列表清理（导出后）

1. 确认三份 md 已放进 `<SKILL PATH>/exports/<日期>_<标题>/`，并能打开核对。
2. 列出待清理记录的标题+时间；一次只删一条，不要用「全部清理」跳过列表。
3. 用户回复「清理吧」或「确认删除」时，调用门禁要带 `record_listed=True`；回复里出现「全部/所有/这些」时，要求用户逐条点名。
4. 删除成功后重新探测列表，确认该行消失；技能内 `exports/` 保留，云端记录不保留。

```python
token = q.check_delete_gate(title, time, user_text, modal_text=modal_text,
                            confirmed_after_listing=True, record_listed=True)
```

## 交接（handoff）

出现以下情况立即 `await task.handOff()` 并说明：

- 登录墙（passport iframe / 扫码 / 手机号）。
- 浏览器权限提示（多个文件下载、文件选择器）。
- 用户接管了 task space（ego 报 user control）。
- 状态 `S_UNKNOWN` 且截图仍无法判断。

## 已知限制

- 列表行 ready 不等于导读 ready；必须等导读文本出现（`guide_text` >800 且不含「关键词处理中/回顾处理中」），否则会导出空导读。
- 导出浮层里，未勾选的项目不出现可用的「文档格式」下拉；顺序是：先取消 PPT/音视频/笔记，再勾选 导读/脑图/原文，最后逐项把格式设成 `.md`。
- 导出浮层比视口宽（实测 1088 vs 视口 1028）；「导出」按钮和格式下拉的中心可能落在视口外。点之前先 `scrollIntoView({block:"center"})`，坐标夹到视口内，或点按钮可视的左缘。
- 格式下拉的选项渲染在 `.ant-select-dropdown` 内，选项节点可能带子元素；按 `textContent.trim()` 匹配 `.md`，不要要求 `childElementCount === 0`。
- 重复点导出会生成 `导读 (1).md`、`原文 (2).md` 和 docx/xmind 变体；每种后缀按 mtime 取最新，再把多余文件删掉。
- 真实失败状态（失败/错误）文案未在实测中触发；未知状态一律按「未完成」等待，不重试。
- 长文件的「转写中」阶段和导读生成时间未测量；以状态文案和关键词出现为准。
- `最近记录 +2` 跳到「空间」，不是更多记录；空间与 audioread 列表是两套数据。
- 行菜单「导出」未验证出稳定结果；导出统一走详情页「导出」。
- 「音视频」导出项没有格式选择（probe 的 format 为空），`check_export` 会拒绝；本轮不脚本化音视频导出。

## 文件

- `references/states.md`：完整状态表、优先级、边界与证据。
- `references/operations.md`：可复制脚本（探测、上传等待、读取、导出、重命名、删除、笔记）。
- `references/batch.md`：目录输入、非词标记、批次规划、mapping 与逐文件拆分。
- `scripts/qianwen_state.py`：分类器、门禁、收据、预算、单飞。
- `scripts/batch_folder.py`：目录输入 → 合并批次 + 标记 + mapping（零碎录音默认走这里）。
- `scripts/split_transcript.py`：按 mapping 把千问原文拆回每个源文件，输出覆盖报告。
- `scripts/probe.js`：DOM 探测（只采集事实）。
- `scripts/test_qianwen_state.py`：27 个回归测试。
- `scripts/test_batch_folder.py`：批处理/拆分回归测试。
- `fixtures/`：列表/详情/删除弹窗/导出面板样本。
- `exports/`：每条记录一个目录（导读/原文/思维导图 md + meta.json）；默认 git 忽略。

测试：

```bash
cd <SKILL PATH>/scripts
python3 test_qianwen_state.py
python3 test_batch_folder.py
```
