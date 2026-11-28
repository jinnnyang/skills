# 账单/订阅 (bills)

> 组标签 `bills` · 16 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/bills/{id}/attachments` | List all attachments uploaded to the bill |
| `GET` | `/v1/bills/{id}/rules` | List all rules associated with the bill |
| `GET` | `/v1/bills/{id}/transactions` | List all transactions associated with the bill |
| `GET` | `/v1/bills` | List all bills |
| `POST` | `/v1/bills` | Store a new bill |
| `GET` | `/v1/bills/{id}` | Get a single bill |
| `PUT` | `/v1/bills/{id}` | Update existing bill |
| `DELETE` | `/v1/bills/{id}` | Delete a bill |
| `GET` | `/v1/subscriptions/{id}/attachments` | List all attachments uploaded to the subscription |
| `GET` | `/v1/subscriptions/{id}/rules` | List all rules associated with the subscription |
| `GET` | `/v1/subscriptions/{id}/transactions` | List all transactions associated with the subscription |
| `GET` | `/v1/subscriptions` | List all subscriptions |
| `POST` | `/v1/subscriptions` | Store a new subscription |
| `GET` | `/v1/subscriptions/{id}` | Get a single subscription |
| `PUT` | `/v1/subscriptions/{id}` | Update existing subscription |
| `DELETE` | `/v1/subscriptions/{id}` | Delete a subscription |

---

## `GET /v1/bills/{id}/attachments`

List all attachments uploaded to the bill

- operationId: `listAttachmentByBill`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the bill. |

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
curl -X GET 'http://<实例地址>/api/v1/bills/{id}/attachments?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/bills/{id}/rules`

List all rules associated with the bill

- operationId: `listRuleByBill`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the bill. |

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
curl -X GET 'http://<实例地址>/api/v1/bills/{id}/rules?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/bills/{id}/transactions`

List all transactions associated with the bill

- operationId: `listTransactionByBill`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the bill. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD. |
| `end` | string |  | A date formatted YYYY-MM-DD. |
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
curl -X GET 'http://<实例地址>/api/v1/bills/{id}/transactions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/bills`

List all bills

- operationId: `listBill`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD. If it is are added to the request, Firefly III will calculate the appropriate payment and paid dates. |
| `end` | string |  | A date formatted YYYY-MM-DD. If it is added to the request, Firefly III will calculate the appropriate payment and paid dates. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of bills，返回 `BillArray`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/bills?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/bills`

Store a new bill

- operationId: `storeBill`

**请求体 `BillStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `currency_id` | string | 可选 | Use either currency_id or currency_code |
| `currency_code` | string | 可选 | Use either currency_id or currency_code |
| `name` | string | 必填 |  |
| `amount_min` | amount | 必填 |  |
| `amount_max` | amount | 必填 |  |
| `date` | date-time | 必填 |  |
| `end_date` | date-time | 可选 | The date after which this bill is no longer valid or applicable |
| `extension_date` | date-time | 可选 | The date before which the bill must be renewed (or cancelled) |
| `repeat_freq` | ⟦weekly|monthly|quarterly|half-year|yearly⟧ | 必填 |  |
| `skip` | int32 | 可选 | How often the bill must be skipped. 1 means a bi-monthly bill. |
| `active` | boolean | 可选 | If the bill is active. |
| `notes` | string | 可选 |  |
| `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| `object_group_title` | string | 可选 | The name of the group. NULL if no group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New bill stored, result in response.，返回 `BillSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `BillSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | BillRead | 必填 |  |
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

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/bills?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"currency_id": "5", "currency_code": "EUR", "name": "Rent", "amount_min": "123.45", "amount_max": "123.45", "date": "2026-11-01T00:00:00+00:00", "end_date": "2026-11-30T23:59:59+00:00", "extension_date": "2026-11-30T23:59:59+00:00", "skip": 0, "active": true, "notes": "Some example notes", "object_group_id": "5", "object_group_title": "Example Group"}'
```

---

## `GET /v1/bills/{id}`

Get a single bill

- operationId: `getBill`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the bill. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string |  | A date formatted YYYY-MM-DD. If it is are added to the request, Firefly III will calculate the appropriate payment and paid dates. |
| `end` | string |  | A date formatted YYYY-MM-DD. If it is added to the request, Firefly III will calculate the appropriate payment and paid dates. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested bill，返回 `BillSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `BillSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | BillRead | 必填 |  |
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

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/bills/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/bills/{id}`

Update existing bill

- operationId: `updateBill`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the bill. |

**请求体 `BillUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `currency_id` | string | 可选 | Use either currency_id or currency_code |
| `currency_code` | string | 可选 | Use either currency_id or currency_code |
| `name` | string | 必填 |  |
| `amount_min` | amount | 可选 |  |
| `amount_max` | amount | 可选 |  |
| `date` | date-time | 可选 |  |
| `end_date` | date-time | 可选 | The date after which this bill is no longer valid or applicable |
| `extension_date` | date-time | 可选 | The date before which the bill must be renewed (or cancelled) |
| `repeat_freq` | ⟦weekly|monthly|quarterly|half-year|yearly⟧ | 可选 |  |
| `skip` | int32 | 可选 | How often the bill must be skipped. 1 means a bi-monthly bill. |
| `active` | boolean | 可选 | If the bill is active. |
| `notes` | string | 可选 |  |
| `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| `object_group_title` | string | 可选 | The name of the group. NULL if no group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated bill stored, result in response，返回 `BillSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `BillSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | BillRead | 必填 |  |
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

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/bills/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"currency_id": "5", "currency_code": "EUR", "name": "Rent", "amount_min": "123.45", "amount_max": "123.45", "date": "2026-11-01T00:00:00+00:00", "end_date": "2026-11-30T23:59:59+00:00", "extension_date": "2026-11-30T23:59:59+00:00", "skip": 0, "active": true, "notes": "Some example notes", "object_group_id": "5", "object_group_title": "Example Group"}'
```

---

## `DELETE /v1/bills/{id}`

Delete a bill

- operationId: `deleteBill`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the bill. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Bill deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/bills/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/subscriptions/{id}/attachments`

List all attachments uploaded to the subscription

- operationId: `listAttachmentBySubscription`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the subscription. |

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
curl -X GET 'http://<实例地址>/api/v1/subscriptions/{id}/attachments?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/subscriptions/{id}/rules`

List all rules associated with the subscription

- operationId: `listRuleBySubscription`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the subscription. |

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
curl -X GET 'http://<实例地址>/api/v1/subscriptions/{id}/rules?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/subscriptions/{id}/transactions`

List all transactions associated with the subscription

- operationId: `listTransactionBySubscription`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the subscription. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD. |
| `end` | string |  | A date formatted YYYY-MM-DD. |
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
curl -X GET 'http://<实例地址>/api/v1/subscriptions/{id}/transactions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/subscriptions`

List all subscriptions

- operationId: `listSubscription`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD. If it is are added to the request, Firefly III will calculate the appropriate payment and paid dates. |
| `end` | string |  | A date formatted YYYY-MM-DD. If it is added to the request, Firefly III will calculate the appropriate payment and paid dates. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of subscriptions，返回 `BillArray`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/subscriptions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/subscriptions`

Store a new subscription

- operationId: `storeSubscription`

**请求体 `BillStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `currency_id` | string | 可选 | Use either currency_id or currency_code |
| `currency_code` | string | 可选 | Use either currency_id or currency_code |
| `name` | string | 必填 |  |
| `amount_min` | amount | 必填 |  |
| `amount_max` | amount | 必填 |  |
| `date` | date-time | 必填 |  |
| `end_date` | date-time | 可选 | The date after which this bill is no longer valid or applicable |
| `extension_date` | date-time | 可选 | The date before which the bill must be renewed (or cancelled) |
| `repeat_freq` | ⟦weekly|monthly|quarterly|half-year|yearly⟧ | 必填 |  |
| `skip` | int32 | 可选 | How often the bill must be skipped. 1 means a bi-monthly bill. |
| `active` | boolean | 可选 | If the bill is active. |
| `notes` | string | 可选 |  |
| `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| `object_group_title` | string | 可选 | The name of the group. NULL if no group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New subscription stored, result in response.，返回 `BillSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `BillSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | BillRead | 必填 |  |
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

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/subscriptions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"currency_id": "5", "currency_code": "EUR", "name": "Rent", "amount_min": "123.45", "amount_max": "123.45", "date": "2026-11-01T00:00:00+00:00", "end_date": "2026-11-30T23:59:59+00:00", "extension_date": "2026-11-30T23:59:59+00:00", "skip": 0, "active": true, "notes": "Some example notes", "object_group_id": "5", "object_group_title": "Example Group"}'
```

---

## `GET /v1/subscriptions/{id}`

Get a single subscription

- operationId: `getSubscription`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the subscription. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string |  | A date formatted YYYY-MM-DD. If it is are added to the request, Firefly III will calculate the appropriate payment and paid dates. |
| `end` | string |  | A date formatted YYYY-MM-DD. If it is added to the request, Firefly III will calculate the appropriate payment and paid dates. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested subscription，返回 `BillSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `BillSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | BillRead | 必填 |  |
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

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/subscriptions/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/subscriptions/{id}`

Update existing subscription

- operationId: `updateSubscription`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the subscription. |

**请求体 `BillUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `currency_id` | string | 可选 | Use either currency_id or currency_code |
| `currency_code` | string | 可选 | Use either currency_id or currency_code |
| `name` | string | 必填 |  |
| `amount_min` | amount | 可选 |  |
| `amount_max` | amount | 可选 |  |
| `date` | date-time | 可选 |  |
| `end_date` | date-time | 可选 | The date after which this bill is no longer valid or applicable |
| `extension_date` | date-time | 可选 | The date before which the bill must be renewed (or cancelled) |
| `repeat_freq` | ⟦weekly|monthly|quarterly|half-year|yearly⟧ | 可选 |  |
| `skip` | int32 | 可选 | How often the bill must be skipped. 1 means a bi-monthly bill. |
| `active` | boolean | 可选 | If the bill is active. |
| `notes` | string | 可选 |  |
| `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| `object_group_title` | string | 可选 | The name of the group. NULL if no group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated subscription stored, result in response，返回 `BillSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `BillSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | BillRead | 必填 |  |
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

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/subscriptions/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"currency_id": "5", "currency_code": "EUR", "name": "Rent", "amount_min": "123.45", "amount_max": "123.45", "date": "2026-11-01T00:00:00+00:00", "end_date": "2026-11-30T23:59:59+00:00", "extension_date": "2026-11-30T23:59:59+00:00", "skip": 0, "active": true, "notes": "Some example notes", "object_group_id": "5", "object_group_title": "Example Group"}'
```

---

## `DELETE /v1/subscriptions/{id}`

Delete a subscription

- operationId: `deleteSubscription`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the subscription. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Subscription deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/subscriptions/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
