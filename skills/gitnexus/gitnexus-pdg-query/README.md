# gitnexus-pdg-query

Use when querying or extending GitNexus's PDG control/data-dependence surface (the `pdg_query` MCP tool, CDG/REACHING_DEF edges), or reasoning about "what controls X" / "where does Y flow" / guard clauses. Examples: "what guards this statement?", "trace this variable within the function", "why is the pdg_query result empty?", "add a CDG query".

| Field | Value |
|---|---|
| Origin | Bundled with the [GitNexus](https://github.com/abhigyanpatwari/GitNexus) npm 包（`gitnexus` 1.6.12，`skills/*.md`，上游无独立 LICENSE 文件，仓库许可 NOASSERTION——仅个人内部使用） |
| Installed copy | `~/.agents/skills/gitnexus/gitnexus-pdg-query`（不在 skills CLI 锁文件中） |
| Re-synced | 2026-12-14（1.6.6 → 1.6.12） |
| Local modifications | 无（与上游 npm 包内置版逐字节一致） |

## 触发条件

- 查 GitNexus 的 PDG 控制/数据依赖（`pdg_query`、CDG/REACHING_DEF 边），或判断「谁控制这条语句」「这个变量流到哪」。
- 扩展 PDG 查询、排查 pdg_query 结果为空。
