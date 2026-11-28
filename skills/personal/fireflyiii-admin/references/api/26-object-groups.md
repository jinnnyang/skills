# 对象分组 (object groups)

> 组标签 `object_groups` · 6 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/object-groups/{id}/piggy-banks` | List all piggy banks related to the object group |
| `GET` | `/v1/object-groups/{id}/bills` | List all bills with this object group |
| `GET` | `/v1/object-groups` | List all object groups |
| `GET` | `/v1/object-groups/{id}` | Get a single object group |
| `PUT` | `/v1/object-groups/{id}` | Update existing object group |
| `DELETE` | `/v1/object-groups/{id}` | Delete a object group |

---

## `GET /v1/object-groups/{id}/piggy-banks`

List all piggy banks related to the object group

- operationId: `listPiggyBankByObjectGroup`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the account. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of piggy banks，返回 `PiggyBankArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `PiggyBankArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<PiggyBankRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | PiggyBankProperties | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `name` | string | 必填 |  |
| └ └ `percentage` | int32 | 可选（只读） | The percentage of the target amount that has been saved, if a target amount is set. |
| └ └ `start_date` | date-time | 可选 | The date you started with this piggy bank. |
| └ └ `target_date` | date-time | 可选 | The date you intend to finish saving money. |
| └ └ `order` | int32 | 可选 |  |
| └ └ `active` | boolean | 可选（只读） |  |
| └ └ `notes` | string | 可选 |  |
| └ └ `object_group_id` | string | 可选 | The group ID of the group this object is part of. NULL if no group. |
| └ └ `object_group_order` | int32 | 可选（只读） | The order of the group. At least 1, for the highest sorting. |
| └ └ `object_group_title` | string | 可选 | The name of the group. NULL if no group. |
| └ └ `accounts` | array<PiggyBankAccountRead> | 可选 |  |
| └ └ └ `account_id` | string | 可选（只读） | The ID of the account. |
| └ └ └ `name` | string | 可选（只读） |  |
| └ └ └ `current_amount` | amount | 可选 |  |
| └ └ └ `pc_current_amount` | amount | 可选 | If convertToPrimary is on, this will show the amount in the primary currency. |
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
| └ └ `target_amount` | amount | 必填 |  |
| └ └ `pc_target_amount` | amount | 可选 | The target amount in the primary currency of the administration. |
| └ └ `current_amount` | amount | 可选 |  |
| └ └ `pc_current_amount` | amount | 可选 | The current amount in the primary currency of the administration. |
| └ └ `left_to_save` | string | 可选 |  |
| └ └ `pc_left_to_save` | string | 可选 |  |
| └ └ `save_per_month` | string | 可选（只读） |  |
| └ └ `pc_save_per_month` | string | 可选（只读） |  |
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
curl -X GET 'http://<实例地址>/api/v1/object-groups/{id}/piggy-banks?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/object-groups/{id}/bills`

List all bills with this object group

- operationId: `listBillByObjectGroup`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the account. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of bills.，返回 `BillArray`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/object-groups/{id}/bills?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/object-groups`

List all object groups

- operationId: `listObjectGroups`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of object groups，返回 `ObjectGroupArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `ObjectGroupArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<ObjectGroupRead> | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | ObjectGroup | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `title` | string | 必填 |  |
| └ └ `order` | int32 | 必填 | Order of the object group |
| `meta` | Meta | 必填 |  |
| └ `pagination` | object | 可选 |  |
| └ └ `total` | integer | 可选 |  |
| └ └ `count` | integer | 可选 |  |
| └ └ `per_page` | integer | 可选 |  |
| └ └ `current_page` | integer | 可选 |  |
| └ └ `total_pages` | integer | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/object-groups?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/object-groups/{id}`

Get a single object group

- operationId: `getObjectGroup`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the object group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The requested object group，返回 `ObjectGroupSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `ObjectGroupSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | ObjectGroupRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | ObjectGroup | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `title` | string | 必填 |  |
| └ └ `order` | int32 | 必填 | Order of the object group |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/object-groups/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/object-groups/{id}`

Update existing object group

- operationId: `updateObjectGroup`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the object group |

**请求体 `ObjectGroupUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string | 必填 |  |
| `order` | int32 | 可选 | Order of the object group |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated object group stored, result in response，返回 `ObjectGroupSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `ObjectGroupSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | ObjectGroupRead | 必填 |  |
| └ `type` | string | 必填 | Immutable value |
| └ `id` | string | 必填 |  |
| └ `attributes` | ObjectGroup | 必填 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `title` | string | 必填 |  |
| └ └ `order` | int32 | 必填 | Order of the object group |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/object-groups/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"title": "My object group", "order": 1}'
```

---

## `DELETE /v1/object-groups/{id}`

Delete a object group

- operationId: `deleteObjectGroup`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the object group. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Object group deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/object-groups/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
