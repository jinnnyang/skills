# 周期交易 (recurrences)

> 组标签 `recurrences` · 7 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/recurrences/{id}/transactions` | List all transactions created by a recurring transaction |
| `GET` | `/v1/recurrences` | List all recurring transactions |
| `POST` | `/v1/recurrences` | Store a new recurring transaction |
| `GET` | `/v1/recurrences/{id}` | Get a single recurring transaction |
| `PUT` | `/v1/recurrences/{id}` | Update existing recurring transaction |
| `DELETE` | `/v1/recurrences/{id}` | Delete a recurring transaction |
| `POST` | `/v1/recurrences/{id}/trigger` | Trigger the creation of a transaction for a specific recurring transaction |

---

## `GET /v1/recurrences/{id}/transactions`

List all transactions created by a recurring transaction

- operationId: `listTransactionByRecurrence`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the recurring transaction. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD. Both the start and end date must be present. |
| `end` | string |  | A date formatted YYYY-MM-DD. Both the start and end date must be present. |
| `type` | ⟦all|withdrawal|withdrawals|expense|deposit|deposits|income|transfer|transfers|opening_balance|reconciliation|special|specials|default⟧ |  | Optional filter on the transaction type(s) returned |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transactions，返回 `TransactionArray`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/recurrences/{id}/transactions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/recurrences`

List all recurring transactions

- operationId: `listRecurrence`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of recurring transactions.，返回 `RecurrenceArray`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/recurrences?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/recurrences`

Store a new recurring transaction

- operationId: `storeRecurrence`

**请求体 `RecurrenceStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦withdrawal|transfer|deposit⟧ | 必填 |  |
| `title` | string | 必填 |  |
| `description` | string | 可选 | Not to be confused with the description of the actual transaction(s) being created. |
| `first_date` | date | 必填 | First time the recurring transaction will fire. Must be after today. |
| `repeat_until` | date | 必填 | Date until the recurring transaction can fire. Use either this field or repetitions. |
| `nr_of_repetitions` | int32 | 可选 | Max number of created transactions. Use either this field or repeat_until. |
| `apply_rules` | boolean | 可选 | Whether or not to fire the rules after the creation of a transaction. |
| `active` | boolean | 可选 | If the recurrence is even active. |
| `notes` | string | 可选 |  |
| `repetitions` | array<RecurrenceRepetitionStore> | 必填 |  |
| └ `type` | ⟦daily|weekly|ndom|monthly|yearly⟧ | 必填 |  |
| └ `moment` | string | 必填 | Information that defined the type of repetition. - For 'daily', this is empty. - For 'weekly', it is day of the week between 1 and 7 (Monday - Sunday). - For 'ndom', it is '1,2' or '4,5' or something  |
| └ `skip` | int32 | 可选 | How many occurrences to skip. 0 means skip nothing. 1 means every other. |
| └ `weekend` | int32 | 可选 | How to respond when the recurring transaction falls in the weekend. Possible values: 1. Do nothing, just create it 2. Create no transaction. 3. Skip to the previous Friday. 4. Skip to the next Monday. |
| `transactions` | array<RecurrenceTransactionStore> | 必填 |  |
| └ `description` | string | 必填 |  |
| └ `amount` | amount | 必填 | Amount of the transaction. |
| └ `foreign_amount` | amount | 可选 | Foreign amount of the transaction. |
| └ `currency_id` | string | 可选 | Submit either a currency_id or a currency_code. |
| └ `currency_code` | string | 可选 | Submit either a currency_id or a currency_code. |
| └ `foreign_currency_id` | string | 可选 | Submit either a foreign_currency_id or a foreign_currency_code, or neither. |
| └ `foreign_currency_code` | string | 可选 | Submit either a foreign_currency_id or a foreign_currency_code, or neither. |
| └ `budget_id` | string | 可选 | The budget ID for this transaction. |
| └ `category_id` | string | 可选 | Category ID for this transaction. |
| └ `source_id` | string | 必填 | ID of the source account. |
| └ `destination_id` | string | 必填 | ID of the destination account. |
| └ `tags` | array<string> | 可选 | Array of tags. |
| └ `piggy_bank_id` | string | 可选 | Optional. |
| └ `bill_id` | string | 可选 | Optional. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New recurring transaction stored, result in response.，返回 `RecurrenceSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `RecurrenceSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | RecurrenceRead | 必填 |  |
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

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/recurrences?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"title": "Rent", "description": "Recurring transaction for the monthly rent", "first_date": "2026-11-30", "repeat_until": "2026-11-30", "nr_of_repetitions": 5, "apply_rules": true, "active": true, "notes": "Some notes"}'
```

---

## `GET /v1/recurrences/{id}`

Get a single recurring transaction

- operationId: `getRecurrence`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the recurring transaction. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested recurring transaction，返回 `RecurrenceSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `RecurrenceSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | RecurrenceRead | 必填 |  |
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

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/recurrences/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/recurrences/{id}`

Update existing recurring transaction

- operationId: `updateRecurrence`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the recurring transaction. |

**请求体 `RecurrenceUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string | 可选 |  |
| `description` | string | 可选 | Not to be confused with the description of the actual transaction(s) being created. |
| `first_date` | date | 可选 | First time the recurring transaction will fire. |
| `repeat_until` | date | 可选 | Date until when the recurring transaction can fire. After that date, it's basically inactive. Use either this field or repetitions. |
| `nr_of_repetitions` | int32 | 可选 | Max number of created transactions. Use either this field or repeat_until. |
| `apply_rules` | boolean | 可选 | Whether or not to fire the rules after the creation of a transaction. |
| `active` | boolean | 可选 | If the recurrence is even active. |
| `notes` | string | 可选 |  |
| `repetitions` | array<RecurrenceRepetitionUpdate> | 可选 |  |
| └ `type` | ⟦daily|weekly|ndom|monthly|yearly⟧ | 可选 |  |
| └ `moment` | string | 可选 | Information that defined the type of repetition. - For 'daily', this is empty. - For 'weekly', it is day of the week between 1 and 7 (Monday - Sunday). - For 'ndom', it is '1,2' or '4,5' or something  |
| └ `skip` | int32 | 可选 | How many occurrences to skip. 0 means skip nothing. 1 means every other. |
| └ `weekend` | int32 | 可选 | How to respond when the recurring transaction falls in the weekend. Possible values: 1. Do nothing, just create it 2. Create no transaction. 3. Skip to the previous Friday. 4. Skip to the next Monday. |
| `transactions` | array<RecurrenceTransactionUpdate> | 可选 |  |
| └ `id` | string | 必填 |  |
| └ `description` | string | 可选 |  |
| └ `amount` | amount | 可选 | Amount of the transaction. |
| └ `foreign_amount` | amount | 可选 | Foreign amount of the transaction. |
| └ `currency_id` | string | 可选 | Submit either a currency_id or a currency_code. |
| └ `currency_code` | string | 可选 | Submit either a currency_id or a currency_code. |
| └ `foreign_currency_id` | string | 可选 | Submit either a foreign_currency_id or a foreign_currency_code, or neither. |
| └ `budget_id` | string | 可选 | The budget ID for this transaction. |
| └ `category_id` | string | 可选 | Category ID for this transaction. |
| └ `source_id` | string | 可选 | ID of the source account. Submit either this or source_name. |
| └ `destination_id` | string | 可选 | ID of the destination account. Submit either this or destination_name. |
| └ `tags` | array<string> | 可选 | Array of tags. |
| └ `piggy_bank_id` | string | 可选 |  |
| └ `bill_id` | string | 可选 | Optional. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated recurring transaction stored, result in response，返回 `RecurrenceSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `RecurrenceSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | RecurrenceRead | 必填 |  |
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

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/recurrences/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"title": "Rent", "description": "Recurring transaction for the monthly rent", "first_date": "2026-11-30", "repeat_until": "2026-11-30", "nr_of_repetitions": 5, "apply_rules": true, "active": true, "notes": "Some notes"}'
```

---

## `DELETE /v1/recurrences/{id}`

Delete a recurring transaction

- operationId: `deleteRecurrence`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the recurring transaction. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Recurring transaction deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/recurrences/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/recurrences/{id}/trigger`

Trigger the creation of a transaction for a specific recurring transaction

- operationId: `triggerRecurrenceRecurrence`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the recurring transaction. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `date` | string | ✓ | A date formatted YYYY-MM-DD. This is the date for which you want the recurrence to fire. You can take the date from the list of occurrences in the recurring tra |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transactions (always just 1) created by the recurrence, or a list of zero (0) when there is nothing to create for this date.，返回 `TransactionArray`（字段展开见下） |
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
curl -X POST 'http://<实例地址>/api/v1/recurrences/{id}/trigger?page=1&date=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
