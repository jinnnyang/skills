# 已知问题

## 接口限制
- 无个人余额 API；只能读屏。
- 借记卡“总资产”已包含“信用卡资金户”（溢缴款），不要重复计。

## 传输
- 点击偶发 `settle: timeout · no change`：重新 observe；连续两次无变化按 S_UNKNOWN。
- 桥接断开表现为 `[Errno 22] Invalid argument`，重启 pinky_bridge.py 后重连。

## 环境
- 银行 App 必须真机屏（own_screen: true）。
- 登录需要人工；指纹/刷脸不可自动化。
- 风险测评过期弹窗会在点图标时拦截，先取消。

## 修正记录
- 2026-12-14 初版：验证 我的/账户查询/信用卡待出账单。
