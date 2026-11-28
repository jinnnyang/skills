# github-issue-to-pr

Carry a GitHub issue to a verified PR with honest CI state.

| Field | Value |
|---|---|
| Origin | Rewritten from the Hermes Agent bundled `github` skill（Ben Barclay (benbarclay) / Nous Research，MIT，v2.0.0，本地 `%LOCALAPPDATA%/hermes/hermes-agent/skills/software-development/github`）——把宽泛 GitHub 技能聚焦为 issue→PR 单一工作流 |
| Author / License | frontmatter: Ben Barclay (benbarclay), Hermes Agent / MIT |
| Installed copy | `~/.agents/skills/github/github-issue-to-pr` |
| Local modifications | SKILL.md 重写聚焦（上游含 scripts/templates/references，重写版未带入） |

## 触发条件

- 用户要求把某个 GitHub issue 做成通过验证的 PR（"修 issue #123 并开 PR"、"实现这个 feature request"、"bug 从 issue 到 CI 变绿"）。
- 不适用：审查已存在的 PR，或无需改代码的问答。
