# fireflyiii-audit

Firefly III 独立只读审计：检查账户余额恒等式、净资产勾稽、交易结构、重复候选、投资市值变动分类、账务调整用途、凭证覆盖与风险红旗，输出 PASS/FAIL 报告。

## 来源

本机自研（2026-12-23）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/fireflyiii-audit`。仓库副本与安装副本需手工同步。

规则依据：中国内部审计协会第 1101 号、第 2103 号、第 2201 号；`fireflyiii-account` 的 PR14–PR20。参考材料：知乎问题 326483831 的 7 个回答整理（不作为规范依据）。

## 触发

当用户要求“审计账本”“复核记账”“独立检查 Firefly III”“查账本错误”“核对余额为什么对不上”“检查某笔交易是否记错”“月度审计”时使用。只读，不修改账本、不操作手机支付；建议由与记账执行者分离的独立会话或子代理运行。

## 文件

```
references/audit-rules.md
references/report-template.md
scripts/audit_ledger.py
SKILL.md
```
