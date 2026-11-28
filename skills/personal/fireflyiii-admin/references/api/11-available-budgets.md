# 可用预算 (available budgets)

> 组标签 `available_budgets` · 2 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/available-budgets` | List all available budget amounts |
| `GET` | `/v1/available-budgets/{id}` | Get a single available budget |

---

## `GET /v1/available-budgets`

List all available budget amounts

- operationId: `listAvailableBudgets`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD. |
| `end` | string |  | A date formatted YYYY-MM-DD. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of available budget amounts.，返回 `AvailableBudgetArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `AvailableBudgetArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<AvailableBudgetRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | AvailableBudgetProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `object_has_currency_setting` | boolean | 可选（只读） | Indicates whether the object has a currency setting. If false, the object uses the administration's primary currency. |
| └ └ `currency_id` | string | 可选 | The currency ID of the currency associated with this object. |
| └ └ `currency_name` | string | 可选 | The currency name of the currency associated with this object. |
| └ └ `currency_code` | string | 可选 | The currency code of the currency associated with this object. |
| └ └ `currency_symbol` | string | 可选（只读） |  |
| └ └ `currency_decimal_places` | int32 | 可选（只读） |  |
| └ └ `primary_currency_id` | string | 可选（只读） | The currency ID of the administration's primary currency. |
| └ └ `primary_currency_name` | string | 可选（只读） | The currency name of the administration's primary currency. |
| └ └ `primary_currency_code` | string | 可选（只读） | The currency code of the administration's primary currency. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | The currency symbol of the administration's primary currency. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | The currency decimal places of the administration's primary currency. |
| └ └ `amount` | amount | 可选 | The amount of this available budget in the currency of this available budget. |
| └ └ `pc_amount` | amount | 可选 | The amount of this available budget in the primary currency (pc) of this administration. |
| └ └ `start` | date-time | 可选 | Start date of the available budget. |
| └ └ `end` | date-time | 可选 | End date of the available budget. |
| └ └ `spent_in_budgets` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） |  |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent_in_budgets` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | The amount spent in budgets in the primary currency (pc) of this administration. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `spent_outside_budgets` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） |  |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent_outside_budgets` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | The amount spent outside of budgets in the primary currency (pc) of this administration. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/available-budgets?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/available-budgets/{id}`

Get a single available budget

- operationId: `getAvailableBudget`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the available budget. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested available budget，返回 `AvailableBudgetSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `AvailableBudgetSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | AvailableBudgetRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | AvailableBudgetProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `object_has_currency_setting` | boolean | 可选（只读） | Indicates whether the object has a currency setting. If false, the object uses the administration's primary currency. |
| └ └ `currency_id` | string | 可选 | The currency ID of the currency associated with this object. |
| └ └ `currency_name` | string | 可选 | The currency name of the currency associated with this object. |
| └ └ `currency_code` | string | 可选 | The currency code of the currency associated with this object. |
| └ └ `currency_symbol` | string | 可选（只读） |  |
| └ └ `currency_decimal_places` | int32 | 可选（只读） |  |
| └ └ `primary_currency_id` | string | 可选（只读） | The currency ID of the administration's primary currency. |
| └ └ `primary_currency_name` | string | 可选（只读） | The currency name of the administration's primary currency. |
| └ └ `primary_currency_code` | string | 可选（只读） | The currency code of the administration's primary currency. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | The currency symbol of the administration's primary currency. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | The currency decimal places of the administration's primary currency. |
| └ └ `amount` | amount | 可选 | The amount of this available budget in the currency of this available budget. |
| └ └ `pc_amount` | amount | 可选 | The amount of this available budget in the primary currency (pc) of this administration. |
| └ └ `start` | date-time | 可选 | Start date of the available budget. |
| └ └ `end` | date-time | 可选 | End date of the available budget. |
| └ └ `spent_in_budgets` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） |  |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent_in_budgets` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | The amount spent in budgets in the primary currency (pc) of this administration. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `spent_outside_budgets` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） |  |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent_outside_budgets` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | The amount spent outside of budgets in the primary currency (pc) of this administration. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/available-budgets/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
