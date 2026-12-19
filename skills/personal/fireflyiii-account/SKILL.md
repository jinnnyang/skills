---
name: fireflyiii-account
description: 记账判断层。按用途场景（个人家庭、小微企业等）路由到对应会计知识，输出结构化记账决定，经 balance_check.py 核验借贷平衡后交给 fireflyiii-admin 写入 Firefly III。当用户要求记账、判断一笔业务该记成什么账户、分类或借贷分录、或询问科目对应关系时使用。
---

# fireflyiii-account

只负责判断"该记成什么"，不直接调用 Firefly III 的 HTTP 接口。写入交给 `fireflyiii-admin`。

## 1. 初始化（首次使用或配置缺失时）

配置文件：`~/.prime/agent/fireflyiii-account/profile.json`（不在技能目录内，升级或重装不丢失）。

缺失时依次询问：

1. **用途场景**：个人家庭 / 个体工商户 / 小微企业 / 一般企业 / 行政事业单位 / 其他。
2. **记账目的**：看清花费、控预算、看净资产、报税核算。
3. **负债与多账户**：是否有房贷、信用卡、借款，或多个银行账户。
4. **经营流水**：是否有经营收入（个体户和企业必问）。

把答案保存为 `profile.json`，字段：`scenario`、`purpose`、`has_liability`、`multi_account`、`has_business_flow`。多主体时用多份文件，文件名带主体名。

## 2. 路由（读哪些 references）

| scenario | 加载 | 写入 Firefly |
|---|---|---|
| 个人家庭 | `references/L0-个人家庭/`（写入先读 `账户与分类映射.md`） | 支持（无科目校验） |
| 小微企业 | `references/L2-小企业/`（写入先读 `科目映射.md`） | 支持（14 可映射；23 近似与 29 无法映射不写入） |
| 个体工商户 | `references/L1-个体工商户/` | 不支持，只问答 |
| 一般企业 | `references/L3-一般企业/` | 不支持，只问答 |
| 行政事业单位 | `references/L4-行政事业单位/` | 不支持，只问答 |

- 个人家庭**不读** `L2-小企业/`。
- **月度对账 / 余额差额 / 重估**：按 `references/L0-个人家庭/个人记账判断规则.md` 的 PR14–PR20 处理（补录 → 收益 → 净值 → 对账调整 → 期初；月供拆本息）。
- 税务问题读 `references/税务/`；法规依据读 `references/通用/`；体系判断读 `references/00-路由/01_体系路由.md`。
- 不支持写入的场景，只给知识回答，并告诉用户"该层的 Firefly 写入映射未启用"。

## 3. 输出决定

输出一份 JSON，交给 `balance_check.py` 核验：

```json
{
  "profile": "个人家庭",
  "scenario": "小微企业",
  "date": "2026-11-27",
  "description": "销售商品收款",
  "external_id": "凭证号或空",
  "tags": ["kj:1002"],
  "entries": [
    {"side": "debit", "kj_code": "1002", "firefly_account": "招商银行", "amount": "1000.00"},
    {"side": "credit", "kj_code": "6001", "firefly_account": "销售收入", "amount": "1000.00"}
  ],
  "firefly_write": {
    "type": "deposit",
    "source_id": "收入账户名",
    "source_type": "revenue",
    "destination_id": "资产账户名",
    "destination_type": "asset",
    "amount": "1000.00",
    "category_name": "",
    "budget_name": ""
  }
}
```

## 4. 核验（必须）

```
python scripts/balance_check.py <决定文件.json>
```

脚本检查：必填字段齐全、`date` 格式、借贷合计相等、金额为正且为两位小数、`firefly_write.type` 在允许范围内、`firefly_write.amount` 与借方一致。

`scenario` 为小微企业时，还检查每个 `kj_code` 存在于 `scripts/kj_map.json`，且状态为「可映射」。「近似」和「无法映射」的科目直接拒绝。

`scenario` 为个人家庭时，没有科目表，不做科目校验，只做上面的结构和金额检查。个人家庭的 `kj_code` 可以留空。

失败时不交给 admin，修正后重新核验。

## 5. 与 fireflyiii-admin 的边界

1. 本技能输出的决定通过核验后，交给 `fireflyiii-admin`。
2. 先让 admin 做 dry-run，把结果给用户看。
3. 用户确认后才写入。

## 规则

- 不替用户做投资决策。
- 不确定时说明不确定，不要硬给分录。
- 每次输出决定都写明依据的 references 文件。
