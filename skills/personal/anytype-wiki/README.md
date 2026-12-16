# anytype-wiki

在 Anytype（本地 v2 API）上维护「Agent 增量编译、持续保鲜」的 Wiki：Schema Grill、Ingest、Lint、归档、文件上传/嵌入；也覆盖 PATCH ops 原子编辑、集合与 Set 维护。当用户说「记到 Anytype」「整理进知识库」「wiki 体检」「把这个结论归档」「上传/嵌入文件到 Anytype」时使用。

| Field | Value |
|---|---|
| Origin | 自研（原创实现） |
| Author / License | jinnnyang / MIT（仓库默认） |
| Installed copy | prime-agent 技能目录中的安装副本（入库后以本仓库为源，更新需双向手工同步） |
| Ingested | 2026-12-08 |
| Local modifications | v0.4.8：空间选择判定序列（禁止只凭 default_space_id 落笔）+ 写入前硬清单（含 bootstrap 例外/归属/确认/自检）；ingest.md 补章程查找代码、蓝图加「空间」行、哈希缓存键带 space id；Lint 要求显式 sid。v0.4.6：`spaces/types/properties/query_items/collection_items` 统一 `has_more` 分页（服务端默认 25 会漏数据）；`lint` 排除 `wiki_log/wiki_memory/template`；补分页与 lint 回归测试；Private 空间章程 v1 落地。v0.4.5：集合分页修复、`add_to_collection_checked` 全量回读补漏、`permanent_delete` 错误包装、只读 helper、`merge_blocks` 默认 dry-run；Private 探针确认 `add_items` 一次 60 条全量生效 |
| Upstream status | 无外部上游 |

## 触发条件

- 用户要求把资料、结论或对话沉淀到 Anytype，或说「记到 Anytype」「整理进知识库」「归档」「wiki 体检」。
- 需要查询/修改 Anytype 对象、集合、Set、属性、PATCH ops，或上传/嵌入文件。
- 需要维护空间章程、Schema、Ingest 两遍流程、Lint 健康检查、去重与互惠链接。

## 依赖与配置

- Python >= 3.10，依赖 `httpx`（见 `pyproject.toml`）。
- Anytype Desktop >= 0.57.3，本地 v2 API（默认 `http://127.0.0.1:31009`）。
- 配置在 `<SKILL DIR>/anytype_wiki.json`，可用 `ANYTYPE_WIKI_CONFIG` 覆盖；配置文件含 API key，**不要提交**（本目录 `.gitignore` 已排除）。
- 首次使用先跑 `anytype-wiki doctor`；未认证时用 `pair` + `exchange`。

## 使用

```bash
cd <SKILL DIR>
uv pip install -e .
anytype-wiki doctor
PYTHONPATH=src python -m unittest discover -s tests -v
```

库内也提供 `anytype_wiki.iter_objects`、`object_text`、`blocks_to_markdown`、`merge_blocks` 等确定性 helper；`merge_blocks` 默认 dry-run，不自动归档。

## 限制

- 依赖 **Anytype Desktop ≥ 0.57.3 正在运行**，并开启本地 v2 API（默认 `http://127.0.0.1:31009`）；只有云端/移动端时不可用。旧版没有 `/v2/*`，只会 404。
- API 版本头为 `2025-11-08`。Desktop 升级可能改端点、字段或分页行为；升级后先跑 `anytype-wiki doctor` 和回归测试，不要假设兼容。
- 配对需要用户在 Desktop 里授权 4 位码；不能自动登录或绕过授权。
- `anytype_wiki.json` 含 API key，**不能提交或分享**；换机或换技能目录要重新配置，或用 `ANYTYPE_WIKI_CONFIG` 指向。
- prime-agent 的技能安装副本与源仓库是两份拷贝；更新需要手工同步。
- 多个空间且用户未指定时先问用户；空间按「用户点名 → 章程/类型匹配 → 唯一匹配才用 → 否则问用户」选择，不要只凭 `default_space_id` 落笔（详见 SKILL.md「选哪个空间」）。
- 写入以 PATCH ops 为单位，失败时不要盲目重试；先读回对象状态再决定下一步。
- 单用户本地工具，没有多 agent 并发写协调；同一对象并发修改可能互相覆盖。
- 上传/嵌入受 Anytype 空间权限和 Desktop 能力限制；大文件和特殊类型需实测。
- 本地 API 不可达时停手并请用户启动 Desktop；不做服务端可用性兜底。

## 来源

本技能由本机 prime-agent 技能目录归档入库；上游无外部仓库。
