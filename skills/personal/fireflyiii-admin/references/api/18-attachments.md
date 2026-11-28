# 附件 (attachments)

> 组标签 `attachments` · 7 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/attachments` | List all attachments |
| `POST` | `/v1/attachments` | Store a new attachment |
| `GET` | `/v1/attachments/{id}` | Get a single attachment |
| `PUT` | `/v1/attachments/{id}` | Update existing attachment |
| `DELETE` | `/v1/attachments/{id}` | Delete an attachment |
| `GET` | `/v1/attachments/{id}/download` | Download a single attachment |
| `POST` | `/v1/attachments/{id}/upload` | Upload an attachment |

---

## `GET /v1/attachments`

List all attachments

- operationId: `listAttachment`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of attachments.，返回 `AttachmentArray`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/attachments?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/attachments`

Store a new attachment

- operationId: `storeAttachment`

**请求体 `AttachmentStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `filename` | string | 必填 |  |
| `attachable_type` | ⟦Account|Budget|Bill|TransactionJournal|PiggyBank|Tag⟧ | 必填 |  |
| `attachable_id` | string | 必填 | ID of the model this attachment is linked to. |
| `title` | string | 可选 |  |
| `notes` | string | 可选 |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New attachment stored, result in response.，返回 `AttachmentSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `AttachmentSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | AttachmentRead | 必填 |  |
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

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/attachments?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"filename": "file.pdf", "attachable_id": "134", "title": "Some PDF file", "notes": "Some notes"}'
```

---

## `GET /v1/attachments/{id}`

Get a single attachment

- operationId: `getAttachment`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the attachment. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested attachment，返回 `AttachmentSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `AttachmentSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | AttachmentRead | 必填 |  |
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

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/attachments/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/attachments/{id}`

Update existing attachment

- operationId: `updateAttachment`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the attachment. |

**请求体 `AttachmentUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `filename` | string | 可选 |  |
| `title` | string | 可选 |  |
| `notes` | string | 可选 |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated attachment stored, result in response，返回 `AttachmentSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `AttachmentSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | AttachmentRead | 必填 |  |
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

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/attachments/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"filename": "file.pdf", "title": "Some PDF file", "notes": "Some notes"}'
```

---

## `DELETE /v1/attachments/{id}`

Delete an attachment

- operationId: `deleteAttachment`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the single attachment. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Attachment deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/attachments/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/attachments/{id}/download`

Download a single attachment

- operationId: `downloadAttachment`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the attachment. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested attachment |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/attachments/{id}/download?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/attachments/{id}/upload`

Upload an attachment

- operationId: `uploadAttachment`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the attachment. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Upload was a success |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/attachments/{id}/upload?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{…}'
```
