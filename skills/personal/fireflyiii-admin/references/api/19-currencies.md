# 货币 (currencies)

> 组标签 `currencies` · 18 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/currencies/{code}/accounts` | List all accounts with this currency |
| `GET` | `/v1/currencies/{code}/available-budgets` | List all available budgets with this currency |
| `GET` | `/v1/currencies/{code}/bills` | List all bills with this currency |
| `GET` | `/v1/currencies/{code}/budget-limits` | List all budget limits with this currency |
| `GET` | `/v1/currencies/{code}/recurrences` | List all recurring transactions with this currency |
| `GET` | `/v1/currencies/{code}/rules` | List all rules with this currency |
| `GET` | `/v1/currencies/{code}/transactions` | List all transactions with this currency |
| `GET` | `/v1/currencies/{code}/cer` | List all exchange rates for this currency |
| `GET` | `/v1/currencies` | List all currencies |
| `POST` | `/v1/currencies` | Store a new currency |
| `POST` | `/v1/currencies/{code}/enable` | Enable a single currency |
| `POST` | `/v1/currencies/{code}/disable` | Disable a currency |
| `POST` | `/v1/currencies/{code}/primary` | Make currency primary currency |
| `GET` | `/v1/currencies/{code}` | Get a single currency |
| `PUT` | `/v1/currencies/{code}` | Update existing currency |
| `DELETE` | `/v1/currencies/{code}` | Delete a currency |
| `GET` | `/v1/currencies/primary` | Get the primary currency of the current administration |
| `GET` | `/v1/currencies/default` | Get the default (primary) currency of the current administration |

---

## `GET /v1/currencies/{code}/accounts`

List all accounts with this currency

- operationId: `listAccountByCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `date` | string |  | A date formatted YYYY-MM-DD. When added to the request, Firefly III will show the account's balance on that day. |
| `type` | ⟦all|asset|cash|expense|revenue|special|hidden|liability|liabilities|Default account|Cash account|Asset account|Expense account|Revenue account⟧ |  | Optional filter on the account type(s) returned |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of accounts，返回 `AccountArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `AccountArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<AccountRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | AccountProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `active` | boolean | 可选 |  |
| └ └ `order` | int32 | 可选 | Order of the account. Is NULL if account is not asset or liability. |
| └ └ `name` | string | 必填 |  |
| └ └ `type` | ⟦asset|expense|import|revenue|cash|liability|liabilities|initial-balance|reconciliation⟧ | 必填 |  |
| └ └ `account_role` | ⟦defaultAsset|sharedAsset|savingAsset|ccAsset|cashWalletAsset|None⟧ | 可选 |  |
| └ └ `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| └ └ `object_group_order` | int32 | 可选（只读） | The order of the group. At least 1, for the highest sorting. |
| └ └ `object_group_title` | string | 可选 | The name of the group. NULL if no group. |
| └ └ `object_has_currency_setting` | boolean | 可选（只读） | Indicates whether the account has a currency setting. If false, the account uses the administration's primary currency. Asset accounts and liability accounts always have a currency setting, while expe |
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
| └ └ `current_balance` | amount | 可选（只读） | The current balance of the account in the account's currency. If the account has no currency, this is the balance in the administration's primary currency. Either way, the `currency_*` fields reflect  |
| └ └ `pc_current_balance` | amount | 可选（只读） | The current balance of the account in the administration's primary currency. The `primary_currency_*` fields reflect the currency used. This field is NULL if the user does have 'convert to primary' se |
| └ └ `balance_difference` | amount | 可选（只读） | If you submit a start AND end date, this will be the difference between those two moments. |
| └ └ `pc_balance_difference` | amount | 可选（只读） | If you submit a start AND end date, this will be the difference in the currency of the account or the administration's primary currency between those two moments. |
| └ └ `opening_balance` | amount | 可选 | Represents the opening balance, the initial amount this account holds in the currency of the account or the administration's primary currency if the account has no currency. Either way, the `currency_ |
| └ └ `pc_opening_balance` | amount | 可选 | The opening balance of the account in the administration's primary currency (pc). The `primary_currency_*` fields reflect the currency used. This field is NULL if the user does have 'convert to primar |
| └ └ `virtual_balance` | amount | 可选 | The virtual balance of the account in the account's currency or the administration's primary currency if the account has no currency. |
| └ └ `pc_virtual_balance` | amount | 可选 | The virtual balance of the account in the administration's primary currency (pc). The `primary_currency_*` fields reflect the currency used. This field is NULL if the user does have 'convert to primar |
| └ └ `debt_amount` | amount | 可选 | In liability accounts (loans, debts and mortgages), this is the amount of debt in the account's currency (see the `currency_*` fields). In asset accounts, this is NULL. |
| └ └ `pc_debt_amount` | amount | 可选 | In liability accounts (loans, debts and mortgages), this is the amount of debt in the administration's primary currency (see the `currency_*` fields. In asset accounts, this is NULL. |
| └ └ `current_balance_date` | date-time | 可选（只读） | The timestamp for this date is always 23:59:59, to indicate it's the balance at the very END of that particular day. |
| └ └ `notes` | string | 可选 |  |
| └ └ `monthly_payment_date` | date-time | 可选 | Mandatory when the account_role is ccAsset. Moment at which CC payment installments are asked for by the bank. |
| └ └ `credit_card_type` | ⟦monthlyFull|None⟧ | 可选 |  |
| └ └ `account_number` | string | 可选 |  |
| └ └ `iban` | iban | 可选 |  |
| └ └ `bic` | string | 可选 |  |
| └ └ `opening_balance_date` | date-time | 可选 | Represents the date of the opening balance. |
| └ └ `liability_type` | ⟦loan|debt|mortgage|None⟧ | 可选 |  |
| └ └ `liability_direction` | ⟦credit|debit|None⟧ | 可选 |  |
| └ └ `interest` | string | 可选 | Mandatory when type is liability. Interest percentage. |
| └ └ `interest_period` | ⟦daily|weekly|monthly|quarterly|half-year|yearly|None⟧ | 可选 |  |
| └ └ `include_net_worth` | boolean | 可选 |  |
| └ └ `longitude` | double | 可选 | Latitude of the accounts's location, if applicable. Can be used to draw a map. |
| └ └ `latitude` | double | 可选 | Latitude of the accounts's location, if applicable. Can be used to draw a map. |
| └ └ `zoom_level` | int32 | 可选 | Zoom level for the map, if drawn. This to set the box right. Unfortunately this is a proprietary value because each map provider has different zoom levels. |
| └ └ `last_activity` | date-time | 可选 | Last activity of the account. |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}/accounts?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/{code}/available-budgets`

List all available budgets with this currency

- operationId: `listAvailableBudgetByCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of available budgets，返回 `AvailableBudgetArray`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}/available-budgets?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/{code}/bills`

List all bills with this currency

- operationId: `listBillByCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of bills.，返回 `BillArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `BillArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<BillRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | BillProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 可选 | The name of the subscription. |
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
| └ └ `amount_min` | amount | 可选 | The minimum amount that is expected for this subscription in the subscription's currency. |
| └ └ `pc_amount_min` | amount | 可选 | The minimum amount that is expected for this subscription in the administration's primary currency. |
| └ └ `amount_max` | amount | 可选 | The maximum amount that is expected for this subscription in the subscription's currency. |
| └ └ `pc_amount_max` | amount | 可选 | The maximum amount that is expected for this subscription in the administration's primary currency. |
| └ └ `amount_avg` | amount | 可选 | The average amount that is expected for this subscription in the subscription's currency. |
| └ └ `pc_amount_avg` | amount | 可选 | The average amount that is expected for this subscription in the administration's primary currency. |
| └ └ `date` | date-time | 可选 |  |
| └ └ `end_date` | date-time | 可选 | The date after which this subscription is no longer valid or applicable |
| └ └ `extension_date` | date-time | 可选 | The date before which the subscription must be renewed (or cancelled) |
| └ └ `repeat_freq` | ⟦weekly|monthly|quarterly|half-year|yearly⟧ | 可选 |  |
| └ └ `skip` | int32 | 可选 | How often the subscription will be skipped. 1 means a bi-monthly subscription. |
| └ └ `active` | boolean | 可选 | If the subscription is active. |
| └ └ `order` | int32 | 可选 | Order of the subscription. |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| └ └ `object_group_order` | int32 | 可选（只读） | The order of the group. At least 1, for the highest sorting. |
| └ └ `object_group_title` | string | 可选 | The name of the group. NULL if no group. |
| └ └ `paid_dates` | array<object> | 可选（只读） | Array of past transactions when the subscription was paid. |
| └ └ `pay_dates` | array<string> | 可选（只读） | Array of future dates when the bill is expected to be paid. Autogenerated. |
| └ └ `next_expected_match` | date-time | 可选（只读） | When the subscription is expected to be due. |
| └ └ `next_expected_match_diff` | string | 可选（只读） | Formatted (locally) when the subscription is due. |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}/bills?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/{code}/budget-limits`

List all budget limits with this currency

- operationId: `listBudgetLimitByCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | Start date for the budget limit list. |
| `end` | string |  | End date for the budget limit list. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of budget limits.，返回 `BudgetLimitArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `BudgetLimitArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<BudgetLimitRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | BudgetLimitProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `start` | date-time | 可选 | Start date of the budget limit. |
| └ └ `end` | date-time | 可选 | End date of the budget limit. |
| └ └ `budget_id` | string | 可选（只读） | The budget ID of the associated budget. |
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
| └ └ `amount` | amount | 可选 |  |
| └ └ `pc_amount` | amount | 可选（只读） | The amount of this budget limit in the user's primary currency, if the original amount is in a different currency. |
| └ └ `period` | string | 可选（只读） | Period of the budget limit. Only used when auto-generated by auto-budget. |
| └ └ `spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the currencies in the database for this budget limit. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the primary currency in the database for this budget limit. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `notes` | string | 可选 | Some notes for this specific budget limit. |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}/budget-limits?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/{code}/recurrences`

List all recurring transactions with this currency

- operationId: `listRecurrenceByCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of recurring transactions，返回 `RecurrenceArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `RecurrenceArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<RecurrenceRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | RecurrenceProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `type` | ⟦withdrawal|transfer|deposit⟧ | 可选 |  |
| └ └ `title` | string | 可选 |  |
| └ └ `description` | string | 可选 | Not to be confused with the description of the actual transaction(s) being created. |
| └ └ `first_date` | date | 可选 | First time the recurring transaction will fire. Must be after today. |
| └ └ `latest_date` | date | 可选（只读） | Last time the recurring transaction has fired. |
| └ └ `repeat_until` | date | 可选 | Date until the recurring transaction can fire. Use either this field or repetitions. |
| └ └ `apply_rules` | boolean | 可选 | Whether or not to fire the rules after the creation of a transaction. |
| └ └ `active` | boolean | 可选 | If the recurrence is even active. |
| └ └ `nr_of_repetitions` | int32 | 可选 | Max number of created transactions. Use either this field or repeat_until. |
| └ └ `notes` | string | 可选 |  |
| └ └ `repetitions` | array<RecurrenceRepetition> | 可选 |  |
| └ └ └ `id` | string | 可选（只读） |  |
| └ └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ └ `type` | ⟦daily|weekly|ndom|monthly|yearly⟧ | 必填 |  |
| └ └ └ `moment` | string | 必填 | Information that defined the type of repetition. - For 'daily', this is empty. - For 'weekly', it is day of the week between 1 and 7 (Monday - Sunday). - For 'ndom', it is '1,2' or '4,5' or something  |
| └ └ └ `skip` | int32 | 可选 | How many occurrences to skip. 0 means skip nothing. 1 means every other. |
| └ └ └ `weekend` | int32 | 可选 | How to respond when the recurring transaction falls in the weekend. Possible values: 1. Do nothing, just create it 2. Create no transaction. 3. Skip to the previous Friday. 4. Skip to the next Monday. |
| └ └ └ `description` | string | 可选（只读） | Auto-generated repetition description. |
| └ └ └ `occurrences` | array<string> | 可选（只读） | Array of future dates when the repetition will apply to. Auto generated. |
| └ └ `transactions` | array<RecurrenceTransaction> | 可选 |  |
| └ └ └ `id` | string | 可选 |  |
| └ └ └ `description` | string | 必填 |  |
| └ └ └ `object_has_currency_setting` | boolean | 可选（只读） | Indicates whether the object has a currency setting. If false, the object uses the administration's primary currency. |
| └ └ └ `currency_id` | string | 可选 | The currency ID of the currency associated with this object. |
| └ └ └ `currency_name` | string | 可选 | The currency name of the currency associated with this object. |
| └ └ └ `currency_code` | string | 可选 | The currency code of the currency associated with this object. |
| └ └ └ `currency_symbol` | string | 可选（只读） |  |
| └ └ └ `currency_decimal_places` | int32 | 可选（只读） |  |
| └ └ └ `primary_currency_id` | string | 可选（只读） | The currency ID of the administration's primary currency. |
| └ └ └ `primary_currency_name` | string | 可选（只读） | The currency name of the administration's primary currency. |
| └ └ └ `primary_currency_code` | string | 可选（只读） | The currency code of the administration's primary currency. |
| └ └ └ `primary_currency_symbol` | string | 可选（只读） | The currency symbol of the administration's primary currency. |
| └ └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | The currency decimal places of the administration's primary currency. |
| └ └ └ `amount` | amount | 必填 | Amount of the transaction. |
| └ └ └ `pc_amount` | amount | 可选 | Amount of the transaction in primary currency. |
| └ └ └ `foreign_amount` | amount | 可选 | Foreign amount of the transaction. |
| └ └ └ `pc_foreign_amount` | amount | 可选 | Foreign amount of the transaction. |
| └ └ └ `foreign_currency_id` | string | 可选 |  |
| └ └ └ `foreign_currency_name` | string | 可选 |  |
| └ └ └ `foreign_currency_code` | string | 可选 |  |
| └ └ └ `foreign_currency_symbol` | string | 可选（只读） |  |
| └ └ └ `foreign_currency_decimal_places` | int32 | 可选（只读） | Number of decimals in the currency |
| └ └ └ `budget_id` | string | 可选 | The budget ID for this transaction. |
| └ └ └ `budget_name` | string | 可选（只读） | The name of the budget to be used. If the budget name is unknown, the ID will be used or the value will be ignored. |
| └ └ └ `category_id` | string | 可选 | Category ID for this transaction. |
| └ └ └ `category_name` | string | 可选 | Category name for this transaction. |
| └ └ └ `source_id` | string | 可选 | ID of the source account. Submit either this or source_name. |
| └ └ └ `source_name` | string | 可选 | Name of the source account. Submit either this or source_id. |
| └ └ └ `source_iban` | string | 可选（只读） |  |
| └ └ └ `source_type` | ⟦Default account|Cash account|Asset account|Expense account|Revenue account|Initial balance account|Beneficiary account|Import account|Reconciliation account|Loan|Debt|Mortgage⟧ | 可选 |  |
| └ └ └ `destination_id` | string | 可选 | ID of the destination account. Submit either this or destination_name. |
| └ └ └ `destination_name` | string | 可选 | Name of the destination account. Submit either this or destination_id. |
| └ └ └ `destination_iban` | string | 可选（只读） |  |
| └ └ └ `destination_type` | ⟦Default account|Cash account|Asset account|Expense account|Revenue account|Initial balance account|Beneficiary account|Import account|Reconciliation account|Loan|Debt|Mortgage⟧ | 可选 |  |
| └ └ └ `tags` | array<string> | 可选 | Array of tags. |
| └ └ └ `piggy_bank_id` | string | 可选 |  |
| └ └ └ `piggy_bank_name` | string | 可选 |  |
| └ └ └ `subscription_id` | string | 可选 |  |
| └ └ └ `subscription_name` | string | 可选 |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |
| `links` | PageLink | 必填 |  |
| └ `self` | uri | 可选 |  |
| └ `first` | uri | 可选 |  |
| └ `next` | uri | 可选 |  |
| └ `prev` | uri | 可选 |  |
| └ `last` | uri | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}/recurrences?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/{code}/rules`

List all rules with this currency

- operationId: `listRuleByCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of rules，返回 `RuleArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `RuleArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<RuleRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | Rule | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `title` | string | 必填 |  |
| └ └ `description` | string | 可选 |  |
| └ └ `rule_group_id` | string | 必填 | ID of the rule group under which the rule must be stored. Either this field or rule_group_title is mandatory. |
| └ └ `rule_group_title` | string | 可选 | Title of the rule group under which the rule must be stored. Either this field or rule_group_id is mandatory. |
| └ └ `order` | int32 | 可选（只读） |  |
| └ └ `trigger` | ⟦store-journal|update-journal|manual-activation⟧ | 必填 |  |
| └ └ `active` | boolean | 可选 | Whether or not the rule is even active. Default is true. |
| └ └ `strict` | boolean | 可选 | If the rule is set to be strict, ALL triggers must hit in order for the rule to fire. Otherwise, just one is enough. Default value is true. |
| └ └ `stop_processing` | boolean | 可选 | If this value is true and the rule is triggered, other rules after this one in the group will be skipped. Default value is false. |
| └ └ `triggers` | array<RuleTrigger> | 必填 |  |
| └ └ └ `id` | string | 可选（只读） |  |
| └ └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ └ `type` | ⟦from_account_starts|from_account_ends|from_account_is|from_account_contains|to_account_starts|to_account_ends|to_account_is|to_account_contains|amount_less|amount_exactly|amount_more|description_starts|description_ends|description_contains⟧ | 必填 |  |
| └ └ └ `value` | string | 必填 | The accompanying value the trigger responds to. This value is often mandatory, but this depends on the trigger. |
| └ └ └ `prohibited` | boolean | 可选 | If 'prohibited' is true, this rule trigger will be negated. 'Description is' will become 'Description is NOT' etc. |
| └ └ └ `order` | int32 | 可选（只读） | Order of the trigger |
| └ └ └ `active` | boolean | 可选 | If the trigger is active. Defaults to true. |
| └ └ └ `stop_processing` | boolean | 可选 | When true, other triggers will not be checked if this trigger was triggered. Defaults to false. |
| └ └ `actions` | array<RuleAction> | 必填 |  |
| └ └ └ `id` | string | 可选（只读） |  |
| └ └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ └ `type` | ⟦user_action|set_category|clear_category|set_budget|clear_budget|add_tag|remove_tag|remove_all_tags|set_description|append_description|prepend_description|set_source_account|set_destination_account|set_notes⟧ | 必填 |  |
| └ └ └ `value` | string | 必填 | The accompanying value the action will set, change or update. Can be empty, but for some types this value is mandatory. |
| └ └ └ `order` | int32 | 可选 | Order of the action |
| └ └ └ `active` | boolean | 可选 | If the action is active. Defaults to true. |
| └ └ └ `stop_processing` | boolean | 可选 | When true, other actions will not be fired after this action has fired. Defaults to false. |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |
| `links` | PageLink | 必填 |  |
| └ `self` | uri | 可选 |  |
| └ `first` | uri | 可选 |  |
| └ `next` | uri | 可选 |  |
| └ `prev` | uri | 可选 |  |
| └ `last` | uri | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}/rules?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/{code}/transactions`

List all transactions with this currency

- operationId: `listTransactionByCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD, to limit the list of transactions. |
| `end` | string |  | A date formatted YYYY-MM-DD, to limit the list of transactions. |
| `type` | ⟦all|withdrawal|withdrawals|expense|deposit|deposits|income|transfer|transfers|opening_balance|reconciliation|special|specials|default⟧ |  | Optional filter on the transaction type(s) returned |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transactions.，返回 `TransactionArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `TransactionArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<TransactionRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | Transaction | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `user` | string | 可选（只读） | User ID |
| └ └ `group_title` | string | 可选 | Title of the transaction if it has been split in more than one piece. Empty otherwise. |
| └ └ `transactions` | array<TransactionSplit> | 必填 |  |
| └ └ └ `user` | string | 可选（只读） | User ID |
| └ └ └ `transaction_journal_id` | string | 可选（只读） | ID of the underlying transaction journal. Each transaction consists of a transaction group (see the top ID) and one or more journals making up the splits of the transaction. |
| └ └ └ `type` | ⟦withdrawal|deposit|transfer|reconciliation|opening balance⟧ | 必填 |  |
| └ └ └ `date` | date-time | 必填 | Date of the transaction |
| └ └ └ `order` | int32 | 可选 | Order of this entry in the list of transactions. |
| └ └ └ `object_has_currency_setting` | boolean | 可选（只读） | Indicates whether the transaction has a currency setting. For transactions this is always true. |
| └ └ └ `currency_id` | string | 可选 | Currency ID for the currency of this transaction. |
| └ └ └ `currency_code` | string | 可选 | Currency code for the currency of this transaction. |
| └ └ └ `currency_symbol` | string | 可选（只读） | Currency symbol for the currency of this transaction. |
| └ └ └ `currency_name` | string | 可选 | Currency name for the currency of this transaction. |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals used in this currency. |
| └ └ └ `foreign_currency_id` | string | 可选 | Currency ID of the foreign currency, if this transaction has a foreign amount. |
| └ └ └ `foreign_currency_code` | string | 可选 | Currency code of the foreign currency. Default is NULL. |
| └ └ └ `foreign_currency_symbol` | string | 可选（只读） |  |
| └ └ └ `foreign_currency_decimal_places` | int32 | 可选（只读） | Number of decimals in the foreign currency. |
| └ └ └ `primary_currency_id` | string | 可选（只读） | Returns the primary currency ID of the administration. This currency is used as the currency for all `pc_*` amount and balance fields of this account. |
| └ └ └ `primary_currency_code` | string | 可选 | Returns the primary currency code of the administration. This currency is used as the currency for all `pc_*` amount and balance fields of this account. |
| └ └ └ `primary_currency_symbol` | string | 可选（只读） | See the other `primary_*` fields. |
| └ └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | See the other `primary_*` fields. |
| └ └ └ `amount` | amount | 必填 | Amount of the transaction. |
| └ └ └ `pc_amount` | amount | 可选 | Amount of the transaction in the primary currency of this administration. The `primary_currency_*` fields reflect the currency used. This field is NULL if the user does have 'convert to primary' set t |
| └ └ └ `foreign_amount` | amount | 可选 | The amount in the set foreign currency. May be NULL if the transaction does not have a foreign amount. |
| └ └ └ `pc_foreign_amount` | amount | 可选 | Foreign amount of the transaction in the primary currency of this administration. The `primary_currency_*` fields reflect the currency used. This field is NULL if the user does have 'convert to primar |
| └ └ └ `source_balance_after` | amount | 可选 | The balance of the source account. This is the balance in the account's currency which may be different from this transaction, and is not provided in this model. |
| └ └ └ `pc_source_balance_after` | amount | 可选 | The balance of the source account in the primary currency of this administration. The `primary_currency_*` fields reflect the currency used. This field is NULL if the user does have 'convert to primar |
| └ └ └ `destination_balance_after` | amount | 可选 | The balance of the destination account. This is the balance in the account's currency which may be different from this transaction, and is not provided in this model. |
| └ └ └ `pc_destination_balance_after` | amount | 可选 | The balance of the destination account in the primary currency of this administration. The `primary_currency_*` fields reflect the currency used. This field is NULL if the user does have 'convert to p |
| └ └ └ `description` | string | 必填 | Description of the transaction. |
| └ └ └ `source_id` | string | 必填 | ID of the source account. For a withdrawal or a transfer, this must always be an asset account. For deposits, this must be a revenue account. |
| └ └ └ `source_name` | string | 可选 | Name of the source account. For a withdrawal or a transfer, this must always be an asset account. For deposits, this must be a revenue account. Can be used instead of the source_id. If the transaction |
| └ └ └ `source_iban` | string | 可选（只读） |  |
| └ └ └ `source_type` | ⟦Default account|Cash account|Asset account|Expense account|Revenue account|Initial balance account|Beneficiary account|Import account|Reconciliation account|Loan|Debt|Mortgage⟧ | 可选 |  |
| └ └ └ `destination_id` | string | 必填 | ID of the destination account. For a deposit or a transfer, this must always be an asset account. For withdrawals this must be an expense account. |
| └ └ └ `destination_name` | string | 可选 | Name of the destination account. You can submit the name instead of the ID. For everything except transfers, the account will be auto-generated if unknown, so submitting a name is enough. |
| └ └ └ `destination_iban` | string | 可选（只读） |  |
| └ └ └ `destination_type` | ⟦Default account|Cash account|Asset account|Expense account|Revenue account|Initial balance account|Beneficiary account|Import account|Reconciliation account|Loan|Debt|Mortgage⟧ | 可选 |  |
| └ └ └ `budget_id` | string | 可选 | The budget ID for this transaction. |
| └ └ └ `budget_name` | string | 可选（只读） | The name of the budget used. |
| └ └ └ `category_id` | string | 可选 | The category ID for this transaction. |
| └ └ └ `category_name` | string | 可选 | The name of the category to be used. If the category is unknown, it will be created. If the ID and the name point to different categories, the ID overrules the name. |
| └ └ └ `bill_id` | string | 可选 | The associated subscription ID for this transaction. `bill` refers to the OLD name for subscriptions and this field will be removed. |
| └ └ └ `bill_name` | string | 可选 | The associated subscription name for this transaction. `bill` refers to the OLD name for subscriptions and this field will be removed. |
| └ └ └ `subscription_id` | string | 可选 | The associated subscription ID for this transaction. |
| └ └ └ `subscription_name` | string | 可选 | The associated subscription name for this transaction. |
| └ └ └ `reconciled` | boolean | 可选 | If the transaction has been reconciled already. When you set this, the amount can no longer be edited by the user. |
| └ └ └ `notes` | string | 可选 |  |
| └ └ └ `tags` | array<string> | 可选 | Array of tags. |
| └ └ └ `internal_reference` | string | 可选 | Reference to internal reference of other systems. |
| └ └ └ `external_id` | string | 可选 | Reference to external ID in other systems. |
| └ └ └ `external_url` | string | 可选 | External, custom URL for this transaction. |
| └ └ └ `original_source` | string | 可选（只读） | System generated identifier for original creator of transaction. |
| └ └ └ `recurrence_id` | string | 可选（只读） | Reference to recurrence that made the transaction. |
| └ └ └ `recurrence_total` | int32 | 可选（只读） | Total number of transactions expected to be created by this recurrence repetition. Will be 0 if infinite. |
| └ └ └ `recurrence_count` | int32 | 可选（只读） | The # of the current transaction created under this recurrence. |
| └ └ └ `import_hash_v2` | string | 可选（只读） | Hash value of original import transaction (for duplicate detection). |
| └ └ └ `sepa_cc` | string | 可选 | SEPA Clearing Code |
| └ └ └ `sepa_ct_op` | string | 可选 | SEPA Opposing Account Identifier |
| └ └ └ `sepa_ct_id` | string | 可选 | SEPA end-to-end Identifier |
| └ └ └ `sepa_db` | string | 可选 | SEPA mandate identifier |
| └ └ └ `sepa_country` | string | 可选 | SEPA Country |
| └ └ └ `sepa_ep` | string | 可选 | SEPA External Purpose indicator |
| └ └ └ `sepa_ci` | string | 可选 | SEPA Creditor Identifier |
| └ └ └ `sepa_batch_id` | string | 可选 | SEPA Batch ID |
| └ └ └ `interest_date` | date-time | 可选 |  |
| └ └ └ `book_date` | date-time | 可选 |  |
| └ └ └ `process_date` | date-time | 可选 |  |
| └ └ └ `due_date` | date-time | 可选 |  |
| └ └ └ `payment_date` | date-time | 可选 |  |
| └ └ └ `invoice_date` | date-time | 可选 |  |
| └ └ └ `latitude` | double | 可选 | Latitude of the transaction's location, if applicable. Can be used to draw a map. |
| └ └ └ `longitude` | double | 可选 | Latitude of the transaction's location, if applicable. Can be used to draw a map. |
| └ └ └ `zoom_level` | int32 | 可选 | Zoom level for the map, if drawn. This to set the box right. Unfortunately this is a proprietary value because each map provider has different zoom levels. |
| └ └ └ `has_attachments` | boolean | 可选 | If the transaction has attachments. |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |
| `links` | PageLink | 必填 |  |
| └ `self` | uri | 可选 |  |
| └ `first` | uri | 可选 |  |
| └ `next` | uri | 可选 |  |
| └ `prev` | uri | 可选 |  |
| └ `last` | uri | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}/transactions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/{code}/cer`

List all exchange rates for this currency

- operationId: `listExchangeRatesByCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of currency exchange rates.，返回 `CurrencyExchangeRateArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyExchangeRateArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<CurrencyExchangeRateRead> | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |
| `links` | PageLink | 必填 |  |
| └ `self` | uri | 可选 |  |
| └ `first` | uri | 可选 |  |
| └ `next` | uri | 可选 |  |
| └ `prev` | uri | 可选 |  |
| └ `last` | uri | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}/cer?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies`

List all currencies

- operationId: `listCurrency`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of currencies.，返回 `CurrencyArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<CurrencyRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | CurrencyProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `enabled` | boolean | 可选 | Defaults to true |
| └ └ `primary` | boolean | 可选 | Is the primary currency? |
| └ └ `code` | string | 必填 |  |
| └ └ `name` | string | 必填 |  |
| └ └ `symbol` | string | 必填 |  |
| └ └ `decimal_places` | int32 | 可选 | Supports 0-16 decimals. |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |
| `links` | PageLink | 必填 |  |
| └ `self` | uri | 可选 |  |
| └ `first` | uri | 可选 |  |
| └ `next` | uri | 可选 |  |
| └ `prev` | uri | 可选 |  |
| └ `last` | uri | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/currencies`

Store a new currency

- operationId: `storeCurrency`

**请求体 `CurrencyStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `enabled` | boolean | 可选 | Defaults to true |
| `primary` | boolean | 可选 | Make this currency the primary currency for the current administration. You can set this value to FALSE, in which case nothing will change to the primary currency. If you set it to TRUE, the current p |
| `code` | string | 必填 |  |
| `name` | string | 必填 |  |
| `symbol` | string | 必填 |  |
| `decimal_places` | int32 | 可选 | Supports 0-16 decimals. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New currency stored, result in response.，返回 `CurrencySingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencySingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CurrencyRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | CurrencyProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `enabled` | boolean | 可选 | Defaults to true |
| └ └ `primary` | boolean | 可选 | Is the primary currency? |
| └ └ `code` | string | 必填 |  |
| └ └ `name` | string | 必填 |  |
| └ └ `symbol` | string | 必填 |  |
| └ └ `decimal_places` | int32 | 可选 | Supports 0-16 decimals. |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/currencies?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"enabled": true, "primary": true, "code": "AMS", "name": "Ankh-Morpork dollar", "symbol": "AM$", "decimal_places": 2}'
```

---

## `POST /v1/currencies/{code}/enable`

Enable a single currency

- operationId: `enableCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Currency was enabled.，返回 `CurrencySingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/currencies/{code}/enable?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/currencies/{code}/disable`

Disable a currency

- operationId: `disableCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Currency was disabled.，返回 `CurrencySingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `409` | ? | Currency cannot be disabled, because it is still in use. |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/currencies/{code}/disable?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/currencies/{code}/primary`

Make currency primary currency

- operationId: `primaryCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Currency has been made the primary currency.，返回 `CurrencySingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/currencies/{code}/primary?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/{code}`

Get a single currency

- operationId: `getCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested currency，返回 `CurrencySingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencySingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CurrencyRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | CurrencyProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `enabled` | boolean | 可选 | Defaults to true |
| └ └ `primary` | boolean | 可选 | Is the primary currency? |
| └ └ `code` | string | 必填 |  |
| └ └ `name` | string | 必填 |  |
| └ └ `symbol` | string | 必填 |  |
| └ └ `decimal_places` | int32 | 可选 | Supports 0-16 decimals. |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/{code}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/currencies/{code}`

Update existing currency

- operationId: `updateCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**请求体 `CurrencyUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `enabled` | boolean | 可选 | If the currency is enabled |
| `primary` | ⟦True⟧ ⟦True⟧ | 可选 | If the currency must be the primary for the user. You can only submit TRUE. Submitting FALSE will not drop this currency as the primary currency, because then the system would be without one. |
| `code` | string | 可选 | The currency code |
| `name` | string | 可选 | The currency name |
| `symbol` | string | 可选 | The currency symbol |
| `decimal_places` | int32 | 可选 | How many decimals to use when displaying this currency. Between 0 and 16. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated currency stored, result in response |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/currencies/{code}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{…}'
```

---

## `DELETE /v1/currencies/{code}`

Delete a currency

- operationId: `deleteCurrency`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{code}` | string | The currency code. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Currency deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/currencies/{code}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/primary`

Get the primary currency of the current administration

- operationId: `getPrimaryCurrency`

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The primary currency |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/primary?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/currencies/default`

Get the default (primary) currency of the current administration

- operationId: `getDefaultCurrency`

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The default currency |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/currencies/default?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
