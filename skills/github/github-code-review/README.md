# github-code-review

Review PRs and local changes: diff strategies, checklists (debug statements, secrets, conflict markers), structured output format.

## When to use

- Reviewing PRs on GitHub via gh/REST: diffs, inline comments. For local changes since a fixed point, use engineering/code-review instead.

| Field | Value |
|---|---|
| Origin | Original work, authored in-repo |
| Inspired by | Hermes Agent bundled `github` skill (`%LOCALAPPDATA%/hermes/hermes-agent/skills/software-development/github`, author Ben Barclay / Nous Research, MIT) — topic overlap, but content independently written; no code/text copied |
| Author / License | Hermes Agent frontmatter convention / MIT |

## For developers

Works pre-push (local diff) and on PRs via `gh pr diff`.

