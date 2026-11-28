# 存钱罐 (piggy banks)

> 组标签 `piggy_banks` · 8 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/piggy-banks/{id}/events` | List all events linked to a piggy bank |
| `GET` | `/v1/piggy-banks/{id}/attachments` | Lists all attachments |
| `GET` | `/v1/piggy-banks/{id}/accounts` | List all accounts linked to a piggy bank |
| `GET` | `/v1/piggy-banks` | List all piggy banks |
| `POST` | `/v1/piggy-banks` | Store a new piggy bank |
| `GET` | `/v1/piggy-banks/{id}` | Get a single piggy bank |
| `PUT` | `/v1/piggy-banks/{id}` | Update existing piggy bank |
| `DELETE` | `/v1/piggy-banks/{id}` | Delete a piggy bank |

---

## `GET /v1/piggy-banks/{id}/events`

List all events linked to a piggy bank

- operationId: `listEventByPiggyBank`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the piggy bank |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of piggy bank related events，返回 `PiggyBankEventArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PiggyBankEventArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<PiggyBankEventRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | PiggyBankEventProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选 |  |
| └ └ `updated_at` | date-time | 可选 |  |
| └ └ `amount` | amount | 可选 |  |
| └ └ `pc_amount` | amount | 可选 |  |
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
| └ └ `transaction_journal_id` | string | 可选 | The journal associated with the event. |
| └ └ `transaction_group_id` | string | 可选 | The transaction group associated with the event. |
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
curl -X GET 'http://<实例地址>/api/v1/piggy-banks/{id}/events?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/piggy-banks/{id}/attachments`

Lists all attachments

- operationId: `listAttachmentByPiggyBank`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the piggy bank. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of attachments，返回 `AttachmentArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `AttachmentArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<AttachmentRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | AttachmentProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `attachable_type` | ⟦Account|Budget|Bill|TransactionJournal|PiggyBank|Tag⟧ | 可选 |  |
| └ └ `attachable_id` | string | 可选 | ID of the model this attachment is linked to. |
| └ └ `hash` | string | 可选 | Hash of the file for basic duplicate detection. |
| └ └ `filename` | string | 可选 |  |
| └ └ `download_url` | string | 可选 |  |
| └ └ `upload_url` | string | 可选 |  |
| └ └ `title` | string | 可选 |  |
| └ └ `notes` | string | 可选 |  |
| └ └ `mime` | string | 可选（只读） |  |
| └ └ `size` | int32 | 可选（只读） |  |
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

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/piggy-banks/{id}/attachments?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/piggy-banks/{id}/accounts`

List all accounts linked to a piggy bank

- operationId: `listAccountByPiggyBank`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the piggy bank. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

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
curl -X GET 'http://<实例地址>/api/v1/piggy-banks/{id}/accounts?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/piggy-banks`

List all piggy banks

- operationId: `listPiggyBank`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of piggy banks，返回 `PiggyBankArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PiggyBankArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<PiggyBankRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | PiggyBankProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `percentage` | int32 | 可选（只读） | The percentage of the target amount that has been saved, if a target amount is set. |
| └ └ `start_date` | date-time | 可选 | The date you started with this piggy bank. |
| └ └ `target_date` | date-time | 可选 | The date you intend to finish saving money. |
| └ └ `order` | int32 | 可选 |  |
| └ └ `active` | boolean | 可选（只读） |  |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| └ └ `object_group_order` | int32 | 可选（只读） | The order of the group. At least 1, for the highest sorting. |
| └ └ `object_group_title` | string | 可选 | The name of the group. NULL if no group. |
| └ └ `accounts` | array<PiggyBankAccountRead> | 可选 |  |
| └ └ └ `account_id` | string | 可选（只读） | The ID of the account. |
| └ └ └ `name` | string | 可选（只读） |  |
| └ └ └ `current_amount` | amount | 可选 |  |
| └ └ └ `pc_current_amount` | amount | 可选 | If convertToPrimary is on, this will show the amount in the primary currency. |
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
| └ └ `target_amount` | amount | 必填 |  |
| └ └ `pc_target_amount` | amount | 可选 | The target amount in the primary currency of the administration. |
| └ └ `current_amount` | amount | 可选 |  |
| └ └ `pc_current_amount` | amount | 可选 | The current amount in the primary currency of the administration. |
| └ └ `left_to_save` | string | 可选 |  |
| └ └ `pc_left_to_save` | string | 可选 |  |
| └ └ `save_per_month` | string | 可选（只读） |  |
| └ └ `pc_save_per_month` | string | 可选（只读） |  |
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
curl -X GET 'http://<实例地址>/api/v1/piggy-banks?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/piggy-banks`

Store a new piggy bank

- operationId: `storePiggyBank`

**请求体 `PiggyBankStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `name` | string | 必填 |  |
| `accounts` | array<PiggyBankAccountStore> | 可选 |  |
| └ `id` | string | 必填 | The ID of the account. |
| └ `name` | string | 可选 | The name of the account. |
| └ `current_amount` | amount | 可选 | The amount saved currently. |
| `target_amount` | amount | 必填 |  |
| `current_amount` | amount | 可选 |  |
| `start_date` | date | 必填 | The date you started with this piggy bank. |
| `target_date` | date | 可选 | The date you intend to finish saving money. |
| `order` | int32 | 可选 |  |
| `active` | boolean | 可选（只读） |  |
| `notes` | string | 可选 |  |
| `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| `object_group_title` | string | 可选 | The name of the group. NULL if no group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New piggy bank stored, result in response.，返回 `PiggyBankSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PiggyBankSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | PiggyBankRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | PiggyBankProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `percentage` | int32 | 可选（只读） | The percentage of the target amount that has been saved, if a target amount is set. |
| └ └ `start_date` | date-time | 可选 | The date you started with this piggy bank. |
| └ └ `target_date` | date-time | 可选 | The date you intend to finish saving money. |
| └ └ `order` | int32 | 可选 |  |
| └ └ `active` | boolean | 可选（只读） |  |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| └ └ `object_group_order` | int32 | 可选（只读） | The order of the group. At least 1, for the highest sorting. |
| └ └ `object_group_title` | string | 可选 | The name of the group. NULL if no group. |
| └ └ `accounts` | array<PiggyBankAccountRead> | 可选 |  |
| └ └ └ `account_id` | string | 可选（只读） | The ID of the account. |
| └ └ └ `name` | string | 可选（只读） |  |
| └ └ └ `current_amount` | amount | 可选 |  |
| └ └ └ `pc_current_amount` | amount | 可选 | If convertToPrimary is on, this will show the amount in the primary currency. |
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
| └ └ `target_amount` | amount | 必填 |  |
| └ └ `pc_target_amount` | amount | 可选 | The target amount in the primary currency of the administration. |
| └ └ `current_amount` | amount | 可选 |  |
| └ └ `pc_current_amount` | amount | 可选 | The current amount in the primary currency of the administration. |
| └ └ `left_to_save` | string | 可选 |  |
| └ └ `pc_left_to_save` | string | 可选 |  |
| └ └ `save_per_month` | string | 可选（只读） |  |
| └ └ `pc_save_per_month` | string | 可选（只读） |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/piggy-banks?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"name": "New digital camera", "target_amount": "123.45", "current_amount": "123.45", "start_date": "2026-11-01", "target_date": "2026-11-30", "order": 5, "notes": "Some notes", "object_group_id": "5", "object_group_title": "Example Group"}'
```

---

## `GET /v1/piggy-banks/{id}`

Get a single piggy bank

- operationId: `getPiggyBank`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the piggy bank. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested piggy bank，返回 `PiggyBankSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PiggyBankSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | PiggyBankRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | PiggyBankProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `percentage` | int32 | 可选（只读） | The percentage of the target amount that has been saved, if a target amount is set. |
| └ └ `start_date` | date-time | 可选 | The date you started with this piggy bank. |
| └ └ `target_date` | date-time | 可选 | The date you intend to finish saving money. |
| └ └ `order` | int32 | 可选 |  |
| └ └ `active` | boolean | 可选（只读） |  |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| └ └ `object_group_order` | int32 | 可选（只读） | The order of the group. At least 1, for the highest sorting. |
| └ └ `object_group_title` | string | 可选 | The name of the group. NULL if no group. |
| └ └ `accounts` | array<PiggyBankAccountRead> | 可选 |  |
| └ └ └ `account_id` | string | 可选（只读） | The ID of the account. |
| └ └ └ `name` | string | 可选（只读） |  |
| └ └ └ `current_amount` | amount | 可选 |  |
| └ └ └ `pc_current_amount` | amount | 可选 | If convertToPrimary is on, this will show the amount in the primary currency. |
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
| └ └ `target_amount` | amount | 必填 |  |
| └ └ `pc_target_amount` | amount | 可选 | The target amount in the primary currency of the administration. |
| └ └ `current_amount` | amount | 可选 |  |
| └ └ `pc_current_amount` | amount | 可选 | The current amount in the primary currency of the administration. |
| └ └ `left_to_save` | string | 可选 |  |
| └ └ `pc_left_to_save` | string | 可选 |  |
| └ └ `save_per_month` | string | 可选（只读） |  |
| └ └ `pc_save_per_month` | string | 可选（只读） |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/piggy-banks/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/piggy-banks/{id}`

Update existing piggy bank

- operationId: `updatePiggyBank`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the piggy bank |

**请求体 `PiggyBankUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `name` | string | 可选 |  |
| `accounts` | array<PiggyBankAccountUpdate> | 可选 |  |
| └ `account_id` | string | 可选 | The ID of the account. |
| └ `name` | string | 可选 | The name of the account. |
| └ `current_amount` | amount | 可选 | The amount saved currently. |
| `currency_id` | string | 可选（只读） |  |
| `currency_code` | string | 可选（只读） |  |
| `target_amount` | amount | 可选 |  |
| `start_date` | date | 可选 | The date you started with this piggy bank. |
| `target_date` | date | 可选 | The date you intend to finish saving money. |
| `order` | int32 | 可选 |  |
| `active` | boolean | 可选（只读） |  |
| `notes` | string | 可选 |  |
| `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| `object_group_title` | string | 可选 | The name of the group. NULL if no group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated piggy bank stored, result in response，返回 `PiggyBankSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PiggyBankSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | PiggyBankRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | PiggyBankProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `percentage` | int32 | 可选（只读） | The percentage of the target amount that has been saved, if a target amount is set. |
| └ └ `start_date` | date-time | 可选 | The date you started with this piggy bank. |
| └ └ `target_date` | date-time | 可选 | The date you intend to finish saving money. |
| └ └ `order` | int32 | 可选 |  |
| └ └ `active` | boolean | 可选（只读） |  |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| └ └ `object_group_order` | int32 | 可选（只读） | The order of the group. At least 1, for the highest sorting. |
| └ └ `object_group_title` | string | 可选 | The name of the group. NULL if no group. |
| └ └ `accounts` | array<PiggyBankAccountRead> | 可选 |  |
| └ └ └ `account_id` | string | 可选（只读） | The ID of the account. |
| └ └ └ `name` | string | 可选（只读） |  |
| └ └ └ `current_amount` | amount | 可选 |  |
| └ └ └ `pc_current_amount` | amount | 可选 | If convertToPrimary is on, this will show the amount in the primary currency. |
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
| └ └ `target_amount` | amount | 必填 |  |
| └ └ `pc_target_amount` | amount | 可选 | The target amount in the primary currency of the administration. |
| └ └ `current_amount` | amount | 可选 |  |
| └ └ `pc_current_amount` | amount | 可选 | The current amount in the primary currency of the administration. |
| └ └ `left_to_save` | string | 可选 |  |
| └ └ `pc_left_to_save` | string | 可选 |  |
| └ └ `save_per_month` | string | 可选（只读） |  |
| └ └ `pc_save_per_month` | string | 可选（只读） |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/piggy-banks/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"name": "New digital camera", "target_amount": "123.45", "start_date": "2026-11-01", "target_date": "2026-11-30", "order": 5, "notes": "Some notes", "object_group_id": "5", "object_group_title": "Example Group"}'
```

---

## `DELETE /v1/piggy-banks/{id}`

Delete a piggy bank

- operationId: `deletePiggyBank`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the piggy bank. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Piggy bank deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/piggy-banks/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
