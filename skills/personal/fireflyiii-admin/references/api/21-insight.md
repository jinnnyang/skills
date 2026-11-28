# 统计报表 (insight)

> 组标签 `insight` · 24 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/insight/expense/expense` | Insight into expenses, grouped by expense account |
| `GET` | `/v1/insight/expense/asset` | Insight into expenses, grouped by asset account |
| `GET` | `/v1/insight/income/revenue` | Insight into income, grouped by revenue account |
| `GET` | `/v1/insight/income/asset` | Insight into income, grouped by asset account |
| `GET` | `/v1/insight/transfer/asset` | Insight into transfers, grouped by account |
| `GET` | `/v1/insight/expense/bill` | Insight into expenses, grouped by bill |
| `GET` | `/v1/insight/expense/no-bill` | Insight into expenses, without bill |
| `GET` | `/v1/insight/expense/budget` | Insight into expenses, grouped by budget |
| `GET` | `/v1/insight/expense/no-budget` | Insight into expenses, without budget |
| `GET` | `/v1/insight/expense/category` | Insight into expenses, grouped by category |
| `GET` | `/v1/insight/expense/no-category` | Insight into expenses, without category |
| `GET` | `/v1/insight/income/category` | Insight into income, grouped by category |
| `GET` | `/v1/insight/income/no-category` | Insight into income, without category |
| `GET` | `/v1/insight/transfer/category` | Insight into transfers, grouped by category |
| `GET` | `/v1/insight/transfer/no-category` | Insight into transfers, without category |
| `GET` | `/v1/insight/expense/tag` | Insight into expenses, grouped by tag |
| `GET` | `/v1/insight/expense/no-tag` | Insight into expenses, without tag |
| `GET` | `/v1/insight/income/tag` | Insight into income, grouped by tag |
| `GET` | `/v1/insight/income/no-tag` | Insight into income, without tag |
| `GET` | `/v1/insight/transfer/tag` | Insight into transfers, grouped by tag |
| `GET` | `/v1/insight/transfer/no-tag` | Insight into expenses, without tag |
| `GET` | `/v1/insight/expense/total` | Insight into total expenses |
| `GET` | `/v1/insight/income/total` | Insight into total income |
| `GET` | `/v1/insight/transfer/total` | Insight into total transfers |

---

## `GET /v1/insight/expense/expense`

Insight into expenses, grouped by expense account

- operationId: `insightExpenseExpense`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you add the accounts ID's of expense accounts, only those accounts are included in the results. If you include ID |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of expense accounts and expense details. Each expense account has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/expense?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/asset`

Insight into expenses, grouped by asset account

- operationId: `insightExpenseAsset`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of asset accounts and expense details. Each asset account has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/asset?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/income/revenue`

Insight into income, grouped by revenue account

- operationId: `insightIncomeRevenue`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you add the accounts ID's of revenue accounts, only those accounts are included in the results. If you include ID |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of revenue accounts and income details. Each revenue account has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/income/revenue?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/income/asset`

Insight into income, grouped by asset account

- operationId: `insightIncomeAsset`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only deposits to those asset accounts / liabilities will be in |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of asset accounts and income details. Each asset account has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/income/asset?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/transfer/asset`

Insight into transfers, grouped by account

- operationId: `insightTransfers`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only transfers between those asset accounts / liabilities will |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of asset accounts and transfer details. Each asset account has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/transfer/asset?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/bill`

Insight into expenses, grouped by bill

- operationId: `insightExpenseBill`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `bills[]` | array |  | The bills to be included in the results. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of budget and expense details. Each budget has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/bill?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/no-bill`

Insight into expenses, without bill

- operationId: `insightExpenseNoBill`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of expense details. One row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/no-bill?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/budget`

Insight into expenses, grouped by budget

- operationId: `insightExpenseBudget`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `budgets[]` | array |  | The budgets to be included in the results. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of budget and expense details. Each budget has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/budget?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/no-budget`

Insight into expenses, without budget

- operationId: `insightExpenseNoBudget`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of expense details. One row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/no-budget?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/category`

Insight into expenses, grouped by category

- operationId: `insightExpenseCategory`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `categories[]` | array |  | The categories to be included in the results. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of category and expense details. Each category has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/category?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/no-category`

Insight into expenses, without category

- operationId: `insightExpenseNoCategory`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of expense details. One row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/no-category?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/income/category`

Insight into income, grouped by category

- operationId: `insightIncomeCategory`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `categories[]` | array |  | The categories to be included in the results. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only deposits to those asset accounts / liabilities will be in |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of category and income details. Each category has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/income/category?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/income/no-category`

Insight into income, without category

- operationId: `insightIncomeNoCategory`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only deposits to those asset accounts / liabilities will be in |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of income details. One row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/income/no-category?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/transfer/category`

Insight into transfers, grouped by category

- operationId: `insightTransferCategory`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `categories[]` | array |  | The categories to be included in the results. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only transfers between those asset accounts / liabilities will |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of category and transfer details. Each category has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/transfer/category?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/transfer/no-category`

Insight into transfers, without category

- operationId: `insightTransferNoCategory`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only transfers between those asset accounts / liabilities will |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transfer details. One row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/transfer/no-category?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/tag`

Insight into expenses, grouped by tag

- operationId: `insightExpenseTag`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `tags[]` | array |  | The tags to be included in the results. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of tag and expense details. Each tag has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/tag?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/no-tag`

Insight into expenses, without tag

- operationId: `insightExpenseNoTag`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of expense details. One row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/no-tag?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/income/tag`

Insight into income, grouped by tag

- operationId: `insightIncomeTag`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `tags[]` | array |  | The tags to be included in the results. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only deposits to those asset accounts / liabilities will be in |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of tag and income details. Each tag has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/income/tag?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/income/no-tag`

Insight into income, without tag

- operationId: `insightIncomeNoTag`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only deposits to those asset accounts / liabilities will be in |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of income details. One row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/income/no-tag?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/transfer/tag`

Insight into transfers, grouped by tag

- operationId: `insightTransferTag`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `tags[]` | array |  | The tags to be included in the results. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only transfers between those asset accounts / liabilities will |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of tag and transfer details. Each tag has one row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/transfer/tag?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/transfer/no-tag`

Insight into expenses, without tag

- operationId: `insightTransferNoTag`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only transfers from those asset accounts / liabilities will be |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transfer details. One row per currency. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/transfer/no-tag?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/expense/total`

Insight into total expenses

- operationId: `insightExpenseTotal`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only withdrawals from those asset accounts / liabilities will  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of sums in different currencies. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/expense/total?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/income/total`

Insight into total income

- operationId: `insightIncomeTotal`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only deposits to those asset accounts / liabilities will be in |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of sums in different currencies. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/income/total?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/insight/transfer/total`

Insight into total transfers

- operationId: `insightTransferTotal`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts[]` | array |  | The accounts to be included in the results. If you include ID's of asset accounts or liabilities, only transfers between those asset accounts / liabilities will |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of sums in different currencies. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/insight/transfer/total?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
