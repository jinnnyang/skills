---
name: wechat-ilink
description: 微信 iLink Bot 网关（wechat-ilink）的控制面。用于扫码登录/退出、启停桥接、查看状态和日志、把本地文件或图片发到用户微信。用户提到微信机器人、微信网关、微信桥接、wechat-ilink，或让你"发到我微信/发个文件给我"时使用。
---

# wechat-ilink

一个独立的微信 iLink Bot 网关：微信消息进入绑定的 Prime Agent 会话，回复发回微信；
文件、图片可以从本机发到用户微信。

## 入口

只有一个入口：

```python
await wechat_ilink.run("<action> [参数...]")
```

参数按 `shlex` 规则切分；路径含空格要加引号。

返回统一的信封：

```python
{"ok": bool, "action": str, "message": str, "data": {...}}
```

- `ok=False`：先看 `message`，不要重试同一个错误参数。
- 要给用户看的内容在 `message` 或 `data` 里，原样转述，不要补内部实现。
- 不要自己发明 action；未知 action 会返回能力表。

## 动作

| action | 调用示例 | 作用 | 副作用 |
| --- | --- | --- | --- |
| `status` | `status` | 登录状态、桥接进程、owner 会话、日志路径 | 只读 |
| `start` | `start --attach <会话 id>` | 后台启动桥接并绑定会话；不带 `--attach` 时用 `RLM_SESSION_ID`，或 `start --own-session` 用隔离会话 | 会接管旧 owner，网关常驻 |
| `stop` | `stop` | 停止桥接、释放 channel | 不动凭证 |
| `login` | `login` | 生成二维码并后台等待扫码 | 返回 `data.qr` |
| `login-status` | `login-status` | 查询扫码进度 | 只读 |
| `logout` | `logout` + `confirm=True` | 停止桥接并删除凭证 | 破坏性，必须先征得用户同意 |
| `logs` | `logs 100` | 最近日志 | 只读 |
| `send-text` | `send-text "任务完成了"` | 主动发一条文本到用户微信 | 用户可见，需用户要求 |
| `send-file` | `send-file "C:/tmp/报告.pdf" --name "周报.pdf"` | 把本地文件发到用户微信 | 用户可见，需用户要求 |
| `send-image` | `send-image "C:/tmp/截图.png"` | 把本地图片发到用户微信 | 用户可见，需用户要求 |
| `doctor` | `doctor` | 检查 prime-agent 与 ACP 握手 | 只读 |
| `help` | `help` | 能力表 | 只读 |

`start` 默认绑定当前会话（技能自动带上 `RLM_SESSION_ID`）；要绑别的会话就显式写
`start --attach <id>`。

## 常用流程

### 第一次接入

1. `status` — 看 `data.logged_in` 和 `data.bridge.alive`；
2. 未登录 → `login`，把 `data.qr` 原样发给用户，然后 `login-status` 轮询到 `confirmed`；
3. `start` — 微信消息从此进入当前会话；
4. 让用户给 bot 发一条消息验证往返。

### 发消息、文件或图片给用户

1. 用户必须至少发过一条微信消息（发送需要该聊天的 `context_token`）；
2. `send-text "文本"`、`send-file "<绝对路径>"` 或 `send-image "<绝对路径>"`；
3. 默认发给最近活跃聊天；多聊天时用 `--to <chat_id>`；
4. 读返回的 `message` 确认已发送。

### 排查

1. `status` — 进程是否活着、绑的是哪个会话；
2. `logs 100` — 看 `wechat_ilink_core.bridge` 的报错；
3. `doctor` — prime-agent 可执行文件和 ACP 握手；
4. 会话过期（`errcode -14`）→ 重新 `login`。

## 微信端命令

微信里只有四个命令，其他 `/...` 会被拒绝：`/help`、`/status`、`/stop`（仅 attach）、
`/model`（查看；`/model <provider/id>` 或 `/model <id>` 切换；`/model list` 列出）。
这是网关层行为，不需要 agent 处理；用户问起时照此回答。

## 规则

- **不要主动 `stop` 或 `logout`**，除非用户明确要求或正在排障；网关停了微信就收不到消息。
- `logout` 是破坏性操作：先向用户确认，再传 `confirm=True`。
- 二维码是终端文本，原样转发，不要改写或截断。
- `start` 是单写者：新进程会接管旧 owner；同一时间只有一个会话收微信消息。
- 网关是独立进程，不随会话退出；不要假设它会自己停。
- `send-text`/`send-file`/`send-image` 对用户可见：只在用户要求时调用，不要自作主张发消息或文件。
- 不要在回复里解释内部实现（daemon wire、CDN、AES），只说结果。

## 失败对照

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `wechat-ilink not found` | CLI 不在 PATH，也没有 `skill.json` | 让用户设置 `WECHAT_ILINK_BIN`，不要猜路径 |
| `还没有登录` | 凭证缺失或已删除 | `login` |
| `还没有聊天记录` / `缺少 context token` | 用户还没给 bot 发过消息 | 让用户先发一条，再发文件 |
| `会话不可用` | 绑定的 daemon 会话没开 | 让用户启动会话，或 `start --own-session` |
| `文件不存在` | 路径写错或用了相对路径 | 换成绝对路径 |

## MCP（可选）

宿主支持 MCP 时，可以运行 `wechat-ilink mcp`（stdio）。工具名与动作一一对应：
`wechat_status`、`wechat_start`、`wechat_stop`、`wechat_login`、`wechat_login_status`、
`wechat_logout`、`wechat_logs`、`wechat_send_text`、`wechat_send_file`、`wechat_send_image`、
`wechat_doctor`。
技能和 MCP 都调用同一个 CLI，状态一致，任选其一。

## 配置

- 状态目录：`~/.wechat-ilink`（凭证、`state.json`、媒体、日志）；
- CLI 解析顺序：`WECHAT_ILINK_BIN` → `~/.wechat-ilink/skill.json` 的 `binary` →
  `PATH` 里的 `wechat-ilink` → `~/.local/bin/wechat-ilink.exe`；
- 数据目录可用 `WECHAT_ILINK_HOME` 覆盖。
