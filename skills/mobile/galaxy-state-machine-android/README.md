# galaxy-state-machine-android

中国银河证券（com.galaxy.stock）总资产、资金余额、证券市值与个人养老金资产的 Android GUI 状态机；只读，不下单。

## 来源

本机自研（2026-12-14）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/galaxy-state-machine-android`。仓库副本与安装副本需手工同步。

## 触发

读取中国银河证券（com.galaxy.stock）总资产、资金余额、证券市值与个人养老金资产的 GUI 状态机技能。用于定位首页/资产全景/养老金页，处理登录墙；只读，不做交易委托。

## 文件

```
  fixtures/home.json
  fixtures/panorama.json
  fixtures/pension.json
  references/known-issues.md
  references/operations.md
  scripts/galaxy_state.py
  scripts/test_galaxy_state.py
SKILL.md
```
