# Operations (tested recipes)

所有路径用绝对路径。`<SKILL PATH>` 替换为技能目录，`STATE` 替换为一个真实临时目录
（`tempfile.gettempdir()` 或会话目录），不要硬编码 `/tmp`。

## 0. 会话初始化

```js
// 同一会话内可复用合法的 space id；跨 ego-browser 调用时 space 可能过期。
const task = await taskSpace(<SPACE ID>);
const page = task.page("p1");
// 无人值守的批量任务：在同一份 nodejs 脚本内创建 taskSpace("qwen batch " + Date.now())，
// 完成上传+等待+导出后再退出，不依赖跨进程复用 space。
```

**task space 会过期（实测）**：两次独立的 `ego-browser nodejs` 调用之间，命名 task space 可能返回 `task space not found`。长期批处理用一次性的完整脚本，把 space 创建、上传、等待、导出放在同一次调用里；脚本开头 `goto` audioread 重建页面状态。

```python
import sys
from pathlib import Path
sys.path.insert(0, "<SKILL PATH>/scripts")
import qianwen_state as q

budget = q.Budget()
state = Path("<STATE>")
```

- 写入动作包在 `with q.SingleFlight(state / "qianwen.lock"):` 里。
- 每次会话先 `budget.take("upload"/"open"/"export"/"delete")`；超预算就停。

## 1. 探测 + 分类

```js
const { PROBE } = await import("<SKILL PATH>/scripts/probe.js");
const fs = await import("node:fs/promises");
const dom = await page.evaluate(PROBE);
await fs.writeFile("<STATE>/probe.json", JSON.stringify(dom, null, 1));
console.log(JSON.stringify({ url: dom.url, page: dom.page, rows: dom.rows.length,
  login: dom.login, detail: dom.detail.present, tab: dom.detail.active_tab }));
```

```python
import json
dom = json.load(open("<STATE>/probe.json"))
print(q.classify(dom=dom).as_dict())
for r in q.list_records(dom):
    print(r["state"], r["duration"], r["time"], r["title"])
```

先分类，再动作。`S_UNKNOWN` / probe 缺键时截图并停。

## 2. 列出记录并判断是否完成

```python
rows = q.list_records(dom)
ready = [r for r in rows if r["state"] == "ready"]
in_progress = [r for r in rows if r["state"] in {"uploading", "processing"}]
failed = [r for r in rows if r["state"] == "failed"]
print(len(rows), "records,", len(ready), "ready")
```

完成条件：行状态为空，且时长 > 0。`00:00` 不是完成。
列表顺序最新在前；全局进度看 `rows[0]`。

## 3. 上传并等待

### 3.0 目录输入：零碎录音先合并（推荐）

零碎录音默认合并，不逐条上传。`batch_folder.py` 接受一个目录，按文件名自然排序，给每段加同一个非词标记，并写出精确 mapping。

```bash
python3 <SKILL PATH>/scripts/batch_folder.py "/path/to/folder" \
  --out-dir /tmp/qwen-batch --max-minutes 60
```

- 默认只收目录顶层；`--recursive` 递归。
- 支持音频/视频；视频只取音轨。
- 每段：`静音 -> 非词标记 -> 静音 -> 原音 -> 静音`。
- 输出 `batch-01/batch-01.m4a`、`mapping.json`、`mapping.csv`、`batch.md`、`manifest.json`；总览 `batches.json`。
- 先核对 `batches.json` 的 `minutes`、`mapping_last_end`、`warnings`；一次只上传一个批次。
- 标记默认 `哔啵`，可用 `--marker` 改。标记只负责可听/可搜，精确边界以 `mapping.json` 为准。
- 需要手工兜底时再走 ffmpeg：抽音轨 → 统一采样率 → concat → 核对时长。不要用不同编码直接 `-c copy`。

千问导出 `原文.md` 后，用 mapping 拆回源文件：

```bash
python3 <SKILL PATH>/scripts/split_transcript.py \
  --mapping /tmp/qwen-batch/batch-01/mapping.json \
  --transcript "/path/to/原文.md" \
  --out-dir /tmp/qwen-batch/batch-01/transcripts
```

`split-report.json` 的 `uncovered` 必须为空；`low_coverage` 和 `shared_blocks` 要人工看，短片段共享一段原文是正常的。

### 3.1 门禁

```python
facts = q.check_upload_gate("<ABS FILE>", user_authorized=True)
print(facts)  # kind/ext/size
```

批量：逐个文件调用，传 `batch_count=n, batch_confirmed=True`；未确认时 gate 会拒绝。先列出文件并得到用户确认。

### 3.2 选文件 + 选项 + 确认（点一次）

```js
await page.setInputFiles('input[type=file]', ["<ABS FILE>"]);
await page.waitForFunction(() => /文件数量：\s*\d+\s*\/\s*50/.test(document.body.innerText),
  undefined, { timeout: 15000, polling: 200 });
```

- 语言/翻译/发言人是页面上的文字按钮；默认值会保留上次选择，按用户要求点击。
- 确认前截图给用户看（批量必做；单文件在用户明确要求时可直接继续）。

```js
const shot = await page.screenshot({ path: "<STATE>/upload_ready.png" });
console.log({ shot });
// 确认按钮：真实鼠标点击
const pos = await page.evaluate(() => {
  const b = [...document.querySelectorAll("button")]
    .find(x => (x.innerText || "").replace(/\s/g, "") === "确认");
  const r = b.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), disabled: b.disabled };
});
if (pos.disabled) throw new Error("confirm disabled");
await page.mouse.click(pos.x, pos.y, { label: "confirm transcription" });
```

### 3.3 等待上传/解析完成

```js
const titlePrefix = "<标题前缀>";
await page.waitForFunction((prefix) => {
  const rows = [...document.querySelectorAll(".row-box-line")];
  const row = rows.find((r) => (r.innerText || "").includes(prefix));
  if (!row) return false;
  const t = row.innerText || "";
  const busy = /上传中|解析中|转写中|处理中|生成中|排队中|等待中/.test(t);
  const duration = /\d{1,3}:\d{2}(?::\d{2})?/.test(t);
  return !busy && duration;
}, titlePrefix, { timeout: 30 * 60 * 1000, polling: 2000 });
```

- 状态链：`上传中` → `上传中 N%` → `解析中` → 空（完成）。
- 长文件可能超过 30 分钟；超时就重新探测并报告，不要重复点确认。
- 完成后再跑第 1 步探测，确认 `state == S5_LIST_READY`。

## 4. 打开记录 + 读内容

```js
// 用标题定位数据行，点标题进入详情
await page.evaluate((prefix) => {
  const row = [...document.querySelectorAll(".row-box-line")]
    .find((r) => (r.innerText || "").includes(prefix));
  row?.querySelector(".titleContent")?.click();
}, titlePrefix);
await page.waitForFunction(() => /efficiency\/doc\/transcripts\//.test(location.href),
  undefined, { timeout: 20000 });
```

### 4.1 导读

- 默认 tab 就是导读。
- `probe.detail.guide_text` 已包含 关键词 / 全文摘要 / 章节速览 / 发言总结 / 问答 / 待办 的文本（上限 5000 字符）。
- 读的顺序：关键词 → 摘要 → 章节速览时间点。

### 4.2 脑图

```js
await page.evaluate(() => {
  const tab = [...document.querySelectorAll("*")]
    .find((e) => (e.innerText || "").trim() === "脑图" && e.getBoundingClientRect().y < 140);
  tab?.click();
});
await page.waitForTimeout(1500);
const shot = await page.screenshot({ path: "<STATE>/mindmap.png" });
```

要文字大纲时导出 `.md`（见第 6 节），不要从 SVG 猜结构。

### 4.3 原文 + 搜索

`probe.detail.paragraphs` 是 `{speaker, time, text}` 的数组（上限 300 段）。

```js
// 点工具栏搜索图标（#tongyi-search-line）
const icon = await page.evaluate(() => {
  const el = [...document.querySelectorAll(".anticon")]
    .find(e => (e.innerHTML || "").includes("#tongyi-search-line"));
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
await page.mouse.click(icon.x, icon.y, { label: "open transcript search" });
await page.waitForTimeout(600);
// 输入框 placeholder = 输入内容回车进行搜索；键盘输入后回车
await page.keyboard.type("<QUERY>", { delay: 80 });
await page.keyboard.press("Enter");
```

读页面上的 `1/N` 计数；不要用 JS 改 input.value（React 不认）。

## 4.5 批量上传 + 等待 + 逐条导出原文（helper）

当有多份音频/视频要连续转写并导出 `原文.md` 时，用 helper 而不是临时拼多段脚本：

```bash
python3 <SKILL PATH>/scripts/batch_upload_export.py \
  --manifest /abs/batches.json \
  --out-dir /abs/exports/run-name
```

或用 `--item "标题=/abs/file.m4a"` 重复指定。manifest 是 `[{"title":..., "file":...}]`（或 `{"items":[...]}`）。

- 输出：`<out>/<title>/原文.md`，以及 `<out>/qwen-batch-report.json`。
- **默认每批 10 个文件**（`--chunk-size 1..10`）。千问页面只显示最近 10 条记录；一批超过 10 条时，最早上传的记录会从列表消失，无法再从页面打开导出。隐藏记录即使仍在云端，也看不到、点不到；只能重新上传或保留已有详情 URL。
- **导出成功按文件出现判断**：浏览器下载完成会在 `~/Downloads` 出现新的 `标题_原文.md`（重名时可能是 `标题_原文 (1).md`）；helper 比较导出前后的 mtime/文件名，等待文件出现并落盘后再移动到输出目录。不要只等「导出成功」toast——实测 toast 有时不出现，文件已经落盘。
- **就绪要等导读/原文真正生成**：列表行有 `时长>0` 甚至导出按钮可用，都不保证导读/原文已完成（实测刚解析完时导出会静默不落盘）。helper 打开详情后等待页面出现 `全文概要`/`章节速览` 且不再含 `关键词处理中/回顾处理中/生成中/解析中`，再等「导出」按钮未 disabled 才点击导出。
- **幂等**：目标 `<out>/<title>/原文.md` 已存在且非空时跳过导出。
- **失败的标题会留在 report**：`status` 为 `failed` / `error`；不要默默当成功，后续用新标题重试或单独处理。
- 文件名/标题不要重复；同标题会在列表产生多行，导出时按最新非失败行处理，旧失败行可能残留。

## 5. 导出 导读/脑图/原文 三份 md

前提：在详情页。

2026-12-14 实测补充：

- **先勾选，再设格式**。未勾选的项目（导读、脑图、原文）没有可用的 `PanelBodyCompo__SelectSingle` 下拉；顺序是：取消 `PPT / 音视频 / 笔记` → 勾选 `导读 / 脑图` → 逐项设 `.md`。
- **浮层比视口宽**（实测 1088 px，视口 1028 px）。顶部「导出」按钮和 `PanelBodyCompo__SelectSingle` 的中心可能超出右边界；先 `scrollIntoView({block:"center"})`，坐标夹到 `innerWidth - 4` 内，或直接点按钮可视的左缘。
- **选项匹配**：格式选项在 `.ant-select-dropdown` 里，选项节点可能带子元素。按 `x.textContent.trim() === ".md"` 找，取最后一个匹配；不要要求 `childElementCount === 0`。
- 每设一项都回读 `PanelBodyCompo__SelectSingle.innerText` 验证；下拉没打开就重读坐标再点一次，失败不要按 Escape（会关掉整个浮层，设置全部丢失）。
- 勾选/取消任何一项后，浮层会重排，之前缓存的按钮坐标全部失效；每次点击前重新取坐标。

```js
// 1) 打开导出浮层（真实点击顶部「导出」）
const ex = await page.evaluate(() => {
  const b = [...document.querySelectorAll("button")].find(x => (x.innerText || "").trim() === "导出");
  const r = b.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
await page.mouse.click(ex.x, ex.y, { label: "open export" });
await page.waitForTimeout(800);
```

```js
// 2) 勾选/取消：必须真实鼠标点击 [role=checkbox]
async function toggleItem(page, title, want) {
  const p = await page.evaluate((t) => {
    const it = [...document.querySelectorAll(".PanelBodyCompo__Item")]
      .find(i => i.querySelector(".PanelBodyCompo__Title")?.innerText.trim() === t);
    const cb = it?.querySelector("[role=checkbox]");
    if (!cb) return null;
    const r = cb.getBoundingClientRect();
    return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2),
             checked: cb.getAttribute("aria-checked") === "true" };
  }, title);
  if (!p) throw new Error("export item missing: " + title);
  if (p.checked === want) return;
  await page.mouse.click(p.x, p.y, { label: "toggle " + title });
  await page.waitForTimeout(300);
}

await toggleItem(page, "原文", false);
await toggleItem(page, "导读", true);
await toggleItem(page, "脑图", true);
```

```js
// 3) 设格式：点开 select，再点 .md 选项；最后回读验证
async function setFormat(page, title, ext) {
  const s = await page.evaluate((t) => {
    const it = [...document.querySelectorAll(".PanelBodyCompo__Item")]
      .find(i => i.querySelector(".PanelBodyCompo__Title")?.innerText.trim() === t);
    const sel = it?.querySelector(".PanelBodyCompo__SelectSingle");
    if (!sel) return null;
    const r = sel.getBoundingClientRect();
    return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2),
             current: sel.innerText.trim().split("\n")[0] };
  }, title);
  if (!s) throw new Error("format select missing: " + title);
  if (s.current === ext) return;
  await page.mouse.click(s.x, s.y, { label: "open " + title + " format" });
  await page.waitForTimeout(500);
  const o = await page.evaluate((e) => {
    const d = [...document.querySelectorAll(".ant-select-dropdown")]
      .find(x => getComputedStyle(x).display !== "none");
    if (!d) return null;
    const opt = [...d.querySelectorAll("*")]
      .find(x => x.childElementCount === 0 && (x.innerText || "").trim() === e);
    if (!opt) return null;
    const r = opt.getBoundingClientRect();
    return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
  }, ext);
  if (!o) throw new Error("format option missing: " + ext);
  await page.mouse.click(o.x, o.y, { label: "choose " + ext });
  await page.waitForTimeout(400);
  const now = await page.evaluate((t) => {
    const it = [...document.querySelectorAll(".PanelBodyCompo__Item")]
      .find(i => i.querySelector(".PanelBodyCompo__Title")?.innerText.trim() === t);
    return it?.querySelector(".PanelBodyCompo__SelectSingle")?.innerText.trim().split("\n")[0];
  }, title);
  if (now !== ext) throw new Error(`${title} format not applied: ${now}`);
}

await setFormat(page, "导读", ".md");
await setFormat(page, "脑图", ".md");
await setFormat(page, "原文", ".md");
```

```js
// 4) Python 侧校验选择
// q.check_export(dom["export_panel"]["items"])

// 5) 点浮层里的「导出」，等 toast
const go = await page.evaluate(() => {
  const pop = [...document.querySelectorAll(".ant-popover")]
    .find(p => (p.innerText || "").includes("文档格式"));
  const b = [...pop.querySelectorAll("button")].find(x => (x.innerText || "").trim() === "导出");
  const r = b.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
await page.mouse.click(go.x, go.y, { label: "export md bundle" });
await page.waitForFunction(() => document.body.innerText.includes("导出成功"),
  undefined, { timeout: 60000, polling: 500 });
```

> 实测 2026-12-14：同一浮层勾选 `原文 + 导读 + 脑图` 后点一次导出，实际只落盘 `原文.md` 和 `导读.md`；`脑图` 需要重新打开浮层、只勾 `脑图`、再导出一次。下载文件在点击后 5–15 秒才出现，先等再判断失败。

> 实测 2026-12-15：点导出后「导出成功」toast 可能不出现，但文件已经出现在 `~/Downloads`。等待时优先轮询文件系统的新文件/更新时间（并确认大小 >0），不要仅凭 toast 判断成功或超时重试。

导出完成后，把三个 md 移进技能目录，作为自包含结果缓存：

```python
import shutil
from pathlib import Path

dl = Path.home() / "Downloads"
dest = q.export_dir("<SKILL PATH>", title, "2026-11-26")   # exports/2026-11-26_<标题>/
dest.mkdir(parents=True, exist_ok=True)
mapping = {"_导读.md": "导读.md", "_思维导图.md": "思维导图.md", "_原文.md": "原文.md"}
for suffix, name in mapping.items():
    src = dl / f"{title}{suffix}"
    if not src.exists():
        src = max(dl.glob(f"*{suffix}"), key=lambda p: p.stat().st_mtime)
    shutil.move(str(src), str(dest / name))
q.write_export_meta(dest, title=title, record_time=when, record_id=record_id)
```

- 只保留三份 md + `meta.json`；确认能打开后，删除同标题的 docx/xmind/mp3/mp4，以及被 ` (1)`、` (2)` 挤出来的旧副本：

```python
for p in dl.glob(f"{title}*"):
    if p.suffix.lower() in {".docx", ".xmind", ".pdf", ".mp3", ".mp4"}:
        p.unlink()
```
- `exports/` 默认被 `.gitignore` 忽略；同步到共用仓库前先检查隐私和远端权限。
- 如果 Chromium 弹出「允许下载多个文件」，ego 会抛权限提示：handOff，用户允许后再继续。
- 文件名会带 ` (1)` 后缀当重名；按时间取最新。

## 6. 重命名（列表行内）

```js
// 悬停数据行，点铅笔（#tongyi-edit-line）
const p = await page.evaluate(() => {
  const row = [...document.querySelectorAll(".row-box-line")]
    .find(r => r.querySelector(".titleContent"));
  const t = row.querySelector(".titleContent").getBoundingClientRect();
  return { x: Math.round(t.x + 20), y: Math.round(t.y + 10) };
});
await page.mouse.move(p.x, p.y, { label: "hover record row" });
await page.waitForTimeout(500);
const pen = await page.evaluate(() => {
  const row = [...document.querySelectorAll(".row-box-line")]
    .find(r => r.querySelector(".titleContent"));
  const ic = [...row.querySelectorAll(".anticon")]
    .find(i => i.querySelector("use")?.getAttribute("xlink:href") === "#tongyi-edit-line");
  const r = ic.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), w: r.width };
});
if (pen.w === 0) throw new Error("pencil not visible");
await page.mouse.click(pen.x, pen.y, { label: "rename record" });
await page.waitForTimeout(500);
await page.fill("textarea.cardTitleTextArea", "<NEW TITLE>");
await page.keyboard.press("Enter");
await page.waitForFunction(() => document.body.innerText.includes("标题修改成功"),
  undefined, { timeout: 10000 });
```

Python 侧先过 `q.check_rename_gate(current, new)`；如果是删除/改名，写一次性收据更稳。

## 7. 收藏

```js
// 悬停行后点星标（#tongyi-star-line / #tongyi-star-fill）
```

验证：toast「收藏成功」或「取消收藏成功」，图标 use 从 `star-line` 变 `star-fill`（或反向）。

## 8. 笔记（自动保存）

```js
// 切到笔记 tab
await page.evaluate(() => {
  const tab = [...document.querySelectorAll("*")]
    .find(e => (e.innerText || "").trim() === "笔记" && e.getBoundingClientRect().y < 140);
  tab?.click();
});
await page.waitForTimeout(800);
// 点编辑区（右侧）
const ed = await page.evaluate(() => {
  const el = document.querySelector(".note-editor-content");
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + Math.min(300, r.width / 2)), y: Math.round(r.y + 80) };
});
await page.mouse.click(ed.x, ed.y, { label: "focus notes editor" });
await page.keyboard.paste("<NOTE TEXT>");
await page.waitForFunction(() => /已保存于\s*\d{1,2}:\d{2}:\d{2}/.test(document.body.innerText),
  undefined, { timeout: 15000, polling: 500 });
```

- 编辑器是 Cangjie（shadow DOM），不要找 `[contenteditable=true]`。
- 刷新详情页后切回笔记，确认文本仍在。

## 9. 删除（必须过门禁）

### 9.1 列出并确认

```python
title = "11月26日 企业申报项目与资金需求汇总"
when = "11/26 16:06"
modal = "确定删除本记录吗？\n删除后将无法恢复\n再考虑下\n确定删除"
token = q.check_delete_gate(title, when, "<USER CONFIRMATION TEXT>",
                            modal_text=modal, confirmed_after_listing=True)
q.write_receipt("<STATE>/delete.json", action="delete", record=title + when)
```

用户确认文本必须包含「删除/删掉/移除」和记录的完整标题（或标题前 4 字 + 创建时间），且不含
「不要/别删/取消/吗/？」等否定或疑问。`modal_text` 用已知的弹窗文案；9.2 的 JS 会再核对实时文案。

### 9.2 打开菜单 → 弹窗 → 消费收据 → 点一次

```js
const fs = await import("node:fs/promises");
const crypto = await import("node:crypto");
const RECEIPT = "<STATE>/delete.json";
const title = "<TITLE>", when = "<TIME>";
const record = title + when;

// 打开行菜单（DOM 派发对 trigger 有效）
await page.evaluate((prefix) => {
  const row = [...document.querySelectorAll(".row-box-line")]
    .find(r => (r.innerText || "").includes(prefix));
  row?.querySelector(".optionIcon")?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
}, title.slice(0, 6));
await page.waitForTimeout(600);

// 点「删除」（菜单项要真实点击）
const del = await page.evaluate(() => {
  const it = [...document.querySelectorAll(".ant-dropdown-menu-item")]
    .find(i => (i.innerText || "").trim() === "删除");
  const r = it.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
await page.mouse.click(del.x, del.y, { label: "open delete confirm" });
await page.waitForTimeout(800);

// 截图 + 校验弹窗文案
const modal = await page.evaluate(() => {
  const m = [...document.querySelectorAll(".ant-modal-root")]
    .find(x => (x.innerText || "").includes("确定删除本记录吗"));
  return m ? m.innerText : "";
});
const shot = await page.screenshot({ path: "<STATE>/delete_confirm.png" });
if (!modal.includes("删除后将无法恢复")) throw new Error("unexpected delete modal");

// 消费一次性收据（JS 侧再校验 token）
const token = crypto.createHash("sha256").update(`delete\n${record}`).digest("hex").slice(0, 16);
const receipt = JSON.parse(await fs.readFile(RECEIPT, "utf8"));
if (receipt.used || receipt.action !== "delete" || receipt.record !== record || receipt.token !== token) {
  throw new Error("delete receipt invalid");
}
if (Date.now() / 1000 - Number(receipt.ts || 0) > 600) {
  throw new Error("delete receipt expired");
}
receipt.used = true;
await fs.writeFile(RECEIPT, JSON.stringify(receipt));

// 只点一次「确定删除」
const ok = await page.evaluate(() => {
  const b = [...document.querySelectorAll(".ant-modal button")]
    .find(x => (x.innerText || "").trim() === "确定删除");
  const r = b.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
await page.mouse.click(ok.x, ok.y, { label: "confirm delete once" });

// 验证 toast 和行消失
await page.waitForFunction(() => document.body.innerText.includes("记录删除成功"),
  undefined, { timeout: 15000, polling: 500 });
await page.waitForTimeout(800);
const still = await page.evaluate((prefix) => [...document.querySelectorAll(".row-box-line")]
  .some(r => (r.innerText || "").includes(prefix)), title.slice(0, 6));
if (still) throw new Error("row still present after delete toast; do not retry");
```

结果未知（toast 未出现、行还在、页面跳错）→ 停止，重新探测并问用户；**不重试**。

### 9.3 列表清理（导出后）

- 本地结果放在 `<SKILL PATH>/exports/<日期>_<标题>/`（三份 md + meta.json）；云端列表只当工作队列。
- 一次只清理一条，先列出标题+时间。用户逐条确认后回复「清理吧」时：

```python
token = q.check_delete_gate(title, when, "清理吧", modal_text=modal,
                            confirmed_after_listing=True, record_listed=True)
q.write_receipt("<STATE>/delete.json", action="delete", record=title + when)
```

- 回复里出现「全部/所有/这些」→ 拒绝单条门禁，改为逐条列出并逐条确认。
- 不要清理没导出、没核对过的记录；不要用列表清理代替本地归档。

## 10. 交接

```js
try {
  // 动作
} catch (e) {
  const s = String(e);
  if (/permission prompt|user now controls|user control/i.test(s)) {
    await task.handOff();
    console.log("HANDOFF", s);
  } else {
    throw e;
  }
}
```

用户确认后：`const task = await takeOverTaskSpace(<SPACE ID>);`，adopt 当前 tab 再继续。

## 11. 结束

- 默认 `await task.finish({ keep: [] })`。
- 只有用户要求保留结果页时才 `keep: ["p1"]`。
- 清理临时截图/收据；不要把用户录音或转写正文写进技能目录。
