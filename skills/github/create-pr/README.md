# create-pr

Create evidence-backed pull requests to the GitHub main branch with strict preflight, quality, and security gates. Use when users ask to create/submit/open/update a PR to main (including private repos), decide draft vs ready state, and provide reviewer-ready context for team review.

## 触发条件

- 任务符合 `SKILL.md` frontmatter 的 `description`（场景、关键词、禁用边界）时触发；执行前先读 [SKILL.md](SKILL.md) 的 Quick Reference / Workflow。

## 来源

| Field | Value |
|---|---|
| Origin | Vendored from [johnqtcg/awesome-skills](https://github.com/johnqtcg/awesome-skills) `skills/create-pr` @ commit `7c6e014`（2026-12-18）；2026-12-22 收编 |
| Author / License | john.q.tcg / MIT（`LICENSE` 随目录保留） |
| Vendored scope | 上游 `skills/create-pr/` 全目录（`SKILL.md`、`references/`、`scripts/`、tests 等原样带入） |
| Local modifications | 新增本 README 与 MIT `LICENSE` 副本；`SKILL.md` 仅在 frontmatter 追加 `license: MIT`，其余内容与脚本原样 |
