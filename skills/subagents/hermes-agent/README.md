# hermes-agent

Use, configure, theme, extend, and orchestrate Hermes Agent itself; references cover CLI, plugins, providers, security, Windows quirks.

## When to use

- When the user wants to use, configure, theme, extend, or orchestrate Hermes Agent itself.

| Field | Value |
|---|---|
| Origin | Vendored from the Hermes Agent bundled skill library (commit f5ec6a0 ingest; folder renamed `meta` → `subagents` since) |
| Upstream | `%LOCALAPPDATA%/hermes/hermes-agent/skills/autonomous-ai-agents/hermes-agent` |
| Author / License | Hermes Agent + Teknium / MIT |
| Local modifications | Frontmatter moved under `metadata:` for agentskills.io spec compliance (quick_validate); SKILL.md 增补 external-agent-delegation 引导段与 tags；`references/troubleshooting.md`、`references/windows-quirks.md` 为本机扩展版（中文 Windows/GBK、插件配置 bootstrap 排错等，上游无对应内容） |

## Sync notes

Upstream is updated by `hermes update`. The two copies already differ slightly
(SKILL.md frontmatter shape); re-diff before re-syncing.

