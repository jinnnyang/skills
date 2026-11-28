# 分类 (categories)

> 组标签 `categories` · 7 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/categories/{id}/transactions` | List all transactions in a category |
| `GET` | `/v1/categories/{id}/attachments` | Lists all attachments |
| `GET` | `/v1/categories` | List all categories |
| `POST` | `/v1/categories` | Store a new category |
| `GET` | `/v1/categories/{id}` | Get a single category |
| `PUT` | `/v1/categories/{id}` | Update existing category |
| `DELETE` | `/v1/categories/{id}` | Delete a category |

---

## `GET /v1/categories/{id}/transactions`

List all transactions in a category

- operationId: `listTransactionByCategory`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the category. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD, to limit the result list. |
| `end` | string |  | A date formatted YYYY-MM-DD, to limit the result list. |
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
curl -X GET 'http://<实例地址>/api/v1/categories/{id}/transactions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/categories/{id}/attachments`

Lists all attachments

- operationId: `listAttachmentByCategory`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the category. |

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
curl -X GET 'http://<实例地址>/api/v1/categories/{id}/attachments?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/categories`

List all categories

- operationId: `listCategory`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of categories.，返回 `CategoryArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CategoryArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<CategoryRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | CategoryProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `color` | string | 可选 | The color of the category in HEX format. Firefly III does not use this field, but your app might. |
| └ └ `last_activity` | date-time | 可选 | Last activity of the category. |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_has_currency_setting` | boolean | 可选 | This object never has its own currency setting, so this value is always false. |
| └ └ `primary_currency_id` | string | 可选（只读） | The currency ID of the administration's primary currency. |
| └ └ `primary_currency_name` | string | 可选（只读） | The currency name of the administration's primary currency. |
| └ └ `primary_currency_code` | string | 可选（只读） | The currency code of the administration's primary currency. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | The currency symbol of the administration's primary currency. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | The currency decimal places of the administration's primary currency. |
| └ └ `spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `earned` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) earned in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_earned` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) earned in the primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `transferred` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) transferred in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_transferred` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) transferred in primary currency in the database for this category. ONLY present when start and date are set. |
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
curl -X GET 'http://<实例地址>/api/v1/categories?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/categories`

Store a new category

- operationId: `storeCategory`

**请求体 `CategoryStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `name` | string | 必填 |  |
| `notes` | string | 可选 |  |
| `color` | string | 可选 | The color of the category in HEX format. Firefly III does not use this field, but your app might. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New category stored, result in response.，返回 `CategorySingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CategorySingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CategoryRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | CategoryProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `color` | string | 可选 | The color of the category in HEX format. Firefly III does not use this field, but your app might. |
| └ └ `last_activity` | date-time | 可选 | Last activity of the category. |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_has_currency_setting` | boolean | 可选 | This object never has its own currency setting, so this value is always false. |
| └ └ `primary_currency_id` | string | 可选（只读） | The currency ID of the administration's primary currency. |
| └ └ `primary_currency_name` | string | 可选（只读） | The currency name of the administration's primary currency. |
| └ └ `primary_currency_code` | string | 可选（只读） | The currency code of the administration's primary currency. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | The currency symbol of the administration's primary currency. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | The currency decimal places of the administration's primary currency. |
| └ └ `spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `earned` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) earned in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_earned` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) earned in the primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `transferred` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) transferred in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_transferred` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) transferred in primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/categories?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"name": "Lunch", "notes": "Some example notes", "color": "FF0000"}'
```

---

## `GET /v1/categories/{id}`

Get a single category

- operationId: `getCategory`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the category. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string |  | A date formatted YYYY-MM-DD, to show spent and earned info. |
| `end` | string |  | A date formatted YYYY-MM-DD, to show spent and earned info. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested category，返回 `CategorySingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CategorySingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CategoryRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | CategoryProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `color` | string | 可选 | The color of the category in HEX format. Firefly III does not use this field, but your app might. |
| └ └ `last_activity` | date-time | 可选 | Last activity of the category. |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_has_currency_setting` | boolean | 可选 | This object never has its own currency setting, so this value is always false. |
| └ └ `primary_currency_id` | string | 可选（只读） | The currency ID of the administration's primary currency. |
| └ └ `primary_currency_name` | string | 可选（只读） | The currency name of the administration's primary currency. |
| └ └ `primary_currency_code` | string | 可选（只读） | The currency code of the administration's primary currency. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | The currency symbol of the administration's primary currency. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | The currency decimal places of the administration's primary currency. |
| └ └ `spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `earned` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) earned in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_earned` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) earned in the primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `transferred` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) transferred in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_transferred` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) transferred in primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/categories/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/categories/{id}`

Update existing category

- operationId: `updateCategory`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the category. |

**请求体 `CategoryUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `name` | string | 必填 |  |
| `notes` | string | 可选 |  |
| `color` | string | 可选 | The color of the category in HEX format. Firefly III does not use this field, but your app might. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated category stored, result in response，返回 `CategorySingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CategorySingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CategoryRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | CategoryProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `color` | string | 可选 | The color of the category in HEX format. Firefly III does not use this field, but your app might. |
| └ └ `last_activity` | date-time | 可选 | Last activity of the category. |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_has_currency_setting` | boolean | 可选 | This object never has its own currency setting, so this value is always false. |
| └ └ `primary_currency_id` | string | 可选（只读） | The currency ID of the administration's primary currency. |
| └ └ `primary_currency_name` | string | 可选（只读） | The currency name of the administration's primary currency. |
| └ └ `primary_currency_code` | string | 可选（只读） | The currency code of the administration's primary currency. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | The currency symbol of the administration's primary currency. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | The currency decimal places of the administration's primary currency. |
| └ └ `spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_spent` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) spent in the primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `earned` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) earned in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_earned` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) earned in the primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `transferred` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) transferred in the currencies in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |
| └ └ `pc_transferred` | array<ArrayEntryWithCurrencyAndSum> | 可选（只读） | Amount(s) transferred in primary currency in the database for this category. ONLY present when start and date are set. |
| └ └ └ `currency_id` | string | 可选 |  |
| └ └ └ `currency_code` | string | 可选 |  |
| └ └ └ `currency_symbol` | string | 可选 |  |
| └ └ └ `currency_decimal_places` | int32 | 可选 | Number of decimals supported by the currency |
| └ └ └ `sum` | amount | 可选 | The amount earned, spent or transferred. |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/categories/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"name": "Lunch", "notes": "Some example notes", "color": "FF0000"}'
```

---

## `DELETE /v1/categories/{id}`

Delete a category

- operationId: `deleteCategory`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the category. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Category deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/categories/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
