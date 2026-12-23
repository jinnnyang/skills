# Firefly III 操作手册（细节）

`SKILL.md` 讲主干，本文件给可直接抄的 payload、维度矩阵和错误码全表。

## 0. 数字口径（先读这段，能省掉大半"对不上"的争论）

| 项 | 规则 |
|---|---|
| `start` / `end` | `YYYY-MM-DD`，两端都含；必须 `start < end`（同一天 422） |
| 时区 | 用实例时区；交易日期传带偏移的 ISO 8601，如 `2026-11-26T15:30:00+08:00` |
| "花了多少" | `v1/summary/basic` 的 `spent`（与网页首页同口径）；`insight/expense/*` 只算挂了分类的支出，通常更小 |
| 多币种 | `summary` 返回多套 `*-in-<币种>` 键；先确认主币种，不要跨币种相加 |
| 转账 | 不算支出；`summary` 已排除，自己聚合时要过滤 `type=transfer` |
| 余额 | 资产账户 `current_balance` 正数=持有；负债账户符号随 `liability_direction` 变 |

查某个端点的完整字段：`<PY> "<SKILL_DIR>/scripts/ff.py" spec <METHOD> <路径>`。

## 1. 写入交易

**单笔优先用 `tx` 开关**（`<PY> "<SKILL_DIR>/scripts/ff.py" tx --type ... --amount ... --description ...`），不写 JSON。下面给需要手写 body 的场景（多 split、批量、程序调用）。

端点 `POST /v1/transactions`，body 固定是这个形状：

```json
{
  "error_if_duplicate_hash": false,
  "apply_rules": true,
  "fire_webhooks": true,
  "group_title": "可选，多 split 时的组标题",
  "transactions": [ { split ... } ]
}
```

单个 split 的必填四件套：`type`、`date`、`amount`、`description`。

### 支出（withdrawal）
钱从**资产账户**流向**支出账户**。

```json
{
  "transactions": [{
    "type": "withdrawal",
    "date": "2026-11-26T15:30:00+08:00",
    "amount": "26.00",
    "description": "麻辣烫",
    "source_name": "招商银行信用卡",
    "destination_name": "餐饮",
    "category_name": "午餐",
    "budget_name": "餐饮预算",
    "tags": ["workday"]
  }]
}
```

### 收入（deposit）
钱从**收入账户**流向**资产账户**。

```json
{
  "transactions": [{
    "type": "deposit",
    "date": "2026-11-25T09:00:00+08:00",
    "amount": "15000.00",
    "description": "十一月工资",
    "source_name": "工资",
    "destination_name": "招商银行储蓄卡"
  }]
}
```

### 转账（transfer）
资产账户之间转移，**两端都必须是 asset 或 liability**。

```json
{
  "transactions": [{
    "type": "transfer",
    "date": "2026-11-26T10:00:00+08:00",
    "amount": "5000.00",
    "description": "还信用卡",
    "source_name": "招商银行储蓄卡",
    "destination_name": "招商银行信用卡"
  }]
}
```

### 用 ID 还是名字
- `source_id` / `destination_id` / `category_id` / `budget_id`：稳定，优先用 ID。
- `source_name`：**来源账户必须已存在**，名字对不上直接 `422`（"没有找到有效的来源账户"）。首次记账要先建资产账户，或直接用已有账户名。
- `destination_name`：目标方向不存在时**会自动新建**（withdrawal 建支出账户、deposit 建资产账户、transfer 不会），会污染账户表。
- `category_name`：不存在时自动新建。
- `budget_name`：update schema 里标为只读（6.7.9 实测名称匹配时也能生效，但不保证），一律改用 `budget_id`。
- 不确定 ID 时先 `list accounts` 或 `autocomplete`：`GET /v1/autocomplete/accounts?query=招商`。

### 拆分交易（split）
一张小票要按不同分类拆金额时，在**同一个 `transactions` 数组**里放多个 split：

```json
{
  "group_title": "超市采购",
  "transactions": [
    {"type": "withdrawal", "date": "2026-11-26T18:00:00+08:00", "amount": "60.00",
     "description": "超市-食品", "source_name": "现金", "destination_name": "超市", "category_name": "食品"},
    {"type": "withdrawal", "date": "2026-11-26T18:00:00+08:00", "amount": "40.00",
     "description": "超市-日用品", "source_name": "现金", "destination_name": "超市", "category_name": "日用品"}
  ]
}
```

**多笔独立消费不要用拆分**——那是多个 `POST`，各自一笔。

### 更新交易
`PUT /v1/transactions/<组ID>`，body 同样是 `{"transactions":[...]}`，**每个 split 必须带 `transaction_journal_id`**：

```bash
# 先取原交易
<PY> "<SKILL_DIR>/scripts/ff.py" get v1/transactions/123

# 再带 journal id 回写（payload 写文件，避免内联长 JSON）
cat > /tmp/upd.json <<'JSON'
{"transactions":[{"transaction_journal_id":"456","category_id":"7"}]}
JSON
<PY> "<SKILL_DIR>/scripts/ff.py" put v1/transactions/123 --data /tmp/upd.json
```

改核心字段（分类、预算、金额、账户）时，建议先 `get` 拿完整 split 再整体回写，最小局部更新容易漏字段。

## 2. 预算与额度

- 预算本体：`GET/POST /v1/budgets`、`PUT/DELETE /v1/budgets/{id}`
- 额度（某月上限）：`POST /v1/budgets/{id}/limits`
  body `{"start":"2026-11-01","end":"2026-11-30","amount":"3000.00","currency_code":"CNY"}`
  注意 `/v1/budget-limits` 只支持 GET（跨预算查额度），**不能用来创建**。改额度用 `PUT /v1/budgets/{id}/limits/{limitId}`
- 剩余额度：`GET /v1/available-budgets?start=2026-11-01&end=2026-11-30`（含已花与剩余）
- 某预算的交易：`GET /v1/budgets/{id}/transactions?start=...&end=...`

`amount` 传字符串；额度区间不要重叠，Firefly 不会拦，但统计会算重。

## 3. 统计（insight）

`GET /v1/insight/{scope}/{group}?start=&end=[&filter参数]`

| scope | 可用 group |
|---|---|
| `expense` | `expense` `asset` `bill` `no-bill` `budget` `no-budget` `category` `no-category` `tag` `no-tag` `total` |
| `income` | `revenue` `asset` `category` `no-category` `tag` `no-tag` `total` |
| `transfer` | `asset` `category` `no-category` `tag` `no-tag` `total` |

限定到具体对象时追加参数（仅这些 group 支持）：
- `bill` → `bills[]=<id>`
- `budget` → `budgets[]=<id>`
- `category` → `categories[]=<id>`
- `tag` → `tags[]=<id>`

示例：本月各分类支出

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" raw GET v1/insight/expense/category --start 2026-11-01 --end 2026-11-30
```

没挂预算的支出总额：`v1/insight/expense/no-budget`。漏挂明细要回查交易：`v1/insight/expense/no-budget` 只给汇总，明细用 `GET /v1/transactions?start=&end=` 再按 `budget_id == null` 过滤。

### 其他分析端点
- `GET /v1/summary/basic?start=&end=[&currency_code=]` — 期间收支、余额、净资产等一揽子数字
- `GET /v1/chart/account/overview?start=&end=&period=` — 账户余额曲线，`period` 取 `1D 1W 1M 3M 6M 1Y`
- `GET /v1/chart/expense/breakdown?start=&end=` — 分类饼图数据
- `GET /v1/insight/expense/total` 与 `summary/basic` 数值口径不同（前者只算分类归属的支出），对不上时优先信 `summary/basic`

## 4. 搜索语法

`GET /v1/search/transactions?query=<表达式>&page=1&limit=50`

| 写法 | 含义 |
|---|---|
| `groceries` | 描述/字段全文匹配 |
| `amount:>100` | 金额大于 100 |
| `category:餐饮` | 按分类 |
| `date:2026-11-01` | 按日期 |
| `"monthly rent"` | 短语精确匹配 |
| `a b` | 空格 = AND |
| `a OR b` | 或 |
| `-a` | 排除 |

账户搜索：`GET /v1/search/accounts?query=&field=name`（`field` 必填，可取 `all`、`iban`、`name`、`number`）。

## 5. 错误码

| 码 | 含义 | 常见原因 |
|---|---|---|
| `200` | 成功 | 创建/更新也返回 200，不是 201 |
| `204` | 已删除 | 无 body |
| `400` | Bad request | JSON 语法错、类型不符 |
| `401` | Unauthenticated | 令牌缺失/截断/过期/不是个人访问令牌 |
| `404` | Not found | ID 不存在、路径拼错、多了 `/api/v1/api/v1` |
| `422` | Validation error | body 里 `errors` 是 `{字段: [错误...]}`，照字段修 |
| `500` | Internal exception | 服务端错误；查实例日志（自建 Docker 常见为 `docker logs <容器名> --tail=50`） |
| `502` | Bad Gateway | 不在 API 层：代理拦截或上游容器掉线 |

422 是日常最常见的"失败"，不要猜——直接读 `errors` 里的字段名和中文/英文提示。

## 6. 附件上传（证明材料）

Firefly 的附件分两步：**建元数据**（记文件名、挂到哪个对象）→ **传字节**。`ff.py` 的 `attach` 把两步合成一条命令。

```bash
# 挂到某条分录（TransactionJournal 要的是 transaction_journal_id，不是交易组 ID）
<PY> "<SKILL_DIR>/scripts/ff.py" attach TransactionJournal 456 ./invoice.pdf \
  --title "餐饮发票" --notes "报销用"

# 挂到账户（如银行对账单）
<PY> "<SKILL_DIR>/scripts/ff.py" attach Account 3 ./statement.pdf --title "11月对账单"

# 挂到账单 / 预算 / 存钱罐 / 标签
<PY> "<SKILL_DIR>/scripts/ff.py" attach Bill 2 ./rent-contract.pdf
```

> **`attachable_id` 用分录 ID**：`TransactionJournal` 指的是 `transaction_journal_id`（split 级），不是交易的顶层 `data.id`。传错会挂到别的分录上，不会报错。

### 手工两步法（需要单独重传字节时）

```bash
# 1) 建元数据
cat > /tmp/att.json <<'JSON'
{"filename":"invoice.pdf","title":"餐饮发票","attachable_type":"TransactionJournal","attachable_id":"456"}
JSON
<PY> "<SKILL_DIR>/scripts/ff.py" raw POST v1/attachments --data /tmp/att.json

# 2) 传字节（application/octet-stream，原样二进制）
curl -X POST "$BASE/api/v1/attachments/<附件ID>/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/octet-stream" \
  --data-binary @./invoice.pdf
```

**不是 multipart**：Firefly 的 upload 端点收 `application/octet-stream`，整个文件就是 body。用 `-F file=@x` 的 multipart 写法会失败。

### 查看与下载

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" attach-list
<PY> "<SKILL_DIR>/scripts/ff.py" attach-list v1/accounts/3/attachments
<PY> "<SKILL_DIR>/scripts/ff.py" attach-get 7
<PY> "<SKILL_DIR>/scripts/ff.py" attach-download 7 ./saved.pdf
```

附件元数据里的 `hash` 字段是 MD5，可用于校验完整性。文件落在实例的挂载目录（Docker 部署常见为 `~/Docker/firefly/upload/at-<id>.data`，形如 `at-3.data`；容器内是 `storage/upload/`）。

### 体积与清理

`attach` 原样上传，不转换格式、不压缩。图片在**上传前**处理（见 SKILL.md 第 10 条硬规则）：

| 类型 | 上限 | 处理 |
|---|---|---|
| 发票 / 合同照片 | 150 KB | 长边 ≤1600，JPEG q85–90 |
| 收据 / 小票照片 | 150 KB | 长边 ≤1600，JPEG q65–75 |
| PDF / CSV | 不处理 | 重编码会毁掉二维码和文字层 |

估算：每笔都挂 2 MB 原图 × 2000 笔/年 = 4 GB；压到 150 KB 后 = 300 MB。

**Firefly 没有归档/清理策略**，只有删除：
- `DELETE v1/attachments/{id}` — 删元数据 + 删文件本体（实测立即生效）
- `DELETE v1/data/purge` — 清空已软删除的数据
- `DELETE v1/data/destroy?objects=transactions` — **按类型全删，不按时间，不可逆**

没有"删除 2025 年的交易"这种按时间删除的接口。需要按期间清理时用 `archive --purge`（见下）。

### 软删除：删了 ≠ 没了

删除都是**软删除**：行上打 `deleted_at`，API 从此查不到，但数据库记录仍在。实测清空账本后：

| 表 | API 可见 | 库里实际行数 |
|---|---|---|
| transactions / journals / accounts / categories / budgets / tags | 0 | 34 / 17 / 17 / 5 / 2 / 2（全为软删除） |

要让数据真正消失：

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" raw DELETE v1/data/purge     # 清全部软删除数据
```

**已知缺口**：`data/purge` 不清附件表（磁盘文件会删，数据库行残留），需要实例侧手工处理。

`archive --purge` 同样只做软删除。它的语义是"实例里不再显示、附件不再占空间"，**不是合规意义上的彻底抹除**；要彻底抹除，purge 后再手动调一次 `data/purge`。

**不要直连数据库改数据**：任何清理都通过 API 完成；API 覆盖不到的部分（如附件行残留）如实告知用户，由用户决定。

## 6b. 归档（archive）

Firefly 自身不做归档。`ff.py archive` 把指定期间的数据打包成可复原的 tar.gz。

```bash
# 1) 打包数据（不删任何东西）
<PY> "<SKILL_DIR>/scripts/ff.py" archive --year 2025 --out ./archive
<PY> "<SKILL_DIR>/scripts/ff.py" archive --month 2025-11 --out ./archive
<PY> "<SKILL_DIR>/scripts/ff.py" archive --from 2025-01-01 --to 2025-12-31 --out ./archive

# 2) 写报告（agent 自己写，不用脚本生成）
#    在 ./archive/2025/ 下创建 report.md，写结论和原因

# 3) 封包（把 report.md 一起打进去）
<PY> "<SKILL_DIR>/scripts/ff.py" archive --finalize ./archive/2025

# 4) 清理（要求包内已有 report.md 且校验通过）
<PY> "<SKILL_DIR>/scripts/ff.py" archive --purge ./archive/2025.tar.gz --yes
```

### 包内结构

```
2025/
├── manifest.json          机器可读摘要（期间/计数/sha256/账户期末余额）
├── SUMMARY.md             极简概要（脚本生成）
├── transactions.csv       Firefly 官方导出格式 → 可原样重新导入
├── transactions.json      原始 API 响应（含 journal_id / tags / 分类名）
├── accounts.json          期末账户余额快照（purge 后补锚点用）
├── attachments/tj-<id>.data
└── report.md              agent 写的分析（**用户/分析师生成，脚本不碰**）
```

### `--purge` 的边界（重要）

**只删两样**：该期间的交易 + 挂在它们上面的附件。
**绝对保留**：账户、分类、预算本体、标签、规则、webhook、账单、存钱罐——这些跨年复用。

删除后自动为该期间活跃过的每个资产/负债账户写 `opening_balance` = 期末余额，`opening_balance_date` = 期间末日，否则余额会归零、后续报表失去起点。

安全闸门（缺一不可）：
1. 不加 `--purge` 只打包，不删
2. 加 `--purge` 还必须加 `--yes`
3. manifest 校验失败（交易数/附件数每个 MD5/sha256 不符）→ 立即中止，不删任何东西
4. 包内没有 `report.md` → 拒绝执行

## 7. 数据导入导出

| 端点 | 用途 |
|---|---|
| `GET /v1/data/export/accounts` / `budgets` / `categories` / `tags` / `transactions` | 导出 CSV |
| `POST /v1/data/import` | 从文件导入 |
| `POST /v1/data/bulk/transactions` | 批量改交易的账户（仅 `account_id → account_id`） |
| `DELETE /v1/data/destroy` | **清空全部数据**，不可逆 |

清空和批量导入前必须二次确认，并且建议先导出备份。

## 8. 建账户：条件必填字段

**建之前先确认主币种是目标币种**（见 `SKILL.md` §0.4）。主币种在 user group 上，不在 `/v1/configuration` 里；建完账户再改不会转换历史数据。


手册把条件必填字段一律标成「可选」，真正的要求写在**描述**里（`Mandatory when ...`）。只看「可选」会连续吃 4 个 422。

实测（v6.7.9）创建一个负债账户需要：

```json
{
  "name": "花呗",
  "type": "liability",
  "account_role": "ccAsset",
  "liability_type": "debt",
  "liability_direction": "debit",
  "credit_card_type": "monthlyFull",
  "monthly_payment_date": "2026-12-20T00:00:00+08:00",
  "opening_balance": "-2000",
  "opening_balance_date": "2026-11-25T00:00:00+08:00",
  "currency_code": "CNY"
}
```

| 字段 | 触发条件 | 合法值 / 说明 |
|---|---|---|
| `liability_type` | `type=liability` | `loan`、`debt`、`mortgage`。**没有 `creditCard`**——信用卡靠 `account_role=ccAsset` 表达 |
| `liability_direction` | `type=liability` | `credit` / `debit`，决定负债余额的正负方向 |
| `credit_card_type` | `account_role=ccAsset` | `monthlyFull`（全额还款） |
| `monthly_payment_date` | `account_role=ccAsset` | 每月还款日，date-time |
| `opening_balance_date` | 有 `opening_balance` 时 | **描述里没写，实测才暴露**；缺了直接 422 |
| `interest` / `interest_period` | `type=liability` | 年化利率字符串 + `daily/weekly/monthly/quarterly/half-year/yearly` |

`account_role` 合法值：

| 类型 | 可选 role |
|---|---|
| `asset` | `defaultAsset`、`savingAsset`、`cashWalletAsset`、`sharedAsset` |
| `liability` | `ccAsset`、`loan`、`debt`、`mortgage` |

常见映射：

| 现实中的东西 | type | account_role | liability_type |
|---|---|---|---|
| 借记卡 / 工资卡 / 社保卡 | `asset` | `defaultAsset` | — |
| 支付宝余额 / 微信零钱 | `asset` | `defaultAsset` | — |
| 余额宝 / 余利宝 / 定期存款 | `asset` | `savingAsset` | — |
| 现金 | `asset` | `cashWalletAsset` | — |
| **信用卡（含分期卡、VISA、花呗）** | **`asset`** | **`ccAsset`** | — |
| 借呗 / 网贷 / 亲友借款 | `liability` | — | `loan` / `debt` |
| 房贷 | `liability` | — | `mortgage` |
| 车贷 / 消费贷 | `liability` | — | `loan` |

**信用卡是资产账户，不是负债账户**（v6.7.9 实测，2026-11-27）：

| 建法 | 结果 |
|---|---|
| `type=asset` + `account_role=ccAsset` + 负 `opening_balance` | ✅ `account_role` 与 `credit_card_type` 都保留 |
| `type=liability` + `account_role=ccAsset` | ❌ `account_role`、`credit_card_type` 被静默丢弃（返回 NULL），只剩一个普通负债 |

三条旁证：① 交易分录的账户类型枚举里没有"信用卡"，只有 `Asset account / Loan / Debt / Mortgage`；② `debt_amount` 的说明把负债限定为 loans/debts/mortgages；③ 信用卡还款必须走转账，而转账两端只能是 asset。

**负债余额写负数**（欠 2000 → `"-2000"`）。净资产 = 资产 + 负债，符号错了整体就反了。

**UI 显示 `% ((firefly.interest_calc_null))` 是模板 bug，不是数据坏了**：负债账户的 `interest` 为空时，Blade 模板去渲染一个不存在的翻译键，页面上就露出这串原始字符。六个负债账户建完后全中这一条。

修法是补两个字段，`PUT /v1/accounts/{id}`，其余字段不用传：

```json
{"interest": "2.05", "interest_period": "yearly"}
```

| 字段 | 说明 |
|---|---|
| `interest` | 字符串形式的年化百分比，如 `"2.05"`、`"3.05"`；无息借款填 `"0"` |
| `interest_period` | `daily` / `weekly` / `monthly` / `quarterly` / `half-year` / `yearly` |

手册把 `interest` 标成"type=liability 时必填"，但实测不传也能建成，只是 UI 会露馅——**先建后补**比一次传全更省事。

## 9. 排查顺序

1. `check` — 通不通、令牌对不对、版本
2. `raw GET v1/about/user` — 令牌绑的是哪个用户
3. 422 就读 `errors`
4. 500 看容器日志
5. 改了没生效：确认传的是 `*_id` 而不是 `*_name`（后者在 update 里多为只读）

## 10. 负债怎么记账（转账不行，实测）

`transfer` 的两端**只能是资产账户**；把负债账户放进去一律 422（"找不到有效的目标账户"）。负债只有两种正确记法：

| 场景 | 交易类型 | 源 → 目标 | 余额变化 |
|---|---|---|---|
| 贷款到账（借钱进来） | `deposit` | 负债账户 → 资产账户 | 负债更负，现金增加 |
| 还款（还钱出去） | `withdrawal` | 资产账户 → 负债账户 | 负债向 0 靠近，现金减少 |
| 信用卡消费 | `withdrawal` | 信用卡(asset) → 支出账户 | 信用卡余额变负 |
| 信用卡还款 | `transfer` | 借记卡(asset) → 信用卡(asset) | 两边都是 asset，允许 |

实测（2026-11-27，各 100 元）：

```
withdrawal 资产→负债   OK   源 -1000 → -1100   目标 -1000 → -900
deposit    负债→资产   OK   源 -1100 → -900(负债) 目标 -1000 → -900
transfer   资产→负债   ERR 422
transfer   负债→资产   ERR 422
```

所以"还房贷"是 `withdrawal 借记卡 → 房贷`，"放款"是 `deposit 房贷 → 借记卡`。写反了余额方向就反。

## 11. 对账（余额校准）

触发："对账 / 同步这个月 / 余额对不对 / 改期初"。一条完整流程：

1. `GET v1/accounts`（或 `ff.py list v1/accounts`）拿每个 asset/liability 的 `current_balance`（**字符串**，比较前 `float()`）和 `notes`（上次核对日期、口径常记在这里）。
2. 手机上逐账户读当前余额（走对应 *-state-machine-android / 对账技能）。
3. 差额 = App 余额 − 账面余额。**先归因再补录**，别先把期初拉过去。
4. 归因优先级：
   - 漏记 / 多记交易 → 用 App 明细页补录。明细里每笔后面有「余额」（余额链），可逐笔验算；顶部「总支出 N 共 X 笔 / 总收入」可以校总数
   - 收益 / 利息 → `deposit 收入/利息 → 资产`（或 `收入/其他`）
   - 投资持仓未实现市值波动 → 按 PR16：跌为 `withdrawal 持仓资产 → 投资损失/未实现`，涨为 `deposit 投资收益/未实现 → 持仓资产`；分类 `投资/市值变动`、标签 `未实现`
   - 非金融资产重估 → `账务调整` / 专项重估户（PR20）
   - 期初口径错 → 直接改 `opening_balance`（§11.1）
   - 查不清来源 → 记「对账调整」一笔（§11.2），摘要 `对账调整·<原因>`
5. 写完复算：`GET v1/accounts/{id}` 的 `current_balance` 要正好等于目标。

### 11.1 改期初

```bash
# 只传 opening_balance 不生效 —— 必须同时传 opening_balance_date
ff.py raw PUT v1/accounts/131 --data '{"name":"预付/抖音团购券","type":"asset","account_role":"defaultAsset","currency_code":"CNY","opening_balance":"339.38","opening_balance_date":"2026-10-31"}'
```

- 期初是账户字段，`current_balance` 立刻按新期初重算；不要另外删改那条 `initial-balance` 交易。
- 改期初会同时影响历史月份报表；只有「历史已对平、现在差一点」或「一开始口径就错」才动。
- `opening_balance_date` 决定期初落在哪个月。

### 11.2 对账调整的方向

| 要的效果 | 写法 |
|---|---|
| asset（含信用卡 asset）要 **+x** | `deposit  收入/对账调整 → 资产` |
| asset 要 **−x** | `withdrawal  资产 → 账务调整`（expense 户） |
| 负债（loan，余额是负数）| 记一条后 `GET` 看余额方向；方向反了就把 source / destination 对调（`deposit 负债 → 收入/对账调整` 会让负债更负） |

摘要统一 `对账调整·<原因>`，别把调整混进消费 —— 否则月度支出/分类报表会被污染。

### 11.3 本轮实测的 422 速查

| 请求 | 报错 | 修法 |
|---|---|---|
| `withdrawal` 目标写 asset 户（如 `预付/抖音团购券`） | 「找不到有效的目标账户」 | 用 `transfer`（asset ↔ asset） |
| `deposit` 来源写 asset 户（如 `支付宝/职工福利`） | 「没有找到有效的来源账户」 | 用 `withdrawal`：asset → expense |
| `PUT v1/transactions/<组ID>` 改成多 split | 「在有多笔交易时，组标题为必填项」 | body 顶层加 `group_title` |
| `PUT` 已有 split 不带 `transaction_journal_id` | 新建了 split 或报错 | 每个已有 split 回填 id；新 split 不带 |
| 改 `opening_balance` 没带 date | 期初不变 | 同传 `opening_balance_date` |
| `PUT v1/accounts/{id}` 缺 name/type | 422 | 至少回填 `name`、`type`、`account_role`、`currency_code` 再改字段 |

### 11.4 新建账户（对账时常用）

```json
// 新支出户
{"name":"湖州龙都装饰科技","type":"expense","currency_code":"CNY"}
// 新资产户 + 期初（= 现在余额）
{"name":"招行/黄金","type":"asset","account_role":"defaultAsset","currency_code":"CNY","opening_balance":"5.57","opening_balance_date":"2026-12-19"}
```

- 新资产户的 `current_balance` 立刻等于 `opening_balance`。
- 新建前先按名找（`GET v1/accounts` / `ff.py meta`），别重复建。
- 命名先看 `~/agent-context/context/<机器>/firefly-ledger.md`（`机构/产品(尾号)`、`收入/xxx`、`预付/xxx`）。

### 11.5 对账要验的不变量

1. **余额链**：App 明细每笔后的余额，能从上笔推下一笔（有差异就是漏笔）。
2. **汇总**：App 顶部「总支出 N 共 X 笔 / 总收入 N 共 Y 笔」= 自己逐笔求和 + 笔数。
3. **分项和**：总资产 = 各分项之和（例：支付宝 总资产 = 余额宝可用 + 攒着 + 余额 + 稳健理财 + 进阶偏股 + 黄金 + 养老金；余额宝 = 可用 + 攒着）。
4. **信用卡**：额度 − 可用额度 = 已用（通常含「未入账」）；与账面 `current_balance` 的差 = 未入账那几笔。
5. **联动**：一笔提现/还款要在两边都对上（微信零钱提现 ↔ 招行 财付通入账；交行 0409 还款 ↔ 交行信用卡）。
