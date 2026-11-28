# 自动补全 (autocomplete)

> 组标签 `autocomplete` · 15 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/autocomplete/accounts` | Returns all accounts of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/bills` | Returns all bills of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/budgets` | Returns all budgets of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/categories` | Returns all categories of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/currencies` | Returns all currencies of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/object-groups` | Returns all object groups of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/piggy-banks` | Returns all piggy banks of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/recurring` | Returns all recurring transactions of the user returned in a basic auto-complete |
| `GET` | `/v1/autocomplete/rule-groups` | Returns all rule groups of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/rules` | Returns all rules of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/subscriptions` | Returns all subscriptions of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/tags` | Returns all tags of the user returned in a basic auto-complete array |
| `GET` | `/v1/autocomplete/transaction-types` | Returns all transaction types returned in a basic auto-complete array. English o |
| `GET` | `/v1/autocomplete/transactions` | Returns all transaction descriptions of the user returned in a basic auto-comple |
| `GET` | `/v1/autocomplete/transactions-with-meta` | Returns all transactions, complemented with meta information |

---

## `GET /v1/autocomplete/accounts`

Returns all accounts of the user returned in a basic auto-complete array

- operationId: `getAccountsAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |
| `date` | string |  | If the account is an asset account or a liability, the autocomplete will also return the balance of the account on this date in the AC title. |
| `types` | array |  | Optional filter on the account type(s) used in the autocomplete. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of accounts with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/accounts?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/bills`

Returns all bills of the user returned in a basic auto-complete array

- operationId: `getBillsAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of bills with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/bills?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/budgets`

Returns all budgets of the user returned in a basic auto-complete array

- operationId: `getBudgetsAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of budgets with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/budgets?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/categories`

Returns all categories of the user returned in a basic auto-complete array

- operationId: `getCategoriesAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of categories with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/categories?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/currencies`

Returns all currencies of the user returned in a basic auto-complete array

- operationId: `getCurrenciesAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of currencies with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/currencies?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/object-groups`

Returns all object groups of the user returned in a basic auto-complete array

- operationId: `getObjectGroupsAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of object groups with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/object-groups?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/piggy-banks`

Returns all piggy banks of the user returned in a basic auto-complete array

- operationId: `getPiggiesAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of piggy banks with basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/piggy-banks?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/recurring`

Returns all recurring transactions of the user returned in a basic auto-complete array

- operationId: `getRecurringAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of recurring transactions with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/recurring?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/rule-groups`

Returns all rule groups of the user returned in a basic auto-complete array

- operationId: `getRuleGroupsAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of rule groups with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/rule-groups?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/rules`

Returns all rules of the user returned in a basic auto-complete array

- operationId: `getRulesAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of rules with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/rules?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/subscriptions`

Returns all subscriptions of the user returned in a basic auto-complete array

- operationId: `getSubscriptionsAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of subscriptions with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/subscriptions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/tags`

Returns all tags of the user returned in a basic auto-complete array

- operationId: `getTagAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of tags with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/tags?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/transaction-types`

Returns all transaction types returned in a basic auto-complete array. English only

- operationId: `getTransactionTypesAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transaction types with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/transaction-types?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/transactions`

Returns all transaction descriptions of the user returned in a basic auto-complete array

- operationId: `getTransactionsAC`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transaction descriptions with very basic information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/transactions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/autocomplete/transactions-with-meta`

Returns all transactions, complemented with meta information

- operationId: `getTransactionsWithMeta`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string |  | The autocomplete search query. |
| `limit` | integer |  | The number of items returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Returns all transactions, complemented with meta information. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/autocomplete/transactions-with-meta?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
