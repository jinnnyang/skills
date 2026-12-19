# mybank-state-machine-android

网商银行（com.mybank.android.phone）余利宝、周利宝、活期余额的 Android GUI 状态机；只读。

## 来源

本机自研（2026-12-14）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/mybank-state-machine-android`。仓库副本与安装副本需手工同步。

## 触发

读取网商银行（com.mybank.android.phone）余额的 GUI 状态机技能。用于在 Android 手机上定位首页/我的/资产总览，读取余利宝、周利宝、活期等余额，处理登录墙、录屏拦截和未知页面；只读，不做转账等写操作。

## 文件

```
  fixtures/assets.json
  fixtures/home.json
  fixtures/mine.json
  references/known-issues.md
  references/operations.md
  references/state-model.md
  scripts/mybank_state.py
  scripts/test_mybank_state.py
SKILL.md
```
