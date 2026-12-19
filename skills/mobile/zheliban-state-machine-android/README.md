# zheliban-state-machine-android

浙里办（com.hanweb.android.zhejiang.activity）住房公积金余额的 Android GUI 状态机（免人脸路径，含隐藏金额眼睛按钮与 2/2 滑动）；只读查询。

## 来源

本机自研（2026-12-15）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/zheliban-state-machine-android`。仓库副本与安装副本需手工同步。

## 触发

读取浙里办（com.hanweb.android.zhejiang.activity）住房公积金账户余额的 GUI 状态机技能。用于走“公积金 → 住房公积金 → 账户余额”免人脸路径，读取一般住房公积金与住房补贴(按月)两张卡片，处理隐藏金额的眼睛按钮和 2/2 滑动；只读查询。

## 文件

```
  fixtures/gjj.json
  fixtures/home.json
  fixtures/housing.json
  fixtures/housing2.json
  references/known-issues.md
  references/operations.md
  scripts/test_zheliban_state.py
  scripts/zheliban_state.py
SKILL.md
```
