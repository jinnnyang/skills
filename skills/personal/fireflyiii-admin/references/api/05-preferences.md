# 偏好设置 (preferences)

> 组标签 `preferences` · 4 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/preferences` | List all users preferences |
| `POST` | `/v1/preferences` | Store a new preference for this user |
| `GET` | `/v1/preferences/{name}` | Return a single preference |
| `PUT` | `/v1/preferences/{name}` | Update preference |

---

## `GET /v1/preferences`

List all users preferences

- operationId: `listPreference`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of preferences.，返回 `PreferenceArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PreferenceArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<PreferenceRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | Preference | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `data` | PolymorphicProperty | 必填 |  |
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
curl -X GET 'http://<实例地址>/api/v1/preferences?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/preferences`

Store a new preference for this user

- operationId: `storePreference`

**请求体 `Preference`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `created_at` | date-time | 可选（只读） |  |
| `updated_at` | date-time | 可选（只读） |  |
| `name` | string | 必填 |  |
| `data` | PolymorphicProperty | 必填 |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New account stored, result in response.，返回 `PreferenceSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PreferenceSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | PreferenceRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | Preference | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `data` | PolymorphicProperty | 必填 |  |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/preferences?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"name": "currencyPreference"}'
```

---

## `GET /v1/preferences/{name}`

Return a single preference

- operationId: `getPreference`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{name}` | string | The name of the preference. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A single preference.，返回 `PreferenceSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PreferenceSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | PreferenceRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | Preference | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `data` | PolymorphicProperty | 必填 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/preferences/{name}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/preferences/{name}`

Update preference

- operationId: `updatePreference`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{name}` | string | The name of the preference. Will always overwrite. Will be created if it does not exist. |

**请求体 `PreferenceUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | PolymorphicProperty | 必填 |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated preference.，返回 `PreferenceSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PreferenceSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | PreferenceRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | Preference | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `data` | PolymorphicProperty | 必填 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/preferences/{name}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{}'
```
