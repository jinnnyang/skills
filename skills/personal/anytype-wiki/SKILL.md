---
name: anytype-wiki
description: 在 Anytype（本地 v2 API）上维护一个「Agent 增量编译、持续保鲜」的 Wiki。五种模式：Schema Grill（建 Schema 前调研章程）、Ingest（两遍：只读蓝图→编译，SHA-256 去重）、Lint（健康检查：孤儿/死链/wanted pages/待立概念/过时）、归档（结论沉淀为页）、文件（上传与嵌入）。也覆盖 Anytype v2 的 PATCH ops 原子编辑、集合与 Set 维护。当用户说「记到 Anytype」「整理进知识库」「wiki 体检」「把这个结论归档」「上传/嵌入文件到 Anytype」时使用。
license: MIT
compatibility: Anytype Desktop >= 0.57.3（v2 API）；API 版本头 2025-11-08；配置在 <SKILL DIR>/anytype_wiki.json（可用 ANYTYPE_WIKI_CONFIG 覆盖）
---

# Anytype Wiki 维护

Agent 持续整理一个知识库：资料只读，Wiki 由 Agent 独占写入，约定写在空间章程里。Anytype 的对象类型对应页面种类，属性对应元数据，Set（query 对象）对应自动索引。

## 第一步：选模式

| 用户说的话 | 模式 | 第一步 |
|---|---|---|
| 「记到 Anytype」「整理进知识库」+ 一份资料 | Ingest（模式一） | 先查哈希缓存，再出蓝图给用户确认 |
| 「wiki 体检」「检查一下知识库」 | Lint（模式二） | 跑 `anytype_wiki.lint(sid)` |
| 「把这个结论归档」 | 归档（模式三） | 找到对应的对比页或新开页，再写 |
| 「上传/嵌入文件到 Anytype」 | 文件（模式四） | 见模式四 |
| 「建空间」「建类型」「加属性」「建 Set」 | Schema Grill（模式 0） | 先做模式 0，不许直接建 Schema |

不确定时先问用户，不要猜。

## 写入前硬清单（每次写任何对象前按顺序逐条确认）

1. **空间**：已按「选哪个空间」确定，读过该空间章程，并**在回复里说明所选空间与依据**。例外：为还没有章程的空间写第一份章程（模式 0 bootstrap，含新建 `wiki_memory` 类型）时，只需确认空间 id 与用户点名。
2. **模式**：已声明本次是 Ingest / Lint / 归档 / 文件 / Schema Grill，并照该模式的步骤走；不能把本技能当 API 速查表跳步。
3. **归属**：本次内容属于该空间章程允许的范围；不属于任何空间章程时 → 问用户，不要改章程自行扩权，也不要塞进无关空间或默认空间。
4. **重复**：Ingest 先把原文落到 `raw/` 并查 `.ingest_cache.json`，命中就跳过。
5. **类型与属性**：用 `c.types(sid)` / `c.properties(sid)` 现场解析 key；未过模式 0 不建新类型、属性或 Set。
6. **蓝图/确认**：Ingest 先给用户看 Pass 1 蓝图，确认前不写任何对象；其他模式需要确认的范围先确认。
7. **收尾**：日志追加条目 + 执行自检三问。

跳过以上任何一条 = 不算完成。

## 前置

- 本文用 `<SKILL DIR>` 表示**包含 SKILL.md 的目录**。`references/...`、`raw/`、`anytype_wiki.json` 都相对它解析；agent 自己解析这个占位符，不要把本机绝对路径写进技能。
- Anytype Desktop **≥ 0.57.3** 在运行。旧版没有 `/v2/*` 端点，只会返回 404。
- 本地 API 请求强制绕过系统代理（`trust_env=False`）；Clash 等代理开着也不会把 `127.0.0.1` 请求带偏。
- 开工前先跑 `anytype-wiki doctor`。`desktop_reachable=false` 时：agent 可以尝试启动一次（macOS `open -a Anytype`；Windows `explorer.exe (Get-Command Anytype).Path`（不要用 `Start-Process`：从 agent 的 bash 里启动的进程会随命令结束被 Job Object 连带杀死）；Linux `anytype`），等 3–5 秒重跑 `doctor`；仍不可达就请用户启动，**不要循环重试**。直接调 API 时也会收到同样的「连不上 Anytype Desktop」提示。
- 配置文件 `<SKILL DIR>/anytype_wiki.json`，含 `api_key`、`base_url`、`default_space_id`；可选 `raw_dir`（本地原文目录，默认 `<SKILL DIR>/raw`）。文件内容一律 ASCII。**含 API key，不要提交到版本库或分享技能目录。** 需要放别处时用环境变量 `ANYTYPE_WIKI_CONFIG` 指向。
- 没有配置文件时，走配对流程：
  1. `Client.pair(app_name)` 返回 challenge。
  2. 用户在 Desktop 里授权，并告诉你 4 位码。
  3. `Client.exchange(challenge_id, code)`，然后把结果写入 `<SKILL DIR>/anytype_wiki.json`。
- 入口：`import anytype_wiki; c = anytype_wiki.get_client()`。`get_client()` 按「环境变量 → `<SKILL DIR>` → 当前目录」的顺序找配置。
- 换到其他 agent/系统时，先把 `<SKILL DIR>` 装进 Python 环境：`uv pip install -e <SKILL DIR>`（或 `pip install -e`）。本技能不依赖 Prime 专有运行时。
- 配置文件不存在时 `get_client()` 会抛错，此时必须先配对（上面三步），不能跳过。
- 空间：`c.space_id("空间显示名")` 返回空间 ID（下文记作 `sid`）。后文所有函数的第一个参数都传 `sid`。
- **选哪个空间（按顺序判断，不得只凭默认值落笔）**：
  1. 用户明确说了空间名 → 用它。
  2. 否则逐个空间比对：找到该空间的章程对象（通常名为「空间章程」或含「章程」；优先 `wiki_memory` 类型，没有该类型就按任意类型搜；各空间的章程命名与位置写进该空间的约定；可复制代码见 `references/ingest.md` §0）；同时看该空间已有类型与最近对象的命名/标签，按本次内容匹配章程目的。没有章程对象的空间按不匹配处理（除非用户点名）。
  3. 只有唯一匹配 → 用它，**并在回复里说明所选空间与一句匹配依据**；没有匹配、有多个候选、或多个空间且用户未指定 → **先问用户**，不要猜。
  4. `default_space_id` 仅在空间只有一个且用户未指定时兜底；不得只凭默认值落笔。

## 术语

- **空间章程**：一个空间的目的、受众、类型、流程。写在该空间的 `wiki_memory` 类型对象里。
- **oid**：对象 ID，就是 `c.create` 等返回值里的 `id` 字段。
- **block id**：正文块的 ID，用 `c.read(sid, oid, outline=True)` 查看。
- **约定版本表**：`references/management.md` 第 0 节的版本记录。改约定时要登记。
- **自检三问**：收尾时逐条确认，全部为「是」才算完成。
  1. 搜索能找到新页吗？`c.search(sid, query=页面名)` 的结果里要有它。
  2. 日志追加了吗？`c.read(sid, log_id)` 的最后一行是新条目。
  3. 来源关系挂了吗？至少一个已有页的 `来源` 属性包含新来源 id；没有已有页时，来源页的 `候选概念` 非空。
- **自下而上立页**：一个概念第二次出现（至少 2 篇来源）才建概念页。
- **活页 / 死页**：活页是会继续发展的主题，用元笔记形式（写观点和待办，3–5 天回访）。死页是已经定型的记录，用完整句子。
- **蓝图**：Pass 1 的只读产出，一句话摘要 + 六项分析字段，见 `references/ingest.md`。
- **哈希缓存**：`<SKILL DIR>/raw/.ingest_cache.json`，记录 SHA-256 → 来源页 oid，用来跳过重复资料。
- **互惠链接**：A 指向 B 时，B 必须能指回 A（属性优先，其次 link block）。
- **Set 与集合**：本文统一说 **Set**（query 类型对象，自动聚合）。`c.collection_items`、`c.add_items` 操作的是手工集合，只在 Lint 和手工整理时用。
- **只读与批处理 helper**：
  - `iter_objects(sid)` 或 `c.iter_objects(sid)`：自动翻页遍历全部对象，不要手写 offset 循环。
  - `object_text(obj)`：取对象纯文本，兼容 `text` 为 str/dict，跳过 HTML/嵌入块。
  - `blocks_to_markdown(obj["blocks"])`：把 blocks 还原为 Markdown，供导出或合并前预览。
  - `BatchMigrator.add_to_collection_checked(coll_id, ids)`：按 50 分块写入，回读 `collection_items` 补漏，返回实际成员数；不要依赖回执里的 `total`。
  - `merge_blocks(space, keep, dup, *, unique_only=True, dry_run=True, backup_path=None)`：调用方显式给 keep/dup；只追加 dup 独有文本块，默认 dry-run；不自动归档。有 `properties.name` 的类型会跳过对应首块；note 没有独立 name 属性，首块按内容处理。归档 dup 前注意：入链会变死链，集合成员、类型、属性不会自动迁移。
  - 回归测试：`PYTHONPATH=src python -m unittest discover -s tests -v`（FakeClient，不连真 API）。

## 模式 0：Schema Grill（建任何 Schema 前必做）

铁律：没有空间章程，不建类型、属性或 Set。

分工（v2 API 没有建空间的接口）：
- **空间由用户在 Anytype Desktop 里建**。Agent 只能查询（`c.spaces()`），不能建。
- 章程要写进 `wiki_memory` 对象，而这个类型可能还不存在。bootstrap 例外，只针对它：
  1. 用 `c.types(sid)` 确认 `wiki_memory` 是否存在。
  2. 不存在时，只允许建这一个类型：`c.create_type(sid, "wiki_memory")`。
  3. 重建映射，再把章程写进去：
     ```python
     tmap = {x["name"]: (x.get("key") or x.get("id")) for x in c.types(sid)}
     pmap = {x["name"]: (x.get("key") or x.get("id")) for x in c.properties(sid)}
     ```
     之后其他类型都必须等章程写完才能建。

1. **盘点现状**（Agent 自己做，不问用户）：
   - `c.spaces()`
   - `c.types(sid)`
   - `c.properties(sid)`
   - `c.list(sid)`，按类型和修改时间统计分布
2. **问用户 7 个问题**（一次问完，每题都给出推荐答案，让用户确认或修改）：
   - Q1 这个空间为什么存在？一句话目的，并写明「不做什么」。
   - Q2 受众是谁？纯自用、要发布、还是分享给特定的人？
   - Q3 输入从哪来？每周大概几条？
   - Q4 输出是什么？决策引用、文章、复诊材料，还是纯回找？
   - Q5 谁写？Agent 主笔后用户审，还是用户手写后 Agent 整理？
   - Q6 存量怎么办？迁入、引用，还是不动？
   - Q7 内容会发展吗（活页），还是记录即终态（死页）？
3. **定骨架**（基于答案给出推荐，用户确认）：
   - 类型不超过 4 个（超过时做减法审查，见 `references/design.md` 第 5 节）。
   - 每个类型的属性不超过 6 个（同上）。`created` 和 `updated` 自带，不用建。
   - 标签词表不超过 8 个。不要先建分类树。
   - 每个类型配一个 Set 索引。**Set（query 类型）的创建字段未实测**，所以：
     1. 先查现有：`c.search(sid, type="query")`。
     2. 需要新建时，请用户在 Anytype UI 里建一次，并告诉你 Set 的 oid。之后用 `c.patch` 的 `update_view` ops 维护列、排序和过滤（这部分已实测）。
     3. 用户不想在 UI 建时，退而用集合：`c.create(sid, "collection", "概念索引")`，然后每次建页后 `c.add_items(sid, coll_id, [oid])`。集合不会自动聚合，必须手工维护，这一点要写进章程。
   - `status` 只保留本空间用得到的选项。注意：`create_property` 只能建属性，**不能铸 select 选项**（选项铸造需要服务端参数，客户端不支持）。所以 select 属性的选项要么用户在 UI 里加，要么改用 text 属性。
4. **定节奏**：Ingest 怎么触发，Lint 多久一次，谁负责归档。
5. **写章程**：把答案写入 `wiki_memory` 对象，并在 `references/management.md` 第 0 节版本表里登记。之后才能建 Schema。对象也要显式建，不要假设已存在：
   `charter = c.create(sid, K_memory, "空间章程", markdown=章程全文)`（`K_memory` 用 `tmap` 解析）。

**三分界线**（一条信息只放一个地方）：空间和类型决定归属与隐私；属性放元数据；标签放主题；Set 放动态索引。

## 空间约定

- **类型 key 必须现场解析，不硬编码**。`c.types(sid)` 返回的每项含 `key` 和 `name`；写代码前先建映射：
  ```python
  tmap = {t["name"]: (t.get("key") or t.get("id")) for t in c.types(sid)}
  pmap = {p["name"]: (p.get("key") or p.get("id")) for p in c.properties(sid)}
  K_source, K_concept = tmap["来源"], tmap["概念"]
  ```
  新建类型或属性后要重新跑这两行，`tmap`/`pmap` 才会包含新项。
  下文示例里的 `"source"`、`"concept"` 只是占位，实际以 `tmap` 的值为准。空间里没有对应类型时，先回模式 0，不要硬造 key（会 400）。

- 知识库型空间的通用类型：`来源`、`概念`、`实体`、`对比`。
- 各空间的具体类型、流程和现状，以它自己的章程为准。不要凭记忆假设。
- 空间名、空间 ID 和隐私规则从配置文件和章程读取，不写死在本文件里。
- 日志对象的 oid 从章程读取：章程写明 log 对象的名字，用 `c.search(sid, query=名字)` 找到它。
- 日志：每个空间一个 `log` 对象，按日期追加。跨会话的事实放 `memory` 对象。

## 模式一：Ingest（一次只处理一篇资料）

完整代码与模板在 `references/ingest.md`，第一次 Ingest 前必读，之后照抄。流程分两遍：**Pass 1 只读出蓝图，Pass 2 才写 Anytype**。

0. **落原文**：URL 先转 Markdown。原文存 `<SKILL DIR>/raw/`（配置 `raw_dir` 可覆盖），不入 Anytype，不修改。
1. **去重**：对刚落盘的 `raw/` 文件算 SHA-256，查 `<SKILL DIR>/raw/.ingest_cache.json`（`raw_dir` 覆盖时用对应路径）。命中且来源页还能 `c.read` 到 → 日志记一条 `skip`，结束。命中但对象已删 → 删掉该条缓存，继续。
2. **Pass 1（只读）**：按 `references/ingest.md` 的模板填蓝图（一句话摘要 + 六项分析：论点与数据、实体、概念、矛盾变化、要挂的页、候选概念）。把蓝图给用户确认，**确认前不写任何对象**。
3. **Pass 2·建来源页**：先确认要用到的属性存在（缺则建，建之前确认章程已列出）：`候选概念`(text)、`链接`(text)；`复查日期`(date) 按需。类型 key 用 `tmap` 解析（见「空间约定」），属性 key 用 `pmap` 解析。响应不回显自定义属性，写完 `c.read` 一次确认。
4. **Pass 2·自下而上**：概念页已存在 → `c.set_properties(sid, hit["id"], add={pmap["来源"]: [src_id]})`；不存在 → 只在本来源页 `候选概念` 属性登记（逗号分隔），不建页。
5. **立页判定**：按 `references/ingest.md` 的计数代码（翻页 + slug 映射 + 精确比对），同一概念累计 ≥2 篇来源才建页。
6. **互惠链接**：属性关系（如概念页的 `来源`）在 Anytype 里本身双向可见，算已互惠；**正文 link block** 指向已有页时，被指向页需要能回指——优先加属性，没有合适属性时在对方正文加回链。只挂单向 link block 视为没做完。
7. **日志**：`log_id` 从章程查；空间还没有日志对象就先建一个并写进章程；空日志对象不传 `after`。
8. **收尾**：跑自检三问；把 `{sha256: {oid, title, at}}` 写进缓存；有可复用结论时问用户是否归档。

## 模式二：Lint（健康检查）

运行 `anytype_wiki.lint(sid)`，**显式传 `sid`**（先按「选哪个空间」确定，并在回复里说明实际使用的空间名）；不传参数只是只读诊断兜底，写入前不要依赖配置里的 `default_space_id`。返回一个字典。检查项：

| 检查 | 含义 |
|---|---|
| 孤儿页 | 没有任何页面链接到它（v2 没有 backlinks 接口，靠扫描所有 link block 得出）。空间里还没人写 link block 时，所有参与检查的内容页都会报孤儿——迁移期这是预期，先补 link 再看此项。`wiki_log`、`wiki_memory`、`template` 及集合/文件等基础对象不参与检查 |
| 悬空引用 | 正文里的 `[[...]]` 写法找不到对应对象（检查手写引用，不是 link block） |
| 缺来源 | **未实现**，返回值里没有这一项。需要时用 `c.search(sid, type="concept")` 逐个查 `来源` 属性 |
| 重名 | 两个对象名字相同 |
| 无类型 | 空间里是裸 note 或 page |
| 过时 | 页面设了 `复查日期` 就以它为准（到期即报，用于逐页豁免）；没设才看 `stale_days`（默认 90 天） |
| 集合坏引用 | 手工集合里的对象已归档或不存在 |
| 死链页 | 没有任何出链（link block 或 `[[...]]` 都没有），`dead_ends`。迁移期大量页面还没出链，属预期；基础对象（`wiki_log`/`wiki_memory`/`template`、集合、文件等）不计入 |
| wanted pages | `[[...]]` 指向不存在的目标，按被引次数排序，`wanted_pages` |
| 待立概念 | 聚合各来源页 `候选概念` 的出现次数，≥2 标 `ready`，`pending_concepts` |

修复顺序：`pending_concepts` 里 `ready=true` 的先立页；`wanted_pages` 前几名补页或删引用；`dead_ends` 只处理本周动过的页。每次只处理 1–2 个页面，并把修复动作写入日志。提出新约定之前，先过「改约定三问」：现在需要吗？已有的约定覆盖了吗？会不会让事情更复杂？


## 模式三：归档（好结论沉淀为页面）

1. 找目标：同主题的对比页用 `c.search(sid, query=主题, type=K_comp)`（`K_comp = tmap["对比"]`），没有就新建。
2. 建来源对象再挂关系。`来源` 属性是 objects 类型，只能指向对象，不能直接存文字：
   ```python
   s = c.create(sid, K_source, "会话 2026-12-06", markdown="本页结论出自与用户的对话")
   c.set_properties(sid, 目标oid, add={pmap["来源"]: [s["id"]]})
   ```
3. 写入：`c.insert_markdown(sid, 目标oid, 结论正文, after=最后一个block id)`。
4. 日志追加一行 `archive` 条目，再跑自检三问。

## 模式四：文件（上传与嵌入）

```python
f = c.upload_file(sid, path)                 # 返回 {id, name, mime_type, size}
c.embed_file(sid, oid, f["id"], after=块id)  # pdf/image 内嵌预览；其他类型变成 link 卡片
outline = c.read(sid, oid, outline=True)     # 查看 block id，用来定位插入点
c.patch(sid, oid, ops)                       # 原子批量；失败则整批拒绝，按返回的 issues 修一次再重试
```

注意事项（都已在真机上验证过，详见 `references/api-v2-facts.md`）：

- 只有 `{type: "pdf"/"image", object_id, style: "embed"}` 才会内嵌预览。`file_id` 和 `width` 会被拒绝。
- 修改正文用 PATCH ops 原地改，不要删了重建，否则 id 会断。
- 改类型用 `set_type` op。
- 幂等键：每次新变更生成新的随机键。同一个变更重试时，复用同一个键。

## 常用调用速查

| 调用 | 用途 | 关键参数 |
|---|---|---|
| `c.create(sid, type_key, name, markdown="", properties={})` | 新建对象 | type_key 传类型的 key（如 `source`）；`"collection"` 已实测可建 |
| `c.search(sid, query=, type=, limit=)` | 搜索 | 跨空间用 `c.search(None, ...)` |
| `c.read(sid, oid, outline=True)` | 读取对象和 block id | — |
| `c.insert_markdown(sid, oid, md, after=, before=)` | 插入 Markdown 块 | after/before 用 block id |
| `c.set_properties(sid, oid, set=, add=, remove=, unset=)` | 改属性 | select 值用选项名称，区分大小写；列表只用 add/remove |
| `c.patch(sid, oid, ops, retry=)` | 原子编辑 | retry 用于同一变更的重试 |
| `c.archive(sid, oid)` / `c.restore(sid, oid)` | 归档与恢复 | 归档代替硬删 |
| `c.permanent_delete(sid, oid)` | 永久删除 | 只用于探针或测试对象，当场执行 |
| `c.create_type(sid, name)` | 新建类型 | 必须先过模式 0 |
| `c.create_property(sid, name, fmt)` | 新建属性 | 必须先过模式 0 |
| `c.add_items(sid, coll_id, [oid])` | 向手工集合加对象 | — |
| `c.types(sid)` / `c.properties(sid)` | 查看现有类型和属性 | 建之前先查，避免重复 |

## 禁止事项

- 没有章程，不建类型、属性或 Set。
- 不只凭配置里的 `default_space_id` 落笔；空间选择有歧义时先问用户。
- 不重复 ingest 同一份资料：先查哈希缓存，命中就跳过。
- 不只挂单向链接：A 指向 B，B 必须有回指。
- 不删除探针或测试对象以外的页面。探针对象必须当场永久删除。
- 不用「见上文」这类指代。所有引用都用 link block（API 写对象 id），不要用 `[[...]]` 建引用；Lint 只是把 `[[...]]` 当残留写法报出来。
- 不把个人信息（人名、医疗或私人记录的内容）写进本技能或日志。

## 参考文档（按需读取）

- `references/ingest.md`：Ingest 的完整代码与模板（去重缓存、蓝图、Pass 2、计数、日志、自检）。
- `references/design.md`：完整的 Schema Grill 设计、空间分化表、易错清单。
- `references/management.md`：治理层，包括节奏表、版本演进、停止信号。
- `references/api-v2-facts.md`：端点、实测报告和已知坑。
- `references/conventions.md`：类型、属性、Set 约定的明细和落地步骤。
