# 状态模型

## 优先级（从高到低）

1. S_RECORDING_BLOCK — 安全拦截
2. S_LOGIN — 登录墙
3. S_MODAL — 阻塞弹窗
4. S_NOT_RUNNING
5. S_HOME / S_MINE / S_ASSETS
6. S_UNKNOWN

先判拦截和登录，再判内容。顺序写进 `classify()`，文档与代码一致。

## 信号来源

- 结构：`phone_observe` 返回的 `button`/`text`/`list` 标签（真机部分可用）。
- 像素：`phone_observe {"ocr":true}` 的 `ocr "..." @x,y`。
- 应用：`screen ... app: 网商银行 (com.mybank.android.phone)`。
- 包名：`com.mybank.android.phone`。

## 各状态判定片段

| 状态 | 必须出现 | 不能出现 |
|---|---|---|
| S_RECORDING_BLOCK | `检测到您正在` 或 `共享`/`录制屏幕` | — |
| S_LOGIN | `登录` + (`密码` or `指纹` or `刷脸` or `手机号`) | 底部四个 tab |
| S_MODAL | `关闭` or `知道了` or `以后再说`，且背景被遮挡 | 正常 tab 可点 |
| S_HOME | `总资产` 且 (`我的` 或 `余利宝`) | `我的资产(元)` |
| S_MINE | `资产总览` 或 `我的福利` | `资产分布` |
| S_ASSETS | `资产分布` and (`余利宝` or `周利宝`) | — |

## 观察顺序

1. `phone_observe {}` 取 app/包名，判断是否前台。
2. 不在前台 → S_NOT_RUNNING。
3. OCR 一次，跑 classify。
4. 只执行该状态允许的一个动作。
5. 动作后重新 observe，确认状态迁移；未迁移 → S_UNKNOWN。

## 截图规则

- S_UNKNOWN、S_RECORDING_BLOCK、首次进入资产页时截图确认。
- 截图走真机：`adb exec-out screencap` 或 Pinky 截图；不看虚拟屏。
- 截图只保留最后一次，任务结束删除。
