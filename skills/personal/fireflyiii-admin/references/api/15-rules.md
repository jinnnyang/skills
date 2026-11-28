# 规则 (rules)

> 组标签 `rules` · 8 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/rules/{id}/test` | Test which transactions would be hit by the rule. No changes will be made |
| `POST` | `/v1/rules/{id}/trigger` | Fire the rule on your transactions |
| `GET` | `/v1/rules` | List all rules |
| `POST` | `/v1/rules` | Store a new rule |
| `GET` | `/v1/rules/{id}` | Get a single rule |
| `PUT` | `/v1/rules/{id}` | Update existing rule |
| `DELETE` | `/v1/rules/{id}` | Delete an rule |
| `GET` | `/v1/rules/validate-expression` | Validate an action expression |

---

## `GET /v1/rules/{id}/test`

Test which transactions would be hit by the rule. No changes will be made

- operationId: `testRule`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the rule. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string |  | A date formatted YYYY-MM-DD, to limit the transactions the test will be applied to. Both the start date and the end date must be present. |
| `end` | string |  | A date formatted YYYY-MM-DD, to limit the transactions the test will be applied to. Both the start date and the end date must be present. |
| `accounts[]` | array |  | Limit the testing of the rule to these asset accounts or liabilities. Only asset accounts and liabilities will be accepted. Other types will be silently dropped |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transactions that would be changed by the rule. No changes will be made.，返回 `TransactionArray`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/rules/{id}/test?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/rules/{id}/trigger`

Fire the rule on your transactions

- operationId: `fireRule`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the rule. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string |  | A date formatted YYYY-MM-DD, to limit the transactions the actions will be applied to. If the start date is not present, it will be set to one year ago. If you  |
| `end` | string |  | A date formatted YYYY-MM-DD, to limit the transactions the actions will be applied to. If the end date is not present, it will be set to today. If you use this  |
| `accounts[]` | array |  | Limit the triggering of the rule to these asset accounts or liabilities. Only asset accounts and liabilities will be accepted. Other types will be silently drop |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | The rules in the group are executed. Due to the setup of this function (asynchronous job execution) the result cannot be displayed. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/rules/{id}/trigger?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/rules`

List all rules

- operationId: `listRule`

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
curl -X GET 'http://<实例地址>/api/v1/rules?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/rules`

Store a new rule

- operationId: `storeRule`

**请求体 `RuleStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string | 必填 |  |
| `description` | string | 可选 |  |
| `rule_group_id` | string | 必填 | ID of the rule group under which the rule must be stored. Either this field or rule_group_title is mandatory. |
| `rule_group_title` | string | 可选 | Title of the rule group under which the rule must be stored. Either this field or rule_group_id is mandatory. |
| `order` | int32 | 可选 |  |
| `trigger` | ⟦store-journal|update-journal|manual-activation⟧ | 必填 |  |
| `active` | boolean | 可选 | Whether or not the rule is even active. Default is true. |
| `strict` | boolean | 可选 | If the rule is set to be strict, ALL triggers must hit in order for the rule to fire. Otherwise, just one is enough. Default value is true. |
| `stop_processing` | boolean | 可选 | If this value is true and the rule is triggered, other rules after this one in the group will be skipped. Default value is false. |
| `triggers` | array<RuleTriggerStore> | 必填 |  |
| └ `type` | ⟦from_account_starts|from_account_ends|from_account_is|from_account_contains|to_account_starts|to_account_ends|to_account_is|to_account_contains|amount_less|amount_exactly|amount_more|description_starts|description_ends|description_contains⟧ | 必填 |  |
| └ `value` | string | 必填 | The accompanying value the trigger responds to. This value is often mandatory, but this depends on the trigger. |
| └ `order` | int32 | 可选 | Order of the trigger |
| └ `active` | boolean | 可选 | If the trigger is active. Defaults to true. |
| └ `prohibited` | boolean | 可选 | If 'prohibited' is true, this rule trigger will be negated. 'Description is' will become 'Description is NOT' etc. |
| └ `stop_processing` | boolean | 可选 | When true, other triggers will not be checked if this trigger was triggered. Defaults to false. |
| `actions` | array<RuleActionStore> | 必填 |  |
| └ `type` | ⟦user_action|set_category|clear_category|set_budget|clear_budget|add_tag|remove_tag|remove_all_tags|set_description|append_description|prepend_description|set_source_account|set_destination_account|set_notes⟧ | 必填 |  |
| └ `value` | string | 必填 | The accompanying value the action will set, change or update. Can be empty, but for some types this value is mandatory. |
| └ `order` | int32 | 可选 | Order of the action |
| └ `active` | boolean | 可选 | If the action is active. Defaults to true. |
| └ `stop_processing` | boolean | 可选 | When true, other actions will not be fired after this action has fired. Defaults to false. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New rule stored, result in response.，返回 `RuleSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `RuleSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | RuleRead | 必填 |  |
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

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/rules?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"title": "First rule title.", "description": "First rule description", "rule_group_id": "81", "rule_group_title": "New rule group", "order": 5, "active": true, "strict": true, "stop_processing": false}'
```

---

## `GET /v1/rules/{id}`

Get a single rule

- operationId: `getRule`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the object. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested rule，返回 `RuleSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `RuleSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | RuleRead | 必填 |  |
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

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/rules/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/rules/{id}`

Update existing rule

- operationId: `updateRule`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the object. |

**请求体 `RuleUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string | 可选 |  |
| `description` | string | 可选 |  |
| `rule_group_id` | string | 可选 | ID of the rule group under which the rule must be stored. Either this field or rule_group_title is mandatory. |
| `order` | int32 | 可选 |  |
| `trigger` | ⟦store-journal|update-journal|manual-activation⟧ | 可选 |  |
| `active` | boolean | 可选 | Whether or not the rule is even active. Default is true. |
| `strict` | boolean | 可选 | If the rule is set to be strict, ALL triggers must hit in order for the rule to fire. Otherwise, just one is enough. Default value is true. |
| `stop_processing` | boolean | 可选 | If this value is true and the rule is triggered, other rules after this one in the group will be skipped. Default value is false. |
| `triggers` | array<RuleTriggerUpdate> | 可选 |  |
| └ `type` | ⟦from_account_starts|from_account_ends|from_account_is|from_account_contains|to_account_starts|to_account_ends|to_account_is|to_account_contains|amount_less|amount_exactly|amount_more|description_starts|description_ends|description_contains⟧ | 可选 |  |
| └ `value` | string | 可选 | The accompanying value the trigger responds to. This value is often mandatory, but this depends on the trigger. If the rule trigger is something like 'has any tag', submit the string 'true'. |
| └ `order` | int32 | 可选 | Order of the trigger |
| └ `active` | boolean | 可选 | If the trigger is active. |
| └ `stop_processing` | boolean | 可选 | When true, other triggers will not be checked if this trigger was triggered. |
| `actions` | array<RuleActionUpdate> | 可选 |  |
| └ `type` | ⟦user_action|set_category|clear_category|set_budget|clear_budget|add_tag|remove_tag|remove_all_tags|set_description|append_description|prepend_description|set_source_account|set_destination_account|set_notes⟧ | 可选 |  |
| └ `value` | string | 可选 | The accompanying value the action will set, change or update. Can be empty, but for some types this value is mandatory. |
| └ `order` | int32 | 可选 | Order of the action |
| └ `active` | boolean | 可选 | If the action is active. |
| └ `stop_processing` | boolean | 可选 | When true, other actions will not be fired after this action has fired. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated rule stored, result in response，返回 `RuleSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `RuleSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | RuleRead | 必填 |  |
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

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/rules/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"title": "First rule title.", "description": "First rule description", "rule_group_id": "81", "order": 5, "active": true, "strict": true, "stop_processing": false}'
```

---

## `DELETE /v1/rules/{id}`

Delete an rule

- operationId: `deleteRule`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the rule. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Rule deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/rules/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/rules/validate-expression`

Validate an action expression

- operationId: `validateActionExpression`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `expression` | string | ✓ | The action expression to validate. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The expression is valid. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/rules/validate-expression?page=1&expression=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
