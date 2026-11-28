# 系统信息 (about)

> 组标签 `about` · 5 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/about` | System information end point |
| `GET` | `/v1/about/user` | Currently authenticated user endpoint |
| `GET` | `/v1/release-notes/{version}` | Release notes endpoint |
| `POST` | `/v1/batch/finish` | Finish a batch of unprocessed transactions |
| `GET` | `/v1/cron/{cliToken}` | Cron job endpoint |

---

## `GET /v1/about`

System information end point

- operationId: `getAbout`

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The available system information |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/about?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/about/user`

Currently authenticated user endpoint

- operationId: `getCurrentUser`

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The user，返回 `UserSingle`（字段展开见下） |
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
curl -X GET 'http://<实例地址>/api/v1/about/user?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/release-notes/{version}`

Release notes endpoint

- operationId: `getReleaseNotes`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{version}` | string | The version of the release notes to retrieve. Also possible is "v6.7.8" or "develop-2026-10-12". Notice the dash instead of the forward slash. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The release notes for the specified version. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/release-notes/{version}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/batch/finish`

Finish a batch of unprocessed transactions

- operationId: `finishBatch`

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
curl -X POST 'http://<实例地址>/api/v1/batch/finish?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/cron/{cliToken}`

Cron job endpoint

- operationId: `getCron`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{cliToken}` | string | The CLI token of any user in Firefly III, required to run the cron job. OR this is the `STATIC_CRON_TOKEN`. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `date` | string |  | A date formatted YYYY-MM-DD. This can be used to make the cron job pretend it's running on another day. |
| `force` | boolean |  | Forces the cron job to fire, regardless of whether it has fired before. This may result in double transactions or weird budgets, so be careful. Only system owne |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The result of the cron job(s) firing. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/cron/{cliToken}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
