# Wiki 约定明细（conventions）

> 落地顺序：类型 → 属性 → Set(动态索引) → 日志对象 → Lint 常态化。
> 本文件是约定的 Schema 载体（方法论通用，workbuddy-wiki 为首个实例）；改动需过「改约定三问」（现在需要吗？已覆盖吗？会更复杂吗？）并登记 `references/management.md` 第 0 节版本表。当前版本 v0.4.6（变更见 `references/management.md` §0）。
> 每一步都先读现状（`c.types` / `c.properties` / `c.search`），存在就复用，不要重复创建。

## 类型与属性模板

| 类型 | key 建议 | 必备属性 | 说明 |
|---|---|---|---|
| 来源 | `source` | 链接(text)、标签(multi_select)、候选概念(text，逗号分隔，记录尚未立页的概念名)、日期(date 自带 created_date) | 一篇资料一页；标题=日期+标题；`候选概念` 缺失时先 `c.create_property(sid, "候选概念", "text")` |
| 概念 | `concept` | 来源(objects，指向来源页)、状态(select: 成型/草案) | ≥2 篇来源出现才立页（自下而上） |
| 实体 | `entity` | 来源(objects)、类别(select: 工具/人物/组织) | |
| 对比 | `comparison` | 来源(objects)、结论(text) | 横评沉淀页，好答案归档的家 |
| 日志 | `wiki_log` | 无 | 每空间一个，按日期条目追加 |
| 记忆 | `wiki_memory` | 无 | 跨会话事实：项目背景/已知坑/用户偏好 |

属性输入接受显示名（中文 OK），服务端返回 slug（`来源` → 自动 slug）。
同名属性跨类型共享（space 级），所以先 `c.properties(sid)` 查重。

可选属性 `复查日期`(date)：设了以后 Lint 以它为准判断过时（到期即报），不再看 `last_modified_date`。长周期页面（复诊、休眠项目）用它豁免「间隔长是正常的」。

## Set(Query) 索引

每个页面类型建一个 query 对象（Obsidian Bases 的对应物，**自动聚合**无需手工维护）：

1. 建集合已实测可行：`c.create(sid, "collection", "概念索引")` + `c.add_items(...)`；
   Set/query 对象的创建字段未实测——先在 UI 建一次，再用 `update_view` ops 维护视图
2. 视图编辑用 ops：`update_view`（显示列/排序/过滤）、`insert_view`（新增看板/卡片视图）

## 命名与可读性纪律

- 页面名自解释且唯一（重名会在 Lint 的 duplicates 里暴露）
- 正文交叉引用用 link block（API 引用对象 id），不用「见上文」
- 互惠链接：属性关系（`来源`/`关联`）双向可见，算已互惠；正文 link block 指向 B 时，B 要能回指 A，否则视为没做完
- 日志条目格式：`- [YYYY-MM-DD] ingest|lint|archive | 对象 | 一句话动作`
- 收尾自检三问（与 SKILL.md 同名同义）：`c.search(sid, query=页面名)` 能搜到新页吗？`c.read(sid, log_id)` 末尾有新条目吗？至少一个已有页的 `来源` 含新来源 id（没有已有页时，来源页的 `候选概念` 非空）吗？

## Handbook 空间存量迁移路径

存量迁移示例（Handbook）：按 manual/research/term 三类型迁移（新空间以章程为准，不要照抄；类型方案须先经模式 0 确认）：
1. `c.list(sid)` 全量（sid 用 `c.space_id(空间名)` 获取）→ 按内容聚类（自托管运维/Docker/网络/AI 工程/AI 绘画/量化/Python/前端/生活）
2. 批量改类型用 PATCH op `set_type`（实测确认：`{"op":"set_type","type":"<key或显示名>"}`，会按新类型转换布局）
3. 每类建 Set；空壳对象归档不硬删；私人内容移 Private
