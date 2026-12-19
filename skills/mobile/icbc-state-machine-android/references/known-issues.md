# 已知问题

## 接口限制
- 无个人余额 API；读屏。
- 他行卡只显示尾号，不显示余额。
- 社保卡默认隐藏余额，需点“点击查询”。

## 传输
- 点击偶发 `settle: timeout · no change`：重新 observe；两次无变化按 S_UNKNOWN。
- 桥接断开 `[Errno 22] Invalid argument`：重启 pinky_bridge.py。

## 环境
- 必须真机屏（own_screen: true）。
- 登录人工；指纹不可自动化。
- 广告弹窗（“全旅程广告”）会覆盖底部，先关闭。

## 修正记录
- 2026-12-14 初版：验证 我的/银行卡/明细/财富。
