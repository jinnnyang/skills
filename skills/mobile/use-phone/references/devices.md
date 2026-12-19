# 设备清单

## 模板

每台设备一行，不要写密码和令牌。新增设备时补全：

| 名称 | 平台 | 接入方式 | 标识 | 备注 |
|---|---|---|---|---|
| <hostname> | Android/iOS | USB / Wi-Fi / Tailscale / ssh | adb serial / tailnet 名 / 端口 | ROM 特性、已知限制 |

排查顺序：物理连接 → 解锁亮屏 → 调试开关 → 系统策略（金融 App）→ 伴侣 App。

## 本机现有（可删）

| 名称 | 平台 | 接入 | 标识 | 备注 |
|---|---|---|---|---|
| PZ261A | Android 16（StepOS） | USB 优先 | `ZYPZ261A01M6AA000PJ` | 有智能体安全中心；金融 App 会掐 USB 调试；伴侣 App 已装（2026.1213.9，2026-12-14）→ 后台虚拟屏可用，实测读屏 0.01–0.3 s |
| V2527A | Android 16（OriginOS） | Tailscale / ssh | `vivo-v2527a`，ssh 8022 | Termux + prime-agent 常驻；平时离线；锁屏断 adb |

## 能力差异

- 有伴侣 App：Pinky 可用后台虚拟屏，读屏约 70 ms，主屏可锁。
- 无伴侣 App：任务占用主屏，读屏约 2 秒，机主能直接看到 agent 在做什么。
- 有 root：adb 限制可以改，但会削弱支付类 App 的安全模型，默认不做。
