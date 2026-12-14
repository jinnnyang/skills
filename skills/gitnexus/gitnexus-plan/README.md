# gitnexus-plan

Use when you need a deep, implementation-ready engineering plan for a code change — built from GitNexus graph intelligence, statement-level PDG analysis, and targeted source verification, compact enough that an implementation agent can start without re-investigating. Also strengthens existing plans via Deepen mode. Examples: "/gitnexus-plan Add retry support to the ingestion pipeline", "/gitnexus-plan deepen docs/plans/PLAN.md", "plan this change using the knowledge graph".

| Field | Value |
|---|---|
| Origin | Bundled with the [GitNexus](https://github.com/abhigyanpatwari/GitNexus) npm 包（`gitnexus` 1.6.12，`skills/*.md`，上游无独立 LICENSE 文件，仓库许可 NOASSERTION——仅个人内部使用） |
| Installed copy | `~/.agents/skills/gitnexus/gitnexus-plan`（不在 skills CLI 锁文件中） |
| Re-synced | 2026-12-14（1.6.6 → 1.6.12） |
| Local modifications | 无（与上游 npm 包内置版逐字节一致） |

## 触发条件

- 需要一份可直接开工的深度实施计划（基于代码知识图谱、语句级 PDG 与源码核验）。
- 加固已有计划（Deepen 模式）。
