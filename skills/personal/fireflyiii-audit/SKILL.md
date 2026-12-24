---
name: fireflyiii-audit
description: Firefly III 独立只读审计。用于检查账本完整性、余额恒等式、净资产勾稽、交易分类、重复交易、投资市值变动、账务调整、凭证覆盖和红旗项，并输出 PASS/FAIL 审计报告。当用户说“审计一下账本”“复核记账”“独立检查 Firefly”“账本查错”“余额为什么对不上”“检查这笔记得对不对”“月度审计”时使用；审计员只读，不修改账本、不操作手机支付。
---

# Firefly III 独立审计（只读）

本技能是 `fireflyiii-admin`（操作层）和 `fireflyiii-account`（记账判断层）之外的第三个角色：**独立、只读的审计员**。它只读取数据、形成结论，不负责修账、不负责执行写入。

## 硬规则

1. **只读**：只允许 GET。禁止 POST/PUT/PATCH/DELETE，禁止修改账户、交易、备注、分类、标签、预算、期初、附件，禁止操作手机支付。
2. **独立**：不要由刚完成记账的同一个执行者自我审核。优先用新开的只读会话或独立子代理；审计员必须直接读取 Firefly API/快照，不只看记账者写的摘要。
3. **不替用户决定**：发现分录错误只报告和给修正建议；修正决定交给 `fireflyiii-account`，写入交给 `fireflyiii-admin`。
4. **不编结论**：没有外部原始证据时，只能说“账面内部一致性通过”，不能声称“真实完整性通过”。
5. **只报证据**：每个发现要写规则 ID、交易组/分录 ID、金额、事实、证据来源。不要做无依据的推断。

## 0. 依赖与配置

- 需要 `fireflyiii-admin` 的配置（`~/.prime/agent/fireflyiii-admin/config.json` 或 `FIREFLY_III_CONFIG`）和 `scripts/ff.py`。
- 本技能脚本自动查找同级的 `fireflyiii-admin/scripts/ff.py`，也可用 `--ff-py` 指定。
- Python 3.10+。脚本只使用标准库。
- 如果配置或 Firefly API 不可用，直接报告“无法审计”，不要猜测数据。
- `<PY>` 代表已验证能打印版本的解释器（如 `~/.prime/agent/kernel-venv/Scripts/python.exe`）。Windows 先试 `python -V`；失败则用绝对路径。

## 1. 执行

先定范围和期间（默认最近 30 天；全账审计建议覆盖所有交易，摘要期间按用户需要给）。脚本会全量拉取账户和所有交易（`type=all`，含期初余额账），`FRA-01` 检查当前全账；`--start/--end` 控制 summary 期间，`FRA-02` 重放截至 `--end` 的账户余额后再比较。

```bash
<PY> "<SKILL_DIR>/scripts/audit_ledger.py" --start 2026-11-01 --end 2026-12-24
```

常用参数：

```text
--materiality 1000   重要性阈值（默认 1000 元；结构检查始终全量）
--snapshot FILE      读取已保存的快照，不访问 API
--save-snapshot FILE 保存本次只读快照
--json               输出机器可读结果
--ff-py PATH         指定 fireflyiii-admin/scripts/ff.py
--config PATH        指定 Firefly 配置
```

脚本的所有请求都走 `get_only()` 包装，固定为 `GET`；源码中没有写入方法。不要把快照或审计结果提交进仓库；快照是明文金融数据，用完建议删除或限制访问。

## 2. 如何解读输出

- **PASS**：没有 P0/P1；P2 只是提示项，不阻断通过。退出码 `0`。
- **FAIL**：存在 P0 或 P1；必须先处理或取得用户确认后才可视为通过。退出码 `3`。
- 参数/脚本错误：`1`；配置或连接错误：`2`；HTTP/分页错误：`4`。
- `FRA-*` 规则定义、严重级别和人工复核范围见 `references/audit-rules.md`。
- 报告格式见 `references/report-template.md`。
- 机器脚本只覆盖可自动化的全量检查；**人工/代理复核**仍必须执行：
  - 所有 P0/P1 发现；
  - 所有大额 `账务调整`、`收入/对账调整`、期初变更；
  - 所有投资市值变动、资产重估/折旧/减值；
  - 所有车贷/房贷本金与利息拆分；
  - 群收款、代垫、报销、亲友借款等容易误记收入/支出的交易；
  - 证据样本：至少抽查高金额、异常金额、缺失凭证的交易。

## 3. 外部证据与完整性

如果用户要求“完整审计”或“核对真实性”，必须另行读取原始证据：银行/支付 App 余额与明细、对账单、发票/截图附件、账户备注。优先按 `firefly-monthly-reconcile` 的余额链和账户口径核对。没有外部证据时，在报告中写“仅完成账面审计，外部完整性未验证”。

## 4. 输出与后续

1. 输出 `PASS` 或 `FAIL` 结论，附覆盖范围、快照时间、限制、发现表。
2. 把建议修正清单交给 `fireflyiii-account` 判断，再由 `fireflyiii-admin` 写入。
3. 审计员不自己写入；如用户要求修复，另起执行会话并在修复后重新审计。

## 参考

- `references/audit-rules.md` — 规则、严重级别、断言映射与人工复核清单
- `references/report-template.md` — 审计报告模板
- 规则依据：中国内部审计协会第 1101 号（独立客观）、第 2103 号（审计证据相关性/可靠性/充分性）、第 2201 号（风险导向）；`fireflyiii-account` 的 PR14–PR20。知乎问题 326483831 的 7 个回答仅作为参考材料，不作为规范依据。
