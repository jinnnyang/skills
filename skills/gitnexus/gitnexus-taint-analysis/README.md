# gitnexus-taint-analysis

Use when working on, reviewing, or extending GitNexus's CFG/taint/PDG subsystem (the `--pdg` layers), or when reasoning about source→sink data-flow findings. Examples: "How does taint analysis work here?", "Why didn't explain find this flow?", "Add a new sink/source", "Review the interprocedural taint code".

| Field | Value |
|---|---|
| Origin | Bundled with the [GitNexus](https://github.com/abhigyanpatwari/GitNexus) npm 包（`gitnexus` 1.6.12，`skills/*.md`，上游无独立 LICENSE 文件，仓库许可 NOASSERTION——仅个人内部使用） |
| Installed copy | `~/.agents/skills/gitnexus/gitnexus-taint-analysis`（不在 skills CLI 锁文件中） |
| Re-synced | 2026-12-14（1.6.6 → 1.6.12） |
| Local modifications | 无（与上游 npm 包内置版逐字节一致） |

## 触发条件

- 审查或扩展 GitNexus 的 CFG/taint/PDG 子系统（`--pdg` 各层），或解释 source→sink 数据流结论。
- 排查 taint 分析漏报、增加 source/sink。
