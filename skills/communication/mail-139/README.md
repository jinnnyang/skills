# mail-139

139 邮箱（中国移动）的 IMAP/SMTP 收发技能：列文件夹、列信、搜索、读信、下载附件、发信（纯文本/HTML/附件）。用于 `jinnyang@139.com`。

## 触发条件

- 用户提到 `jinnyang@139.com`、139 邮箱、中国移动邮箱。
- 要求查看、搜索、读取 139 邮箱邮件，或用 139 邮箱发信 / 发附件。

| Field | Value |
|---|---|
| Origin | 自研（原创实现，2026-12-14；为绕过 139 旧 TLS 而写） |
| Author / License | jinnnyang / MIT（仓库默认） |
| Installed copy | `~/.agents/skills/mail-139`（prime-agent 实际加载的副本；入库后以本仓库为源，更新需双向手工同步） |
| Ingested | 2026-12-14 |
| Runtime tier | B 内联脚本：`scripts/mail139.py`，仅用 Python 标准库 |

## 要点

- 139 的 IMAP 证书 / DH 参数过旧，rustls 客户端（himalaya）握手失败；脚本用 Python `ssl` + `SECLEVEL=1`。
- 中文文件夹名按 IMAP modified UTF-7 编解码（已发送、草稿箱等）。
- 发信自动补 `Date` / `Message-ID`，并 APPEND 一份到「已发送」。
- 凭据：`C:/Users/jinnn/.secrets/mail139.json`（email + 客户端授权码），ACL 仅当前用户，不入库。

## 验证

2026-12-14 实测：`check` 登录成功；`list` / `search` / `read` 通过；自发自收带附件邮件 1 封，附件落盘成功。
