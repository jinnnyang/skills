# icbc-state-machine-android

工商银行（com.icbc）借记卡/社保卡余额与交易明细的 Android GUI 状态机；只读，不转账。

## 来源

本机自研（2026-12-14）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/icbc-state-machine-android`。仓库副本与安装副本需手工同步。

## 触发

读取工商银行（com.icbc）借记卡/社保卡余额与交易明细的 GUI 状态机技能。用于定位“我的/银行卡/账户详情/查询明细/财富”页面，读取各卡余额、银证转账记录和投资资产，处理登录墙与广告弹窗；只读，不做转账等写操作。

## 文件

```
  fixtures/accounts.json
  fixtures/detail.json
  fixtures/mine.json
  fixtures/statement.json
  references/known-issues.md
  references/operations.md
  scripts/icbc_state.py
  scripts/test_icbc_state.py
SKILL.md
```
