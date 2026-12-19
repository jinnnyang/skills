# Pinky 调用清单

厂商完整手册：`~/.agents/skills/pinky/SKILL.md`。本文件只记用法与错误处理。

## 典型流程

```text
phone_connect { task: "装 Termux 并确认能打开" }
phone_apps { query: "termux" }          # 看装了没有、准确名字
phone_launch { app: "Termux" }
phone_observe {}
phone_release { outcome: "done", summary: "..." }
```

## 安装流程（Android）

1. 把 APK 复制到 Pinky 的电脑侧目录：`%LOCALAPPDATA%\Pinky\files\<serial>\`（`phone_files { action: "list" }` 会打印路径）。
2. `phone_app { action: "install", paths: ["x.apk"], intent: "一句话说明用途" }`。
3. 返回 `approval_pending` 就原样重发并带 `approval_id`，直到 `settled` 或 `approval_denied`。
4. 核验：`adb shell pm list packages | grep <pkg>`（被策略拦的 App 不会出现在 `phone_apps`）。
5. 清理中转目录里的 APK。

## 错误对照

| 返回 | 含义 | 处理 |
|---|---|---|
| `approval_pending` | 等人点确认 | 原参数 + `approval_id` 重发；窗口约 25–45 秒 |
| `approval_denied` | 人拒绝了 / 超时 | 别换姿势重试；读 `note`，必要时问机主 |
| `blocked_by_policy` | 策略拒绝，`rule` 说明原因 | 换方式（例如机主同意的 adb 安装），或问机主 |
| `device_offline` | adb 掉了 | 先查：锁屏？金融 App 在前台？无线调试关了？线松了？ |
| `lease_held` | 另一个任务占着手机 | 先 `phone_release`，或等对方结束 |
| `scope_denied` | App 不在任务允许的名单 | 重连并给出准确名字 |
| `not_found` | ref 失效 | 重新 `phone_observe` 再点 |
| `uncertain` | 动作可能生效了 | 先 observe，禁止盲目重发 |

## 读屏与操作

- 屏幕是文本元素树：`[ref] role "label" @x,y`；动作返回 settle 后的差异（`+ - ~`）。
- `phone_read_list` 一次最多 30 屏；`phone_batch` 最多 50 步，遇非 settled 步骤会停。
- `phone_wait_for` 比反复 observe 省钱；`any: [...]` 可以同时等多种结果。
- 密码框、验证码：`phone_handoff` 交给机主，绝不猜。

## 会话与租约

- 一台手机同一时刻只服务一个任务。跨多个任务时每次都带 `device`。
- `phone_connect` 的首次连接会问机主；之后同一 agent 不再问。
- 结束时必须 `phone_release`，否则租约占着，其他会话进不来。

## 本轮补充（2026-12-18 实测）

- **真机屏**：`phone_connect {"task": "...", "own_screen": true, "read_only": true}`；机主要求全程真机屏，不走虚拟屏。
- **OCR 读屏**：`phone_observe {"ocr": true}` 返回 `ocr "文本" @x,y` 行；微信无障碍树为空时必须用。
  `phone_read_list` 调用时可加 `ocr: "auto"`，返回 `continuation: rl_...`，把 `continuation` 传回去继续读。
- **坐标点击**：OCR 出来的行没有 ref，用 `phone_tap {"x":…, "y":…, "intent":"…"}`。
- **小步滚动**：`phone_swipe` 不接受 `y1/y2`；用
  `phone_swipe {"from":{"x":600,"y":2000},"to":{"x":600,"y":1200}}`，或 `{"direction":"up"}` 整屏。
- **handoff 轮询**：`phone_handoff {"reason": "…"}`；若回 `approval_pending` + `approval_id`，原样带 `approval_id` 重发并
  `await asyncio.sleep(5)` 循环，直到 `settled`。用户刚拿回手机时会回 `user_took_over` → 直接再 `phone_handoff` 等交回。
- `phone_release` 回「Nothing to release」= 租约已过期，正常。
- 截图到磁盘要看：`adb -s <serial> exec-out screencap -p > tmp.png` + RapidOCR（Python 里 `subprocess`/`bash` 均可）。
