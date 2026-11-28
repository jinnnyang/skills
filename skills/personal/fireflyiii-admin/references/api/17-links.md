# 交易关联 (links)

> 组标签 `links` · 11 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/link-types/{id}/transactions` | List all transactions under this link type |
| `GET` | `/v1/link-types` | List all types of links |
| `POST` | `/v1/link-types` | Create a new link type |
| `GET` | `/v1/link-types/{id}` | Get single a link type |
| `PUT` | `/v1/link-types/{id}` | Update existing link type |
| `DELETE` | `/v1/link-types/{id}` | Permanently delete link type |
| `GET` | `/v1/transaction-links` | List all transaction links |
| `POST` | `/v1/transaction-links` | Create a new link between transactions |
| `GET` | `/v1/transaction-links/{id}` | Get a single link |
| `DELETE` | `/v1/transaction-links/{id}` | Permanently delete link between transactions |
| `PUT` | `/v1/transaction-links/{id}` | Update an existing link between transactions |

---

## `GET /v1/link-types/{id}/transactions`

List all transactions under this link type

- operationId: `listTransactionByLinkType`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the link type. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |
| `start` | string |  | A date formatted YYYY-MM-DD, to limit the results. |
| `end` | string |  | A date formatted YYYY-MM-DD, to limit the results. |
| `type` | ⟦all|withdrawal|withdrawals|expense|deposit|deposits|income|transfer|transfers|opening_balance|reconciliation|special|specials|default⟧ |  | Optional filter on the transaction type(s) returned. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transactions |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/link-types/{id}/transactions?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/link-types`

List all types of links

- operationId: `listLinkType`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of link types.，返回 `LinkTypeArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `LinkTypeArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<LinkTypeRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | LinkType | 必填 |  |
| └ └ `name` | string | 必填 |  |
| └ └ `inward` | string | 必填 |  |
| └ └ `outward` | string | 必填 |  |
| └ └ `editable` | boolean | 可选（只读） |  |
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
curl -X GET 'http://<实例地址>/api/v1/link-types?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/link-types`

Create a new link type

- operationId: `storeLinkType`

**请求体 `LinkType`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `name` | string | 必填 |  |
| `inward` | string | 必填 |  |
| `outward` | string | 必填 |  |
| `editable` | boolean | 可选（只读） |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New link type stored, result in response.，返回 `LinkTypeSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `LinkTypeSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | LinkTypeRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | LinkType | 必填 |  |
| └ └ `name` | string | 必填 |  |
| └ └ `inward` | string | 必填 |  |
| └ └ `outward` | string | 必填 |  |
| └ └ `editable` | boolean | 可选（只读） |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/link-types?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"name": "Paid", "inward": "is (partially) paid for by", "outward": "(partially) pays for"}'
```

---

## `GET /v1/link-types/{id}`

Get single a link type

- operationId: `getLinkType`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the link type. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested link type，返回 `LinkTypeSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `LinkTypeSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | LinkTypeRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | LinkType | 必填 |  |
| └ └ `name` | string | 必填 |  |
| └ └ `inward` | string | 必填 |  |
| └ └ `outward` | string | 必填 |  |
| └ └ `editable` | boolean | 可选（只读） |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/link-types/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/link-types/{id}`

Update existing link type

- operationId: `updateLinkType`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the link type. |

**请求体 `LinkTypeUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `name` | string | 可选 |  |
| `inward` | string | 可选 |  |
| `outward` | string | 可选 |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated link type stored, result in response，返回 `LinkTypeSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `LinkTypeSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | LinkTypeRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | LinkType | 必填 |  |
| └ └ `name` | string | 必填 |  |
| └ └ `inward` | string | 必填 |  |
| └ └ `outward` | string | 必填 |  |
| └ └ `editable` | boolean | 可选（只读） |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/link-types/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"name": "Paid", "inward": "is (partially) paid for by", "outward": "(partially) pays for"}'
```

---

## `DELETE /v1/link-types/{id}`

Permanently delete link type

- operationId: `deleteLinkType`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the link type. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Link type deleted |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/link-types/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/transaction-links`

List all transaction links

- operationId: `listTransactionLink`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of transaction links，返回 `TransactionLinkArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `TransactionLinkArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<TransactionLinkRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | TransactionLink | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `link_type_id` | string | 必填 | The link type ID to use. You can also use the link_type_name field. |
| └ └ `link_type_name` | string | 可选 | The link type name to use. You can also use the link_type_id field. |
| └ └ `inward_id` | string | 必填 | The inward transaction transaction_journal_id for the link. This becomes the 'is paid by' transaction of the set. |
| └ └ `outward_id` | string | 必填 | The outward transaction transaction_journal_id for the link. This becomes the 'pays for' transaction of the set. |
| └ └ `notes` | string | 可选 | Optional. Some notes. |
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
curl -X GET 'http://<实例地址>/api/v1/transaction-links?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/transaction-links`

Create a new link between transactions

- operationId: `storeTransactionLink`

**请求体 `TransactionLinkStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `link_type_id` | string | 必填 | The link type ID to use. You can also use the link_type_name field. |
| `link_type_name` | string | 可选 | The link type name to use. You can also use the link_type_id field. |
| `inward_id` | string | 必填 | The inward transaction transaction_journal_id for the link. This becomes the 'is paid by' transaction of the set. |
| `outward_id` | string | 必填 | The outward transaction transaction_journal_id for the link. This becomes the 'pays for' transaction of the set. |
| `notes` | string | 可选 | Optional. Some notes. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New transaction link stored, result in response.，返回 `TransactionLinkSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `TransactionLinkSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | TransactionLinkRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | TransactionLink | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `link_type_id` | string | 必填 | The link type ID to use. You can also use the link_type_name field. |
| └ └ `link_type_name` | string | 可选 | The link type name to use. You can also use the link_type_id field. |
| └ └ `inward_id` | string | 必填 | The inward transaction transaction_journal_id for the link. This becomes the 'is paid by' transaction of the set. |
| └ └ `outward_id` | string | 必填 | The outward transaction transaction_journal_id for the link. This becomes the 'pays for' transaction of the set. |
| └ └ `notes` | string | 可选 | Optional. Some notes. |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/transaction-links?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"link_type_id": "5", "link_type_name": "Is paid by", "inward_id": "131", "outward_id": "131", "notes": "Some example notes"}'
```

---

## `GET /v1/transaction-links/{id}`

Get a single link

- operationId: `getTransactionLink`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the transaction link. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested link，返回 `TransactionLinkSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `TransactionLinkSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | TransactionLinkRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | TransactionLink | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `link_type_id` | string | 必填 | The link type ID to use. You can also use the link_type_name field. |
| └ └ `link_type_name` | string | 可选 | The link type name to use. You can also use the link_type_id field. |
| └ └ `inward_id` | string | 必填 | The inward transaction transaction_journal_id for the link. This becomes the 'is paid by' transaction of the set. |
| └ └ `outward_id` | string | 必填 | The outward transaction transaction_journal_id for the link. This becomes the 'pays for' transaction of the set. |
| └ └ `notes` | string | 可选 | Optional. Some notes. |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/transaction-links/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `DELETE /v1/transaction-links/{id}`

Permanently delete link between transactions

- operationId: `deleteTransactionLink`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the transaction link. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Transaction link deleted |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/transaction-links/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/transaction-links/{id}`

Update an existing link between transactions

- operationId: `updateTransactionLink`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the transaction link. |

**请求体 `TransactionLinkUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `link_type_id` | string | 可选 | The link type ID to use. Use this field OR use the link_type_name field. |
| `link_type_name` | string | 可选 | The link type name to use. Use this field OR use the link_type_id field. |
| `inward_id` | string | 可选 | The inward transaction transaction_journal_id for the link. This becomes the 'is paid by' transaction of the set. |
| `outward_id` | string | 可选 | The outward transaction transaction_journal_id for the link. This becomes the 'pays for' transaction of the set. |
| `notes` | string | 可选 | Optional. Some notes. If you submit an empty string the current notes will be removed |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated link type stored, result in response，返回 `TransactionLinkSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `TransactionLinkSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | TransactionLinkRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | TransactionLink | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `link_type_id` | string | 必填 | The link type ID to use. You can also use the link_type_name field. |
| └ └ `link_type_name` | string | 可选 | The link type name to use. You can also use the link_type_id field. |
| └ └ `inward_id` | string | 必填 | The inward transaction transaction_journal_id for the link. This becomes the 'is paid by' transaction of the set. |
| └ └ `outward_id` | string | 必填 | The outward transaction transaction_journal_id for the link. This becomes the 'pays for' transaction of the set. |
| └ └ `notes` | string | 可选 | Optional. Some notes. |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/transaction-links/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"link_type_id": "5", "link_type_name": "Is paid by", "inward_id": "131", "outward_id": "131", "notes": "Some example notes"}'
```
