---
name: use-phone
description: Operate the user's real phone — read the screen, tap, type, open apps, install APKs, move files, check USB/Wi-Fi debugging — through Pinky's phone_* MCP tools, adb, or Termux SSH. Use when a request mentions 手机 / 用我手机 / 手机上看看 / 装到手机 / 卸载 / 传文件 / 截图 / Pinky / adb, or when a task needs a real device rather than an emulator. Android is covered fully; iPhone is a placeholder until a device is connected.
---

# 用手机做事

手机是真实设备，不是模拟器：每个动作都落在机主看得见的屏幕上，机主可以随时接管。先选对通道，再动手。

## 开工前 30 秒检查

1. 手机在线吗？`adb devices -l`（USB），或用 Pinky `phone_connect` 试一下。
2. 屏幕亮着且已解锁？不少 ROM 锁屏就断 adb。
3. 前台没开着金融/支付类 App？它们会切断 USB 调试（见「已知坑」）。
4. 要装包或搬大文件？数据线插上了吗（无线传输很慢）。
5. Pinky 在运行吗？它独占本机 `127.0.0.1:5037`。

## 先选通道

| 要做的事 | 走哪条 |
|---|---|
| 看/点/输入 App 界面、读列表、截图、等加载 | Pinky `phone_*` |
| 装 APK、推/拉文件、批量核验、`pm list` / `dumpsys` | adb |
| 跑命令、装 sshd、常驻脚本 | Termux ssh（默认端口 8022） |
| 行情、账户、订单等结构化数据 | 电脑客户端或公开接口；不要指望自动化金融 App |
| 抓某个 App 的请求、看崩溃日志 | Pinky `phone_traffic` / `phone_logs` |

判据：**要「看见并操作界面」走 Pinky；要「确定性和速度」走 adb。**

**默认先 Pinky。** adb 只做只读状态查询（`adb devices`、`pm list packages`、`dumpsys battery` 之类）；**不要用 adb 截图/点屏代替 Pinky**（机主要求看 Pinky 的每一步，也方便随时接管），更不要手动 `adb kill-server`/`start-server`（Pinky 独占 5037，会掉线）。银行、券商、支付类 App 一律走 Pinky 真机屏。

## Pinky 通道

厂商手册在 `~/.agents/skills/pinky/SKILL.md`，调用前先读它。这里只留最容易踩的几条：

- `phone_connect` 开一个任务，名字写成机主能看懂的一句话；结束 `phone_release`。
- 装新 App 时**不要传 `apps`**：名字还不存在，连上反而被限制。装完再连一次并给出准确名字。
- 只读任务加 `read_only: true`；要操作界面就别加。
- `approval_pending` → 用**完全相同的参数 + `approval_id`** 重发，窗口约 25–45 秒；安装一次一个，别并发。
- 被策略拦住的 App（银行、钱包、密码管理器）不出现在 `phone_apps`；`phone_launch` 会问机主，`phone_app install` 直接 `blocked_by_policy`。
- 读屏优先 `phone_observe`；长列表用 `phone_read_list`；等加载用 `phone_wait_for`；连续操作打包进 `phone_batch`。
- 真机屏：`phone_connect {"own_screen": true, ...}`——机主明确只许真机屏（银行/券商 App 本来就拦虚拟屏）。
- 没有无障碍树的 App（微信等）加 OCR：`phone_observe {"ocr": true}`（会带 `[x,y]` 坐标）；`phone_read_list` 也接受 `ocr: "auto"`。看不到树不是失败。
- 坐标点击：`phone_tap {"x": 600, "y": 583, "intent": "..."}`；带 `ref` 的按 ref 点（树/OCR 刷新后 ref 会失效 → 重新 observe）。
- 小步滚动：`phone_swipe` **没有 `y1/y2`**；小距离用 `from: {"x":600,"y":2000}` / `to: {"x":600,"y":1200}`，整屏用 `direction`。
- `phone_handoff {"reason": "..."}`：需要机主登录/验证码/指纹时发；返回 `approval_pending` 就带 `approval_id` 原样重发轮询；返回 `user_took_over` 是机主刚接管 → 再 `phone_handoff` 等他交回。
- `phone_release` 回「Nothing to release」= 租约已经过期，正常，不用管。

## adb 通道

- 始终用 PATH 里那一个 adb。Pinky 在跑时**绝不** `kill-server`、也不换版本，否则设备反复掉线、镜像每秒重试、屏幕闪。
- 中文或带空格路径先复制到 ASCII 目录再安装。
- 安装：`adb -s <serial> install -r <apk>`；核验：`adb shell pm list packages | grep <pkg>`、`adb shell dumpsys package <pkg> | grep versionName`。
- 传输阈值：无线 adb 的 bulk 传输实测约 100 KB/s，超过 5 MB 的文件走 USB。
- 权限边界：密码、验证码、支付一律交给机主；金融类 App 的安装只有在机主明确同意后才用 adb。

## iPhone（占位）

本机尚未接入 iPhone。已知约束和接入路径见 `references/ios.md`。

## 已知坑

- **金融/支付 App 在前台 → 系统关闭 USB 调试**：`adb devices` 变空，Pinky 报 `device_offline`；关掉 App 后几十秒恢复。别当成线松了，也别试图绕过。
- **锁屏**：部分 ROM（vivo OriginOS 等）锁屏即断 adb，需要解锁并重新允许 USB 调试。
- **无线调试会自己关**：重启、切 Wi-Fi 后常见；重开开发者选项里的「无线调试」。
- **伴侣 App 没装**：Pinky 只能用手机主屏，读屏约 2 秒；装了可后台虚拟屏，约 70 ms。装它走 USB。
- **被拦 App 查不到**：`phone_apps` 不列出 blocked 应用，装完用 adb 核验。
- **微信没有无障碍树**：`phone_observe` 只有 `[1] button`；一律加 `ocr: true`。
- **银行 App 开屏广告/版本弹窗**：启动后先 `phone_observe`；有「关闭」「暂不升级」就点一次（浙里办曾弹「发现新版本」→ 点 `暂不升级`）。
- **OCR 读金额**：`一`/`t` 常是负号；`1 2 月` 是带空格的日期；先归一化再解析。

## 收尾

- `phone_release` 释放租约；删掉电脑侧中转目录里的临时 APK。
- 安装类任务报告：包名、版本、首次安装时间。
- 改动过系统设置（调试开关、代理）就恢复原状。

## 参考

- `references/devices.md` — 设备清单模板与本机示例
- `references/pinky.md` — Pinky 调用清单与错误处理
- `references/adb.md` — 常用命令与排障
- `references/ios.md` — iPhone 接入占位
