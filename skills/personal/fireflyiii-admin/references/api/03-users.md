# 用户 (users)

> 组标签 `users` · 5 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/users` | List all users |
| `POST` | `/v1/users` | Store a new user |
| `GET` | `/v1/users/{id}` | Get a single user |
| `PUT` | `/v1/users/{id}` | Update an existing user's information |
| `DELETE` | `/v1/users/{id}` | Delete a user |

---

## `GET /v1/users`

List all users

- operationId: `listUser`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of users.，返回 `UserArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `UserArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<UserRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | User | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `email` | email | 必填 | The new users email address. |
| └ └ `blocked` | boolean | 可选 | Boolean to indicate if the user is blocked. |
| └ └ `blocked_code` | ⟦email_changed|None⟧ | 可选 |  |
| └ └ `role` | ⟦owner|demo|None⟧ | 可选 |  |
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
curl -X GET 'http://<实例地址>/api/v1/users?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/users`

Store a new user

- operationId: `storeUser`

**请求体 `User`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `created_at` | date-time | 可选（只读） |  |
| `updated_at` | date-time | 可选（只读） |  |
| `email` | email | 必填 | The new users email address. |
| `blocked` | boolean | 可选 | Boolean to indicate if the user is blocked. |
| `blocked_code` | ⟦email_changed|None⟧ | 可选 |  |
| `role` | ⟦owner|demo|None⟧ | 可选 |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New user stored, result in response.，返回 `UserSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `UserSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | UserRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | User | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `email` | email | 必填 | The new users email address. |
| └ └ `blocked` | boolean | 可选 | Boolean to indicate if the user is blocked. |
| └ └ `blocked_code` | ⟦email_changed|None⟧ | 可选 |  |
| └ └ `role` | ⟦owner|demo|None⟧ | 可选 |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/users?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"email": "james@firefly-iii.org", "blocked": false}'
```

---

## `GET /v1/users/{id}`

Get a single user

- operationId: `getUser`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The user ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested user.，返回 `UserSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `UserSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | UserRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | User | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `email` | email | 必填 | The new users email address. |
| └ └ `blocked` | boolean | 可选 | Boolean to indicate if the user is blocked. |
| └ └ `blocked_code` | ⟦email_changed|None⟧ | 可选 |  |
| └ └ `role` | ⟦owner|demo|None⟧ | 可选 |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/users/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/users/{id}`

Update an existing user's information

- operationId: `updateUser`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The user ID. |

**请求体 `User`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `created_at` | date-time | 可选（只读） |  |
| `updated_at` | date-time | 可选（只读） |  |
| `email` | email | 必填 | The new users email address. |
| `blocked` | boolean | 可选 | Boolean to indicate if the user is blocked. |
| `blocked_code` | ⟦email_changed|None⟧ | 可选 |  |
| `role` | ⟦owner|demo|None⟧ | 可选 |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated user stored, result in response，返回 `UserSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `UserSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | UserRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | User | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `email` | email | 必填 | The new users email address. |
| └ └ `blocked` | boolean | 可选 | Boolean to indicate if the user is blocked. |
| └ └ `blocked_code` | ⟦email_changed|None⟧ | 可选 |  |
| └ └ `role` | ⟦owner|demo|None⟧ | 可选 |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/users/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"email": "james@firefly-iii.org", "blocked": false}'
```

---

## `DELETE /v1/users/{id}`

Delete a user

- operationId: `deleteUser`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The user ID. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | User deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/users/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
