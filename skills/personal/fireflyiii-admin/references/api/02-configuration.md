# 系统配置 (configuration)

> 组标签 `configuration` · 3 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/configuration` | Get Firefly III system configuration values |
| `GET` | `/v1/configuration/{name}` | Get a single Firefly III system configuration value |
| `PUT` | `/v1/configuration/{name}` | Update configuration value |

---

## `GET /v1/configuration`

Get Firefly III system configuration values

- operationId: `getConfiguration`

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | System configuration values |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/configuration?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/configuration/{name}`

Get a single Firefly III system configuration value

- operationId: `getSingleConfiguration`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{name}` | ⟦configuration.is_demo_site|configuration.permission_update_check|configuration.last_update_check|configuration.single_user_mode|firefly.version|firefly.default_location|firefly.account_to_transaction|firefly.allowed_opposing_types|firefly.accountRoles|firefly.valid_liabilities|firefly.interest_periods|firefly.enable_external_map|firefly.expected_source_types|app.timezone⟧ | The name of the configuration value you want to know. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | One system configuration value |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/configuration/{name}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/configuration/{name}`

Update configuration value

- operationId: `setConfiguration`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{name}` | ⟦configuration.is_demo_site|configuration.permission_update_check|configuration.last_update_check|configuration.single_user_mode|configuration.enable_exchange_rates|configuration.use_running_balance|configuration.enable_external_map|configuration.enable_external_rates|configuration.allow_webhooks|configuration.valid_url_protocols⟧ | The name of the configuration value you want to update. |

**请求体 `ConfigurationUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `value` | PolymorphicProperty | 必填 |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New configuration value stored, result in response. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/configuration/{name}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{}'
```
