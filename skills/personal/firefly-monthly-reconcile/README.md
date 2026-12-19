# firefly-monthly-reconcile

Firefly III 月度对账 SOP：逐账户比对手机 App 余额与账本 `current_balance`，归因差额、补录或记对账调整，输出对平清单与待确认问题。

## 来源

本机自研（2026-12-19）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/firefly-monthly-reconcile`。仓库副本与安装副本需手工同步。

## 触发

Firefly III 月度对账（“同步这个月的经济情况”）SOP：从上次对账日到今天，逐账户在手机 App 上读余额和明细、与账本 current_balance 比对，用余额链/汇总校验，补录漏账或记对账调整，最后给出对平清单和待确认问题。当用户说“同步这个月”“对账”“把手机上的钱核一下”“月度结算”“全账户再对一遍”时使用；依赖 fireflyiii-admin / fireflyiii-account / use-phone 和各 *-state-machine-android 技能。

## 文件

```
  references/report-template.md
SKILL.md
```
