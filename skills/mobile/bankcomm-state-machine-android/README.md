# bankcomm-state-machine-android

交通银行（com.bankcomm.Bankcomm）借记卡与信用卡余额/待出账单的 Android GUI 状态机；只读，不转账不还款。

## 来源

本机自研（2026-12-14）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/bankcomm-state-machine-android`。仓库副本与安装副本需手工同步。

## 触发

读取交通银行（com.bankcomm.Bankcomm）借记卡与信用卡余额/待出账单的 GUI 状态机技能。用于定位“我的/账户查询/信用卡”页面、读取总资产与待出账单、处理登录墙和风险测评弹窗；只读，不做转账还款等写操作。

## 文件

```
  fixtures/accounts.json
  fixtures/credit.json
  fixtures/mine.json
  references/known-issues.md
  references/operations.md
  scripts/bankcomm_state.py
  scripts/test_bankcomm_state.py
SKILL.md
```
