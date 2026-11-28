# codexhost-delegation

Delegate tasks to other coding agents, or read and follow up on existing external agent sessions. Use when the user asks another agent (including @agent) to independently perform a task, or asks to view a specified external session's content, progress, or results, send follow-up messages, wait, or cancel a task. Not for recapping the current conversation, discussing or configuring agents, or role-playing.

| Field | Value |
|---|---|
| Origin | 自研，针对本地安装的 [CodexHost](https://github.com/BytePioneer-AI/codex-host) CLI（`@codexhost/cli` 0.9.1，2026-11-28 在役）编写；未见于上游仓库 |
| Author / License | jinnnyang / MIT（仓库默认） |
| Installed copy | `~/.agents/skills/codexhost-delegation`（不在 skills CLI 锁文件中，本地迭代 version 7） |
| Local modifications | 无（原本体） |

## 触发条件

- 用户要求把任务委托给其他编码代理（含 @agent），或查看/跟进某个外部会话的内容、进度、结果。
- 用户要求向外部会话发后续消息、等待或取消任务。不适用于总结当前对话或配置代理。
