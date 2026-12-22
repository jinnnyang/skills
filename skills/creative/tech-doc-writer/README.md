# tech-doc-writer

Write, review, and improve technical documents (技术文档, 设计文档, 操作手册, 故障报告, API文档). Use when users ask to write/draft/review/improve a technical document, create an RFC/ADR, write a runbook or operation guide, produce API docs, or create any structured technical writing deliverable. Audience-aware, evidence-based, with quality gates, a mechanical linter, and staleness detection (age against review cadence, not merely...

## 触发条件

- 任务符合 `SKILL.md` frontmatter 的 `description`（场景、关键词、禁用边界）时触发；执行前先读 [SKILL.md](SKILL.md) 的 Quick Reference / Workflow。

## 来源

| Field | Value |
|---|---|
| Origin | Vendored from [johnqtcg/awesome-skills](https://github.com/johnqtcg/awesome-skills) `skills/tech-doc-writer` @ commit `7c6e014`（2026-12-18）；2026-12-22 收编 |
| Author / License | john.q.tcg / MIT（`LICENSE` 随目录保留） |
| Vendored scope | 上游 `skills/tech-doc-writer/` 全目录（`SKILL.md`、`references/`、`scripts/`、tests 等原样带入） |
| Local modifications | 新增本 README 与 MIT `LICENSE` 副本；`SKILL.md` 仅在 frontmatter 追加 `license: MIT`，其余内容与脚本原样 |
