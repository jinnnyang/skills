# 数据导入导出/删除 (data)

> 组标签 `data` · 13 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/v1/data/bulk/transactions` | Bulk update transaction properties. For more information, see https://docs.firef |
| `DELETE` | `/v1/data/destroy` | Endpoint to destroy user data |
| `GET` | `/v1/data/export/accounts` | Export account data from Firefly III |
| `GET` | `/v1/data/export/bills` | Export bills from Firefly III |
| `GET` | `/v1/data/export/subscriptions` | Export subscriptions from Firefly III |
| `GET` | `/v1/data/export/budgets` | Export budgets and budget amount data from Firefly III |
| `GET` | `/v1/data/export/categories` | Export category data from Firefly III |
| `GET` | `/v1/data/export/piggy-banks` | Export piggy banks from Firefly III |
| `GET` | `/v1/data/export/recurring` | Export recurring transaction data from Firefly III |
| `GET` | `/v1/data/export/rules` | Export rule groups and rule data from Firefly III |
| `GET` | `/v1/data/export/tags` | Export tag data from Firefly III |
| `GET` | `/v1/data/export/transactions` | Export transaction data from Firefly III |
| `DELETE` | `/v1/data/purge` | Endpoint to purge user data |

---

## `POST /v1/data/bulk/transactions`

Bulk update transaction properties. For more information, see https://docs.firefly-iii.org/references/firefly-iii/api/specials/

- operationId: `bulkUpdateTransactions`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string | ✓ | The JSON query. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Empty response when the update was successful. A future improvement is to include the changed transactions. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/data/bulk/transactions?page=1&query=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `DELETE /v1/data/destroy`

Endpoint to destroy user data

- operationId: `destroyData`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `objects` | ⟦not_assets_liabilities|budgets|bills|piggy_banks|rules|recurring|categories|tags|object_groups|accounts|asset_accounts|expense_accounts|revenue_accounts|liabilities⟧ | ✓ | The type of data that you wish to destroy. You can only use one at a time. |
| `unused` | array |  | Only applies when "objects" is set to: not_assets_liabilities, accounts, asset_accounts, expense_accounts, revenue_accounts or liabilities. If set to true, only |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Empty response when data has been destroyed. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/data/destroy?page=1&objects=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/accounts`

Export account data from Firefly III

- operationId: `exportAccounts`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/accounts?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/bills`

Export bills from Firefly III

- operationId: `exportBills`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/bills?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/subscriptions`

Export subscriptions from Firefly III

- operationId: `exportSubscriptions`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/subscriptions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/budgets`

Export budgets and budget amount data from Firefly III

- operationId: `exportBudgets`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/budgets?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/categories`

Export category data from Firefly III

- operationId: `exportCategories`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/categories?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/piggy-banks`

Export piggy banks from Firefly III

- operationId: `exportPiggies`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/piggy-banks?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/recurring`

Export recurring transaction data from Firefly III

- operationId: `exportRecurring`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/recurring?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/rules`

Export rule groups and rule data from Firefly III

- operationId: `exportRules`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/rules?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/tags`

Export tag data from Firefly III

- operationId: `exportTags`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/tags?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/data/export/transactions`

Export transaction data from Firefly III

- operationId: `exportTransactions`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `accounts` | string |  | Limit the export of transactions to these accounts only. Only asset accounts will be accepted. Other types will be silently dropped. |
| `type` | ⟦csv⟧ |  | The file type the export file (CSV is currently the only option). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exported transaction in a file. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/data/export/transactions?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `DELETE /v1/data/purge`

Endpoint to purge user data

- operationId: `purgeData`

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Empty response when data has been purged. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/data/purge?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
