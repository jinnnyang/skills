# gitnexus-lfg

Use when the user wants the GitNexus engineering pipeline run end-to-end on a task: gitnexus-plan (plan depth chosen up front), a blocking gate to execute with gitnexus-work or stop, finishing with a gitnexus-review of the result. Examples: "/gitnexus-lfg Add retry support to the ingestion pipeline", "run the gitnexus pipeline on this", "plan, build and review this feature".

| Field | Value |
|---|---|
| Origin | Bundled with the [GitNexus](https://github.com/abhigyanpatwari/GitNexus) npm 包（`gitnexus` 1.6.12，`skills/*.md`，上游无独立 LICENSE 文件，仓库许可 NOASSERTION——仅个人内部使用） |
| Installed copy | `~/.agents/skills/gitnexus/gitnexus-lfg`（不在 skills CLI 锁文件中） |
| Re-synced | 2026-12-14（1.6.6 → 1.6.12） |
| Local modifications | 无（与上游 npm 包内置版逐字节一致） |

## 触发条件

- 让 GitNexus 工程流水线端到端跑一个任务：plan → work → review。
- 用户说「用 gitnexus 流水线做这个」「plan, build and review」。
