# qr-login-relay

把网站的扫码登录转发到纯文本聊天：用 ego-browser 从 canvas 取出二维码 payload，渲染成终端可扫的文本二维码，再跑后台 watcher 轮询到登录完成。适合用户看不到图片、或二维码在两条消息之间过期的情况。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-12），基于 ego-browser 的 `BarcodeDetector` 与 `qrcode`；无上游仓库。原目录与安装副本：`~/.prime/agent/skills/qr-login-relay`。仓库副本与安装副本需手工同步。

## 触发

当某个网站只提供 App 扫码登录、用户在当前聊天里看不到图片，或二维码反复过期需要持续补发时使用。

## 快速开始

```python
import sys; sys.path.insert(0, "<SKILL PATH>/scripts")
from text_qr import qr_text, qr_png, verify_png
text = qr_text(payload, theme="dark")   # 深色终端：浅色模块用白墨
open("/tmp/qr.txt", "w").write(text)
```

后台 watcher（在同一个 TaskSpace 里持续运行）：

```bash
ego-browser nodejs < "<SKILL PATH>/scripts/watch_login.mjs" > /tmp/watch.out 2>&1
```

`watch_login.mjs` 每 2 秒把 `{status, url, uuid, ts}` 写入 `/tmp/<site>_state.json`，检测 uuid 轮换，URL 离开登录页时写入已登录标记并退出。

## 文件

```
SKILL.md
scripts/text_qr.py       # payload → 终端文本二维码 / PNG，含静区与极性处理
scripts/watch_login.mjs  # 登录状态轮询，记录 uuid 轮换
requirements.txt         # qrcode[pil]
```

## 限制

- **文本优先**：图片附件可能到不了用户屏幕；二维码放进单独 fenced block，块内不放别的内容。
- **极性和宽度**：深色终端把浅色模块印成白墨；45 模块约 53 列，超宽会被客户端折行，折行就改用图片。
- **不刷新登录页**：读出 uuid 到用户扫码之间不要 reload，否则 uuid 失效。
- **不装解码库**：Chromium 自带 `BarcodeDetector`，不用 opencv/pyzbar。
- **二维码过期 ≠ 渲染错误**：uuid 会轮换，按 watcher 记录的最新值重发。
- **发送后立即等**：二维码有效期只有几分钟，消息里说明“刚生成、现在扫”，并提供一句“再发一次”的快捷路径。

## 验证

`qr_png()` 生成的 PNG 可在页面里用 `BarcodeDetector` 解码回原 payload；watcher 在登录跳转后退出并落状态文件。
