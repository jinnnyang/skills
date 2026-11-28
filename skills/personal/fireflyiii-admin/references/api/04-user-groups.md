# 用户组 (user groups)

> 组标签 `user_groups` · 3 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/user-groups` | List all the user groups available to this user |
| `GET` | `/v1/user-groups/{id}` | Get a single user group |
| `PUT` | `/v1/user-groups/{id}` | Update an existing user group |

---

## `GET /v1/user-groups`

List all the user groups available to this user

- operationId: `listUserGroups`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of user groups.，返回 `UserGroupArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `UserGroupArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<UserGroupRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | UserGroupReadAttributes | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `in_use` | boolean | 可选（只读） | Is this user group ('financial administration') currently the active administration? |
| └ └ `can_see_members` | boolean | 可选（只读） | Can the current user see the members of this user group? |
| └ └ `title` | string | 可选 | Title of the user group. By default, it is the same as the user's email address. |
| └ └ `primary_currency_id` | string | 可选（只读） | Returns the primary currency ID of the user group. |
| └ └ `primary_currency_code` | string | 可选 | Returns the primary currency code of the user group. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | Returns the primary currency symbol of the user group. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | Returns the primary currency decimal places of the user group. |
| └ └ `members` | array<UserGroupReadMembers> | 可选 |  |
| └ └ └ `user_id` | string | 可选（只读） | The ID of the member. |
| └ └ └ `user_email` | email | 可选（只读） | The email address of the member |
| └ └ └ `you` | boolean | 可选（只读） | Is this you? (the current user) |
| └ └ └ `roles` | array⟦ro|mng_trx|mng_meta|read_budgets|read_piggies|read_subscriptions|read_rules|read_recurring|read_webhooks|read_currencies|mng_budgets|mng_piggies|mng_subscriptions|mng_rules⟧ | 可选 |  |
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
curl -X GET 'http://<实例地址>/api/v1/user-groups?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/user-groups/{id}`

Get a single user group

- operationId: `getUserGroup`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the user group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested user group，返回 `UserGroupSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `UserGroupSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | UserGroupRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | UserGroupReadAttributes | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `in_use` | boolean | 可选（只读） | Is this user group ('financial administration') currently the active administration? |
| └ └ `can_see_members` | boolean | 可选（只读） | Can the current user see the members of this user group? |
| └ └ `title` | string | 可选 | Title of the user group. By default, it is the same as the user's email address. |
| └ └ `primary_currency_id` | string | 可选（只读） | Returns the primary currency ID of the user group. |
| └ └ `primary_currency_code` | string | 可选 | Returns the primary currency code of the user group. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | Returns the primary currency symbol of the user group. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | Returns the primary currency decimal places of the user group. |
| └ └ `members` | array<UserGroupReadMembers> | 可选 |  |
| └ └ └ `user_id` | string | 可选（只读） | The ID of the member. |
| └ └ └ `user_email` | email | 可选（只读） | The email address of the member |
| └ └ └ `you` | boolean | 可选（只读） | Is this you? (the current user) |
| └ └ └ `roles` | array⟦ro|mng_trx|mng_meta|read_budgets|read_piggies|read_subscriptions|read_rules|read_recurring|read_webhooks|read_currencies|mng_budgets|mng_piggies|mng_subscriptions|mng_rules⟧ | 可选 |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/user-groups/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/user-groups/{id}`

Update an existing user group

- operationId: `updateUserGroup`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the account. |

**请求体 `UserGroupUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string | 必填 | A descriptive title for the user group. |
| `primary_currency_id` | string | 可选 | Use either primary_currency_id or primary_currency_code. This will set the primary currency for the user group ('financial administration'). |
| `primary_currency_code` | string | 可选 | Use either primary_currency_id or primary_currency_code. This will set the primary currency for the user group ('financial administration'). |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated user group is stored, result is in the response，返回 `UserGroupSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `UserGroupSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | UserGroupRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | UserGroupReadAttributes | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `in_use` | boolean | 可选（只读） | Is this user group ('financial administration') currently the active administration? |
| └ └ `can_see_members` | boolean | 可选（只读） | Can the current user see the members of this user group? |
| └ └ `title` | string | 可选 | Title of the user group. By default, it is the same as the user's email address. |
| └ └ `primary_currency_id` | string | 可选（只读） | Returns the primary currency ID of the user group. |
| └ └ `primary_currency_code` | string | 可选 | Returns the primary currency code of the user group. |
| └ └ `primary_currency_symbol` | string | 可选（只读） | Returns the primary currency symbol of the user group. |
| └ └ `primary_currency_decimal_places` | int32 | 可选（只读） | Returns the primary currency decimal places of the user group. |
| └ └ `members` | array<UserGroupReadMembers> | 可选 |  |
| └ └ └ `user_id` | string | 可选（只读） | The ID of the member. |
| └ └ └ `user_email` | email | 可选（只读） | The email address of the member |
| └ └ └ `you` | boolean | 可选（只读） | Is this you? (the current user) |
| └ └ └ `roles` | array⟦ro|mng_trx|mng_meta|read_budgets|read_piggies|read_subscriptions|read_rules|read_recurring|read_webhooks|read_currencies|mng_budgets|mng_piggies|mng_subscriptions|mng_rules⟧ | 可选 |  |
| └ `links` | ObjectLink | 必填 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/user-groups/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"title": "New user group title", "primary_currency_id": "1", "primary_currency_code": "EUR"}'
```
