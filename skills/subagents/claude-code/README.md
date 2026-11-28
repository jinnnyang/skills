# claude-code

Delegate coding to Claude Code CLI: features, PRs, code review workflows.

## When to use

- When the user asks to delegate coding work (features, PRs, code review) to Claude Code CLI.

| Field | Value |
|---|---|
| Origin | Vendored from the Hermes Agent bundled skill library (commit f5ec6a0 ingest; folder renamed `meta` → `subagents` since) |
| Upstream | `%LOCALAPPDATA%/hermes/hermes-agent/skills/autonomous-ai-agents/claude-code` |
| Author / License | Hermes Agent + Teknium / MIT |
| Local modifications | Frontmatter only: `version`/`author`/`platforms` moved under `metadata:` for agentskills.io spec compliance (quick_validate). Content otherwise identical |
| | 2026-10-23: added `Background Mode (--bg)` section, merged from mattpocock/skills `claude-handoff` (that standalone skill deleted as redundant) |

## Sync notes

Upstream is updated by `hermes update`. The two copies already differ slightly
(SKILL.md frontmatter shape); re-diff before re-syncing.

