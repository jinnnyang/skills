# gitnexus-impact-analysis

Use when the user wants to know what will break if they change something, or needs safety analysis before editing code. Examples: "Is it safe to change X?", "What depends on this?", "What will break?"

| Field | Value |
|---|---|
| Origin | Bundled with the [GitNexus](https://github.com/abhigyanpatwari/GitNexus) npm 包（`gitnexus` 1.6.12，`skills/*.md`，上游无独立 LICENSE 文件，仓库许可 NOASSERTION——仅个人内部使用） |
| Installed copy | `~/.agents/skills/gitnexus/<name>`（不在 skills CLI 锁文件中） |
| Ingested | 2026-11-28 |
| Re-synced | 2026-12-14（1.6.6 → 1.6.12） |
| Local modifications | 无（与上游 npm 包内置版逐字节一致） |

## 触发条件

- 用户想知道改某处会不会破坏别的（变更安全分析）。
