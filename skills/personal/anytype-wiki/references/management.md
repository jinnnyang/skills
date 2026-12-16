# 管理方案（治理层）

> 本文件是 anytype-wiki 的「怎么管」。操作层（怎么做）在 SKILL.md；这里是节奏、分工与演进规则。
> 当前版本见 §0 表（初版 v0.1.0，2026-12-05，源自「Agent 编译 Wiki」通用管理体系的 Anytype 适配，workbuddy-wiki 为其首个实例）。

## 0. 版本与变更记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v0.4.8 | 2026-12-16 | 空间选择与写入门槛（依 haiku 评审修订）：SKILL.md 选空间改为 1 用户点名 → 2 章程/类型匹配 → 3 唯一匹配才用并说明依据 → 4 default 仅单空间兜底；新增「写入前硬清单」7 项（含 bootstrap 例外、归属检查、去重、蓝图确认、自检）；Lint 要求显式 sid；ingest.md §-0 章程查找代码、蓝图加「空间」行、缓存键 `space_id:sha256`；README 口径同步 |
| v0.4.7 | 2026-12-14 | Windows 启动修复：`Start-Process` 启动的 Anytype 会被 Job Object 连带杀死，改用 `explorer.exe (Get-Command Anytype).Path`。回收本地三个 ingest 脚本（application/lectotype/concepts）与 manifest；`api-v2-facts` 补 Mermaid/代码块实测（mermaid 围栏是 code 块，可预览形状是 `embed+processor=mermaid`） |
| v0.4.6 | 2026-12-08 | 列表接口统一分页：新增 `Client._pages`（limit=1000 + `has_more`），用于 `spaces`/`types`/`properties`/`query_items`/`collection_items`。实测服务端默认 limit 25：本机 55 个属性只回 25；Handbook 的 Set 1180 条只回 25；types 21 条逼近上限。补分页与 lint 回归测试（30 项全过）。`lint` 的 `_eligible` 排除 wiki_log/wiki_memory/template，infra 对象不再误报 orphan/dead_end。Private 空间章程 v1 落地：内容类型 来源/概念/项目 + 复用 治疗记录，基础类型 wiki_memory/wiki_log；状态与领域用 text（API 不能铸 select 选项）；集合索引 4 个；13 个旧对象归档 |
| v0.4.5 | 2026-12-08 | 新增 `merge_blocks(space, keep, dup, unique_only=True, dry_run=True)`：调用方显式给 keep/dup，只追加 dup 独有文本块；默认只预览，不自动归档；有 `properties.name` 时跳过名字首块（note 首块按内容处理）；补 9 个 FakeClient 测试 |
| v0.4.4 | 2026-12-07 | `collection_items` 分页修复（limit=1000 循环）；`add_to_collection_checked` 改为全量回读补漏；`permanent_delete` 失败包装为 `PermanentDeleteRefused`；新增只读 `iter_objects` / `object_text` / `blocks_to_markdown`；Private 探针确认 `add_items` 一次 60 条全量生效（25 是读上限）；版本与文档对齐 |
| v0.4.3 | 2026-12-06 | 未启动提示：Client 捕获 ConnectError 转中文提示；pair/exchange 同样处理；doctor 增加 launch_hints 与「先启动 Desktop」的 next；SKILL 前置写入启动/重试规则；本地 API 请求 `trust_env=False`，避免系统代理导致误报未启动 |
| v0.4.2 | 2026-12-06 | 配置迁到 `<SKILL DIR>/anytype_wiki.json`：代码按「ANYTYPE_WIKI_CONFIG → 技能目录 → 当前目录」解析，移除安装目录写死；文档改用 `<SKILL DIR>` 占位；`raw_dir` 默认 `<SKILL DIR>/raw`；§7 去掉 harness 绑定 |
| v0.4.1 | 2026-12-06 | 依 claude-haiku-5.5 评审修复：落原文先于哈希；ingest.md 补变量赋值与 log_id 取法；来源/归档改用 pmap、互惠定义改为「属性双向可见、link block 需回链」；lint 去掉写死的 Base 回退与 missing_source 文档；conventions 参数与自检对齐；log_id 取不到时明确报错 |
| v0.4.0 | 2026-12-06 | 吸收 knowledge-compiler：Ingest 改为两遍（只读蓝图→编译）+ SHA-256 缓存去重；互惠链接规则；逐页 `复查日期` 豁免；lint 新增 dead_ends/wanted_pages/pending_concepts |
| v0.3.4 | 2026-12-06 | 依 deepseek-flash 实测终审修复：类型/属性 key 一律现场解析（tmap/pmap），示例去硬编码；立页计数补翻页+slug 映射+hit id；日志对象缺失时先建；模式 0 补显式建章程对象、注明 select 选项客户端铸不了；归档改为先建来源对象再挂 objects 关系；lint 的 collection_gaps 修复为真实填充 |
| v0.3.3 | 2026-12-06 | 候选概念属性补入 conventions 来源模板；Ingest 开始前检查属性存在，缺则 create_property；计数改为按逗号精确比对 |
| v0.3.2 | 2026-12-06 | 候选概念改为文本属性 `候选概念`（multi_select 新选项需服务端 create_missing_options，客户端不支持）；立页判定默认 list+read 计数，filter 不再作为主路径 |
| v0.3.1 | 2026-12-06 | 概念首现改为标签候选 `候选:<名>` + 立页计数（含 filter 未实测的回退路径）；Set 创建改为「UI 建一次 / collection 兜底」；补多空间选 sid 规则、禁止 `[[...]]`；conventions 与 §2 自检三问统一到 c.search |
| v0.3.0 | 2026-12-06 | SKILL.md 面向弱模型重排：模式选择表、术语定义、sid 用法、Schema Grill 内联+bootstrap 例外、调用速查表；修正 `spaces`→`default_space_id`、日志/概念示例、缺来源标注未实现；术语统一（自检三问/改约定三问），清理旧版悬空引用与写死的空间 id |
| v0.2.3 | 2026-12-06 | design.md 易错清单补两条硬规则（迁移=完整Grill、转换先全量预检）；类型三分 manual/cheatsheet/snippet 实拆 794 页 |
| v0.2.2 | 2026-12-06 | api-v2-facts 新增迁移实战 8 条：equation 块形状与重类型 500、PATCH 只收 ops、显式 key、select 选项端点、add_items/集合读写对账（25 为读上限，v0.4.4 探针更正）、note name 不回显、1rps 限速、标题 dedupe |
| v0.2.1 | 2026-12-05 | 更正 api-v2-facts.md：file/image/pdf 块**在** /v2/schemas/document 枚举中（此前误引公开 AnyBlock grammar）；保留 file_id/width 被拒两条实测；教训入册：块 schema 以本地 /v2/schemas/document 为准，勿信外部 grammar 快照 |
| v0.2.0 | 2026-12-05 | 新增 references/design.md：Schema Grill 前置调研、三分界线映射、日常循环、空间分化、易错清单（综合 workbuddy/躺平晒太阳/kentxxq/Silicon 四源） |
| v0.1.0 | 2026-12-05 | 初版：三层治理、会话纪律、节奏表、自下而上规则、归档、停止信号 |

**改约定必须登记此表**。改之前过改约定三问（现在需要吗？已覆盖吗？会更复杂吗？）。

## 1. 三层治理结构

| 层 | 载体 | 所有权 | 规则 |
|---|---|---|---|
| raw | 本地 `raw/` 文件夹 | 用户 | 不可变；Agent 只读不改；URL 资料 defuddle 转 md 落这里 |
| wiki | Anytype 空间（Handbook/Private） | Agent 独占读写，用户读+提问 | 页面由 Agent 创建维护；文件附件用户拖拽或 Agent 上传 |
| 约定 | 本技能 references/conventions.md | 共同演化 | 改动过三问+登记版本表；SKILL.md 只放指针不放细节 |

关键洞察：Anytype 里知识持久化在对象里，不依赖任何会话上下文——空间本身就是协作面。

## 2. 会话治理

**开工四步**（每次动 Anytype 前执行）：
1. 读目标空间的 log 对象最新 10 条
2. 读 memory 对象（跨会话事实）
3. 核对 conventions.md 当前版本与类型清单（`c.types(sid)` 现值优先于记忆）
4. 再动手

**收尾干净状态自检**（自检三问）：
- log 追加了吗？`c.read(sid, log_id)` 末尾有新条目
- 来源关系挂了吗？至少一个已有页的 `来源` 含新来源 id；没有已有页时，来源页的 `候选概念` 非空
- 新页能搜到吗？`c.search(sid, query=页面名)`

**会话规模**：单会话只做一个 Ingest 主题；单对象单次 PATCH ≤ 少量 ops，防大事务失败难排查。

## 3. 节奏表

| 动作 | 节奏 | 触发方式 |
|---|---|---|
| Ingest | 每次一篇 | 用户给资料即触发 |
| Lint 全部检查 | 每 10 次 Ingest 或每月 | 用户说「wiki 体检」/心跳调度 lint 脚本 |
| 修复 | 每次 Lint 1–2 页 | 小额高频，严禁大扫除 |
| 减法审查 | 每季度 | 检查 <10% 使用率的类型/属性/Set，能删则删 |
| 约定演进 | 有真实新需求时 | 三问通过 → 改 conventions.md + 版本表 + 日志 |

## 4. 自下而上立页规则（硬性）

- 概念**第一次**出现：写进当前来源页的 `候选概念` 属性（逗号分隔），不建页；Lint 的 `pending_concepts` 会汇总，≥2 才立页
- 概念出现在 **≥2 篇**来源：立概念页，并把所有来源挂进其 `来源` 属性
- 实体页同理；对比页只从真实对比结论中产生（不预建空页）
- 互惠链接：A 指向 B 时，B 必须能回指 A（属性优先，其次 link block）
- 违反后果：空壳页堆积 → Lint 的 orphan 检查会暴露

## 5. 好答案归档（Query 模式）

用户与 Agent 的对话中产生的**可复用结论**（横评、方案对比、踩坑总结）：
1. Agent 主动问一句「这个结论要归档进 Wiki 吗？」
2. 同意 → 写进对应对比页，或新建（过自下而上规则）
3. 归档的页必须可溯源：先建一个来源对象（`c.create(sid, K_source, "会话 YYYY-MM-DD")`），再把它的 id 挂进归档页的 `来源` 属性（objects 类型，不能直接存文字）

## 6. 停止信号（防过度设计）

满足任一即停止迭代该部分：
1. 稳定运行 ≥2 周无新 bug/需求
2. 某功能使用频率 <10%
3. 解释给新会话要 >5 分钟
4. 在为「未来可能」而非「当下需要」添加东西

触发后：记入 log（停止原因），下次想动它时先看这条记录。

## 7. 与宿主记忆的分工

- **跨会话记忆双写问题**：宿主自带的记忆（如 prime-agent harness state，或其他 agent 的 memory）管「怎么操作」；
  Anytype memory 对象管「Wiki 内容域的事实」（如「某概念已合并进某页」）。两者不混写。本技能不绑定某个宿主。
- 用户偏好 ASCII 配置文件：技能配置已遵守；Wiki 内中文内容不受此限（Wiki 是内容不是配置）。
