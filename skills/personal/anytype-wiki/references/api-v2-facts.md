> 本文件全部内容为 2026-12-05 对 Anytype Desktop 0.57.7.0 的实测结果，非转述文档。
> API 版本头 `2025-11-08`；官方 42 端点规范可运行时自取：`GET /v2/docs/openapi.{json,yaml}`（320KB）；
> op 级 schema：`GET /v2/schemas/ops/{op}`；校验器：`POST /v2/validate`。

# Anytype v2 API 实测事实

## 配对

```
POST /v2/auth/challenges  {"app_name": "..."}        → 201 {challenge_id}
（用户在 Desktop 审批，报 4 位码）
POST /v2/auth/api_keys    {"challenge_id","code"}    → 201 {api_key, grant}
```
- code 必须是字符串（保前导零）
- 新 key 前缀 `anytype_`；grant 记录空间与权限
- **v1 的 key 对 v2 无效**（401 invalid api key），两代 key 并存

## 空间与对象

- `GET /v2/spaces` → `{id, name}`，**id 是短格式**（如 `z5bata`），和 v1 的长 bafy id 不同
- 读对象 `GET /v2/spaces/{s}/objects/{id}`：
  - `?outline=true` → outline 树（id/type/text 截断 80 字符），最省 token 的导航方式
  - `?ids=full` → 完整 blocks 数组（编辑前取准确文本用这个）
  - `?include=properties|blocks` → 半读
- 对象 = properties（键值）+ blocks（扁平数组，预序，indent 表层级）
- **属性键服务端返回 snake_case slug**（`mood`/`next_visit`），**输入则宽容**：显示名（含中文）、
  `dueDate`、`due-date` 都能解析；日期吃 `YYYY-MM-DD`
- 创建 `POST /v2/spaces/{s}/objects` `{type, name, markdown, properties}` → 201；
  **响应不回显自定义属性**，要再读一次确认；会自动加 `origin: api`
- type 既可用 key（`treatment_log`）也可用显示名（`治疗记录`）

## PATCH ops（原地编辑，id 不变）

`PATCH /v2/spaces/{s}/objects/{id}` body `{"ops":[…]}`，一次原子批量（≤512 ops）：
- `insert_blocks`：`markdown`（服务端解析）或 `blocks`（显式数组）二选一；
  定位 `after/before/inside(+position)`，全省略 = 文档末尾
- `replace_text`：`find` 必须恰好命中一个块（0 个或多个都会拒并报候选 id）；
  `id` 可选；块内多次命中需 `replace_all: true`
- `update_block` / `delete_block`：用 `match`（按文本定位）或 `id`，**二选一不能都给**
- `set_properties`：`set`（标量）/`add`/`remove`（列表逐项）/`unset`；select 值用选项**名称**且大小写敏感
- `add_items`/`remove_items`：集合增删成员（dry_run 实测 `items_added:1`）
- 幂等键 `Idempotency-Key`：每次逻辑变更新随机键；同键同体重试=幂等回放，同键异体=409
- `?dry_run=true`：全量校验不落盘，所有写操作先 dry_run 是安全的习惯

## 文件

- 上传 `POST /v2/spaces/{s}/files`（multipart 或 `{"url":...}`）→ 201 `{id, name, mime_type, size}`
  - `?dry_run=true` 预检；`over_limit` 警告表示本地不备份
  - 上传后的文件是空间里的一个 **`file` 类型对象**（不是专用文件资源）
- **内嵌文件块**（规范所在：`GET /v2/schemas/document` 的 `$defs.blockCore`，block type 枚举含
  `file/image/video/audio/pdf`；image/pdf 分支属性 `added_at/hash/mime_type/name/object_id/size`，
  `style ∈ auto|link|embed`。**教训**：本技能初版误判它"不在 schema 枚举里"——当时只查了
  schemas.anytype.io 的公开 grammar（AnyBlock 2.0），没查本地 `/v2/schemas/document`，
  **运行时 schema 永远以本地端点为准**）：
  ```json
  {"type": "pdf",   "object_id": "<file id>", "name": "...", "mime_type": "application/pdf", "size": N, "style": "embed"}
  {"type": "image", "object_id": "<file id>", "style": "embed"}
  ```
  - `POST /v2/validate` 可预检块形状（实测 image embed 提交 → 200 issues:[]）
  - 实测被拒的两点：`{type:"image", file_id:...}` 被拒（必须 `object_id`）；`width` 参数被拒
  - 其他文件类型回退 `{"type":"link","object_id":...,"card_style":"card"}`（卡片无预览）
- 下载 `GET /v2/spaces/{s}/files/{file_id}/content`（支持 Range/HEAD）；API 不做内容抽取

## 生命周期

- 归档 = `DELETE .../objects/{id}`（进 Bin）；恢复 = `POST .../objects/{id}/restore`
- **永久删除 `?permanent=true` 只对本 key 创建的对象有效**（app name 精确匹配）；
  别人的/UI 建的只能归档+恢复
- Bin 里的对象编辑会 409 `object_archived`，先 restore

## 集合与 Query(Set)

- v2 没有 `/lists/*`（v1 的）；集合走 `PATCH ops add_items/remove_items`
- 读集合成员：`GET /v2/spaces/{s}/collections/{id}/objects`（GET only）
- Query(Set) 是 `query` 类型对象，内部一个 `dataview` 块：
  `views[{name, sorts, filters, columns, group_by, card_size, default_template_id}]`
- 视图编辑：`update_view` / `insert_view` / `move_view` / `delete_view` ops
  （对 query/集合对象或类型默认视图 PATCH）
- 建集合实测可行：`POST /objects {type:"collection", name}` → add_items → `GET .../collections/{id}/objects` 全链路 200（探针已建+加成员+读+永久删，走完整流程）

## 搜索

`POST /v2/spaces/{s}/search`（或跨空间 `POST /v2/search`）`{query?, type?, filter?/filters?, sorts?, fields?}`：
- 分页用 query 参数 limit/offset（body 里给 limit 会拒）
- **文件行只有显式指定 file 类型才出现**：`type = "image" AND size > 5` 才能搜到图片
- 日期过滤：结构化 filters 数组里用 unix 秒；字符串 filter 里用 RFC3339 或 `daysAgo(n)`
- `due_date < ...` 不会命中无日期对象，需要时补 `OR due_date IS EMPTY`

## v2 明确没有的（截至 0.57.7 / heart 0.51.x）

- **backlinks 接口**（v1 有）→ 孤儿页检测只能扫 link block
- 文件内容抽取（读 PDF 内容）；类型 schema 端点是 501 stub
- select 选项的重命名/改色/删除
- 非 main chat 的全文搜索

## 对象类型清单（Private 空间实测）

内置：`audio/bookmark/chat_derived/collection/file/image/note/page/project/query/task`
自定义示例：`treatment_log`（治疗记录）。建类型：`POST /v2/spaces/{s}/types`，
icon 必须 `{format:"emoji", emoji:"🧪"}`（只给 emoji 字段会 400）。


## Mermaid 与代码块（2026-12-09 实测）

- ` ```mermaid ` 围栏经 `markdown` 解析落成 **code 块**（`language:"mermaid"`），它只是代码，不渲染图。
- 可预览的 Mermaid 块形状是 `{"type":"embed","processor":"mermaid","text":"<源码>"}`；文档 schema 的 embed/equation 分支列出 `processor ∈ latex|mermaid|chart|graphviz|...`。
- 代码围栏（python/ts/bash…）会落成 code 块并保留 `language`；表格落成原生 `table` 块；`$$…$$` 行内公式不解析。
- 本地 SVG 上传后是 `image` 对象，`{type:"image",object_id,style:"embed"}` 可内嵌。

## 迁移实战补充（2026-12-05 Notebooks 989 页迁移实测）

- **markdown 解析器不认 `$$..$$`**：display math 落成纯文本段落。公式块正确形状：
  `{"type":"equation","processor":"latex","text":"<去 $$ 的原文>"}`（equation 与 embed 同分支，
  processor ∈ latex/mermaid/…，text 为字面载荷）。已实测：update_block 重类型到 equation 会
  **500 `can't diff with different block type`**——正确做法是 `insert_blocks(before:<段落>)` 插
  equation 块 + `delete_block` 删原段落，可批量。
- **PATCH `/objects/{id}` body 只收 `ops`**：带 `name` 字段直接 400 unknown field；
  改名用 `{"ops":[{"op":"set_properties","set":{"name":"…"}}]}`（v1 的 patch-name 习惯在 v2 会炸）
- **create type/property 支持显式 key**：type 用 `api_key`、property 用 `key`（字段名不一致，都校验
  `^[a-zA-Z0-9_]+$`）；不带 key 时按 name 生成 slug，**中文名生成拼音 slug**（cao_zuo_shou_ce 这种），
  key 建好后冻结，建议迁移场景一律显式传英文 key
- **select 选项没有独立创建端点**：建属性时内联 `options:[{name,color}]`，或任何写操作带
  `?create_missing_options=true` 让服务端铸造（响应 `created.options` 列出铸了什么）
- **读集合成员默认只回 25 条**：`GET .../collections/{id}/objects` 默认 `limit=25`，必须显式传 `limit=1000` 并翻页；不要把 25 当成写入失败。
  （2026-12-07 Private 受控探针：3 个集合各一次 `add_items` 60 条，回读均为 60；50+10 分块回读 60。**未发现 add_items 部分应用**；旧记录「54 进 25」是读接口默认页上限导致的误判。批量写入后仍应回读 `collection_items` 全量对账。）
- **列表端点默认都只回 25 条**：`/v2/spaces`、`/v2/spaces/{s}/types`、`/properties`、`/queries/{id}/objects`、`/collections/{id}/objects` 默认 `limit=25`，必须显式 `limit=1000` 并按 `has_more` 翻页；`limit=1001` 返回 400。`Client._pages` 已统一封装（2026-12-08 实测：55 个属性只回 25；Handbook 的 Set 1180 条只回 25）。
- **note 类型对象 name 不回显**：create/GET 的 `properties.name` 为 None，list 行名为空串；
  UI 里正常显示（标题在文档块的 title/首段）。不要拿 name=None 判断创建失败；要稳定显示名
  就用 page 类型或手动 set_properties name
- **批量写 1 rps 限速**：`maxWriteRequestsPerSecond=1`（burst 60）。~1000 页迁移实测全程
  1.05s/请求无 429；漏 sleep 会撞限速
- **标题级 dedupe 是硬要求**：批量 create 前先拉全量 list 建标题集合排除；同标题重复页
  （迁移和 UI 拖拽都可能产生）只能靠 permanent delete 清理（限本 key 创建）
