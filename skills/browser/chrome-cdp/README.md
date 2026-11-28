# chrome-cdp

Interact with local Chrome browser session (only on explicit user approval after being asked to inspect, debug, or interact with a page open in Chrome)

| Field | Value |
|---|---|
| Origin | Vendored from [pasky/chrome-cdp-skill](https://github.com/pasky/chrome-cdp-skill)（`skills/browser/chrome-cdp`，commit `4268904`） |
| Author / License |  Pascal Pertosa (pasky) / MIT（上游仓库 MIT；未随目录附带 LICENSE 文件） |
| Installed copy | `~/.agents/skills/browser/chrome-cdp`（skills CLI 锁文件 `.skill-lock.json` 记录，2026-08-27 安装） |
| Local modifications | 无 |

## 触发条件

- 需要检查、调试或操作用户本地 Chrome 里打开的页面（只在用户明确同意后连接）。
- 用户要求读取页面内容、执行 JS、截图或自动化 Chrome 会话。
