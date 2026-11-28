# git-guardrails-claude-code

Set up Claude Code hooks to block dangerous git commands (push, reset --hard, clean, branch -D, etc.) before they execute. Use when user wants to prevent destructive git operations, add git safety hooks, or block git push/reset in Claude Code.

| Field | Value |
|---|---|
| Origin | Vendored from [mattpocock/skills](https://github.com/mattpocock/skills) v1.3.2（`misc/git-guardrails-claude-code`），与上游逐字节一致 |
| Author / License | Matt Pocock / MIT（LICENSE 随目录保留） |
| Local modifications | 剔除 `agents/openai.yaml`（Codex UI 元数据） |

## 触发条件

- 用户想给 Claude Code 配 hooks，在 push、reset --hard、clean、branch -D 等危险 git 命令执行前拦截。
- 用户要求 git 安全防护、防误操作。
