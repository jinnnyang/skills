# Webhooks

> 组标签 `webhooks` · 13 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/webhooks/{id}/messages` | Get all the messages of a single webhook |
| `GET` | `/v1/webhooks/{id}/messages/{messageId}` | Get a single message from a webhook |
| `DELETE` | `/v1/webhooks/{id}/messages/{messageId}` | Delete a webhook message |
| `GET` | `/v1/webhooks/{id}/messages/{messageId}/attempts` | Get all the failed attempts of a single webhook message |
| `GET` | `/v1/webhooks/{id}/messages/{messageId}/attempts/{attemptId}` | Get a single failed attempt from a single webhook message |
| `DELETE` | `/v1/webhooks/{id}/messages/{messageId}/attempts/{attemptId}` | Delete a webhook attempt |
| `POST` | `/v1/webhooks/{id}/submit` | Submit messages for a webhook |
| `POST` | `/v1/webhooks/{id}/trigger-transaction/{transactionId}` | Trigger webhook for a given transaction |
| `GET` | `/v1/webhooks` | List all webhooks |
| `POST` | `/v1/webhooks` | Store a new webhook |
| `GET` | `/v1/webhooks/{id}` | Get a single webhook |
| `PUT` | `/v1/webhooks/{id}` | Update existing webhook |
| `DELETE` | `/v1/webhooks/{id}` | Delete a webhook |

---

## `GET /v1/webhooks/{id}/messages`

Get all the messages of a single webhook

- operationId: `getWebhookMessages`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of webhook messages.，返回 `WebhookMessageArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `WebhookMessageArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<WebhookMessageRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | WebhookMessage | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `sent` | boolean | 可选 | If this message is sent yet. |
| └ └ `errored` | boolean | 可选 | If this message has errored out. |
| └ └ `webhook_id` | string | 可选 | The ID of the webhook this message belongs to. |
| └ └ `uuid` | string | 可选 | Long UUID string for identification of this webhook message. |
| └ └ `message` | string | 可选 | The actual message that is sent or will be sent as JSON string. |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/webhooks/{id}/messages?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/webhooks/{id}/messages/{messageId}`

Get a single message from a webhook

- operationId: `getSingleWebhookMessage`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |
| `{messageId}` | integer | The webhook message ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A single webhook message.，返回 `WebhookMessageSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `WebhookMessageSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | WebhookMessageRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | WebhookMessage | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `sent` | boolean | 可选 | If this message is sent yet. |
| └ └ `errored` | boolean | 可选 | If this message has errored out. |
| └ └ `webhook_id` | string | 可选 | The ID of the webhook this message belongs to. |
| └ └ `uuid` | string | 可选 | Long UUID string for identification of this webhook message. |
| └ └ `message` | string | 可选 | The actual message that is sent or will be sent as JSON string. |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/webhooks/{id}/messages/{messageId}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `DELETE /v1/webhooks/{id}/messages/{messageId}`

Delete a webhook message

- operationId: `deleteWebhookMessage`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |
| `{messageId}` | integer | The webhook message ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Webhook message deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/webhooks/{id}/messages/{messageId}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/webhooks/{id}/messages/{messageId}/attempts`

Get all the failed attempts of a single webhook message

- operationId: `getWebhookMessageAttempts`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |
| `{messageId}` | integer | The webhook message ID. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of webhook attempts.，返回 `WebhookAttemptArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `WebhookAttemptArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<WebhookAttemptRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | WebhookAttempt | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `webhook_message_id` | string | 可选 | The ID of the webhook message this attempt belongs to. |
| └ └ `status_code` | int32 | 可选 | The HTTP status code of the error, if any. |
| └ └ `logs` | string | 可选 | Internal log for this attempt. May contain sensitive user data. |
| └ └ `response` | amount | 可选 | Webhook receiver response for this attempt, if any. May contain sensitive user data. |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/webhooks/{id}/messages/{messageId}/attempts?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/webhooks/{id}/messages/{messageId}/attempts/{attemptId}`

Get a single failed attempt from a single webhook message

- operationId: `getSingleWebhookMessageAttempt`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |
| `{messageId}` | integer | The webhook message ID. |
| `{attemptId}` | integer | The webhook attempt ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A single webhook attempt.，返回 `WebhookAttemptSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `WebhookAttemptSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | WebhookAttemptRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | WebhookAttempt | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `webhook_message_id` | string | 可选 | The ID of the webhook message this attempt belongs to. |
| └ └ `status_code` | int32 | 可选 | The HTTP status code of the error, if any. |
| └ └ `logs` | string | 可选 | Internal log for this attempt. May contain sensitive user data. |
| └ └ `response` | amount | 可选 | Webhook receiver response for this attempt, if any. May contain sensitive user data. |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/webhooks/{id}/messages/{messageId}/attempts/{attemptId}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `DELETE /v1/webhooks/{id}/messages/{messageId}/attempts/{attemptId}`

Delete a webhook attempt

- operationId: `deleteWebhookMessageAttempt`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |
| `{messageId}` | integer | The webhook message ID. |
| `{attemptId}` | integer | The webhook message attempt ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Webhook message attempt deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/webhooks/{id}/messages/{messageId}/attempts/{attemptId}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/webhooks/{id}/submit`

Submit messages for a webhook

- operationId: `submitWebhook`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | OK. |
| `204` | 成功 | No messages to send, so did nothing. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/webhooks/{id}/submit?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/webhooks/{id}/trigger-transaction/{transactionId}`

Trigger webhook for a given transaction

- operationId: `triggerTransactionWebhook`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |
| `{transactionId}` | string | The transaction ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Webhook triggered successfully. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/webhooks/{id}/trigger-transaction/{transactionId}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/webhooks`

List all webhooks

- operationId: `listWebhook`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of webhooks.，返回 `WebhookArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `WebhookArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<WebhookRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | WebhookProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `active` | boolean | 可选 | Boolean to indicate if the webhook is active |
| └ └ `title` | string | 必填 | A title for the webhook for easy recognition. |
| └ └ `secret` | string | 可选（只读） | A 24-character secret for the webhook. It's generated by Firefly III when saving a new webhook. If you submit a new secret through the PUT endpoint it will generate a new secret for the selected webho |
| └ └ `triggers` | WebhookTriggerArray | 可选 |  |
| └ └ `responses` | WebhookResponseArray | 可选 |  |
| └ └ `deliveries` | WebhookDeliveryArray | 可选 |  |
| └ └ `url` | string | 必填 | The URL of the webhook. Has to start with `https`. |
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
curl -X GET 'http://<实例地址>/api/v1/webhooks?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/webhooks`

Store a new webhook

- operationId: `storeWebhook`

**请求体 `WebhookStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `active` | boolean | 可选 | Boolean to indicate if the webhook is active |
| `title` | string | 必填 | A title for the webhook for easy recognition. |
| `triggers` | WebhookTriggerArray | 可选 |  |
| `responses` | WebhookResponseArray | 可选 |  |
| `deliveries` | WebhookDeliveryArray | 可选 |  |
| `url` | string | 必填 | The URL of the webhook. Has to start with `https`. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New webhook stored, result in response.，返回 `WebhookSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `WebhookSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | WebhookRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | WebhookProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `active` | boolean | 可选 | Boolean to indicate if the webhook is active |
| └ └ `title` | string | 必填 | A title for the webhook for easy recognition. |
| └ └ `secret` | string | 可选（只读） | A 24-character secret for the webhook. It's generated by Firefly III when saving a new webhook. If you submit a new secret through the PUT endpoint it will generate a new secret for the selected webho |
| └ └ `triggers` | WebhookTriggerArray | 可选 |  |
| └ └ `responses` | WebhookResponseArray | 可选 |  |
| └ └ `deliveries` | WebhookDeliveryArray | 可选 |  |
| └ └ `url` | string | 必填 | The URL of the webhook. Has to start with `https`. |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/webhooks?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"active": false, "title": "Update magic mirror on new transaction", "url": "https://example.com"}'
```

---

## `GET /v1/webhooks/{id}`

Get a single webhook

- operationId: `getWebhook`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested webhook.，返回 `WebhookSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `WebhookSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | WebhookRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | WebhookProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `active` | boolean | 可选 | Boolean to indicate if the webhook is active |
| └ └ `title` | string | 必填 | A title for the webhook for easy recognition. |
| └ └ `secret` | string | 可选（只读） | A 24-character secret for the webhook. It's generated by Firefly III when saving a new webhook. If you submit a new secret through the PUT endpoint it will generate a new secret for the selected webho |
| └ └ `triggers` | WebhookTriggerArray | 可选 |  |
| └ └ `responses` | WebhookResponseArray | 可选 |  |
| └ └ `deliveries` | WebhookDeliveryArray | 可选 |  |
| └ └ `url` | string | 必填 | The URL of the webhook. Has to start with `https`. |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/webhooks/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/webhooks/{id}`

Update existing webhook

- operationId: `updateWebhook`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |

**请求体 `WebhookUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `active` | boolean | 可选 | Boolean to indicate if the webhook is active |
| `title` | string | 可选 | A title for the webhook for easy recognition. |
| `secret` | string | 可选 | A 24-character secret for the webhook. It's generated by Firefly III when saving a new webhook. If you submit a new secret through the PUT endpoint it will generate a new secret for the selected webho |
| `triggers` | WebhookTriggerArray | 可选 |  |
| `responses` | WebhookResponseArray | 可选 |  |
| `deliveries` | WebhookDeliveryArray | 可选 |  |
| `url` | string | 可选 | The URL of the webhook. Has to start with `https`. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated webhook stored, result in response，返回 `WebhookSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `WebhookSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | WebhookRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | WebhookProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `active` | boolean | 可选 | Boolean to indicate if the webhook is active |
| └ └ `title` | string | 必填 | A title for the webhook for easy recognition. |
| └ └ `secret` | string | 可选（只读） | A 24-character secret for the webhook. It's generated by Firefly III when saving a new webhook. If you submit a new secret through the PUT endpoint it will generate a new secret for the selected webho |
| └ └ `triggers` | WebhookTriggerArray | 可选 |  |
| └ └ `responses` | WebhookResponseArray | 可选 |  |
| └ └ `deliveries` | WebhookDeliveryArray | 可选 |  |
| └ └ `url` | string | 必填 | The URL of the webhook. Has to start with `https`. |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/webhooks/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"active": false, "title": "Update magic mirror on new transaction", "secret": "iMLZLtLx2JHWhK9Dtyuoqyir", "url": "https://example.com"}'
```

---

## `DELETE /v1/webhooks/{id}`

Delete a webhook

- operationId: `deleteWebhook`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The webhook ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Webhook deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/webhooks/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
