---
name: firefly-monthly-reconcile
description: Firefly III 月度对账（“同步这个月的经济情况”）SOP：从上次对账日到今天，逐账户在手机 App 上读余额和明细、与账本 current_balance 比对，用余额链/汇总校验，补录漏账或记对账调整，最后给出对平清单和待确认问题。当用户说“同步这个月”“对账”“把手机上的钱核一下”“月度结算”“全账户再对一遍”时使用；依赖 fireflyiii-admin / fireflyiii-account / use-phone 和各 *-state-machine-android 技能。
---

# 月度对账（Firefly III）

用户说「同步这个月的经济情况」= 把上次对账日到今天的所有账户余额与流水，和 Firefly 账本对齐。

## 依赖与准备

- `fireflyiii-admin`：查询余额、写交易、改期初（`references/operations.md` §11 有对账专节）
- `fireflyiii-account`：判断一笔差额该记成什么
- `use-phone` + 各 `*-state-machine-android`：读手机 App（`own_screen: true` + OCR）
- 命名口径：`~/agent-context/context/<机器>/firefly-ledger.md`
- 凭证：`~/.prime/agent/fireflyiii-admin/config.json`（或技能目录 config.json）

## 0. 定范围

1. 找上次对账：看账户 `notes` 里的日期；`GET /api/v1/transactions?start=...&end=今天` 看最后一笔是哪天；上一轮会话在 `~/.prime/agent/sessions/*.jsonl`（搜「对账」）。
2. 确认这次只补「上次之后」的流水，还是全账户重核余额。
3. 是否要月度简报（收支/分类/预算/净资产）。
4. 待用户确认的固定问题：范围、哪些账户跳、新出现的小账户（养老金、黄金等）要不要建户。

## 1. 列账户清单

`GET /api/v1/accounts`（分页，type 里筛 asset / liability）→ 名 / `current_balance`（字符串，`float()`）/ `notes`。

按「能不能从手机读到」分三类：

- **App 可读**：银行卡、信用卡、支付宝、微信、网商、公积金、券商、预付券
- **无 App / 物理**：现金、饭卡（可能要手输）、应收
- **需要登录 / 容易掉线**：银行 App、券商（能登就登，登不进就问用户要不要跳过）

## 2. 逐账户对（核心四步）

1. **读 App 余额**：先看总览（总资产 / 待出账单 / 可用额度），再下钻明细；确认屏幕是当次的（有刷新/时间）。
2. **相减**：App 余额 − `float(current_balance)` = 差额。
3. **读明细，抄余额链**：App 明细里每笔后面有「余额」；上一笔余额 ± 本笔 = 下一笔余额，用来验证没漏笔。明细顶端常给「总支出 N 共 X 笔 / 总收入 M 共 Y 笔」。
4. **补录到差为 0**：照差补交易；补不出来的（收益/净值/期初）按第 3 节修法。

## 3. 修法表

| 差额来源 | 动作 |
|---|---|
| 漏记消费 / 转账 / 还款 | 补交易（类型见 fireflyiii-admin §10） |
| 利息 / 理财收益 | `deposit 收入/利息 → 资产`（或 `收入/其他`）|
| 基金净值波动 | `withdrawal 资产 → 账务调整` 或重估口径 |
| 期初口径错 | 改 `opening_balance` + `opening_balance_date` |
| 查不清来源 | 对账调整：`收入/对账调整 → 资产`(+x) / `资产 → 账务调整`(−x) |
| App 出现新产品（黄金/养老金…） | 新建 asset 户，`opening_balance` = 当前余额，`opening_balance_date` = 今天 |

⚠️ 改期初会同时改历史月份报表，先补明细；只有实在说不清才动期初。

## 4. 验算的不变量

1. 明细余额链连续
2. App 月「总支出/总收入」及笔数 = 自己逐笔求和
3. 总资产 = 各分项之和（例：支付宝 = 余额宝可用 + 攒着 + 余额 + 稳健理财 + 进阶偏股 + 黄金 + 养老金）
4. 信用卡：额度 − 可用额度 = 已用（含未入账）；与 `current_balance` 的差 = 未入账那几笔
5. 联动：提现/还款要在两边对上（微信零钱提现 ↔ 招行财付通入账；交行借记卡还款 ↔ 交行信用卡）

## 5. 收尾（给用户的报告）

分四块：

1. **已对平**：账户 → 余额（差因一句话，比如「补 13 笔，含 3 笔还款」）
2. **未核 / 跳过**：原因
3. **新建账户 / 新支出户**
4. **待确认**：编号提问（金额猜的分类、来源不明的转账、年度重估数字）

再附一个总览：资产 − 负债 = 净资产（`GET /api/v1/summary/basic` 或自己加）。最后把每个账户 `notes` 更新为「YYYY-MM-DD 对账 xxx，口径…」。

## 硬规则

1. **App 只读**：不转账、不还款、不改设置、不点支付；登录/验证码/指纹一律 `phone_handoff`。
2. **先归因再补录，最后才改期初**。
3. 每次写操作前列清单给用户（ID / 名 / 金额）；用户已授权批量时也要汇报。
4. 写完用 API 复读 `current_balance` 验证；没对平不许说“已对平”。
5. 说不清就列「待确认」，不要编原因。
6. 手机操作走 `use-phone` 的规矩（Pinky 优先、真机屏、OCR）。

## 参考

- `references/report-template.md` — 报告模板与提问清单
