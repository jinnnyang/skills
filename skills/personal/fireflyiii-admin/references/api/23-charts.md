# 图表 (charts)

> 组标签 `charts` · 5 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/chart/account/overview` | Dashboard chart with asset account balance information |
| `GET` | `/v1/chart/balance/balance` | Dashboard chart with balance information |
| `GET` | `/v1/chart/budget/overview` | Dashboard chart with budget information |
| `GET` | `/v1/chart/budget/overview-with-limits` | Dashboard chart with budget and budget limit information |
| `GET` | `/v1/chart/category/overview` | Dashboard chart with category information |

---

## `GET /v1/chart/account/overview`

Dashboard chart with asset account balance information

- operationId: `getChartAccountOverview`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `period` | string ⟦1D|1W|1M|3M|6M|1Y⟧ |  | Optional period to group the data by. If not provided, it will default to '1M' or whatever is deemed relevant for the range provided. If you want to know which  |
| `preselected` | string ⟦empty|all|assets|liabilities⟧ |  | Optional set of preselected accounts to limit the chart to. This may be easier than submitting all asset accounts manually, for example. If you want to know whi |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Line chart oriented chart information. Check out the model for more details. Each entry is a line (or bar) in the chart. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/chart/account/overview?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/chart/balance/balance`

Dashboard chart with balance information

- operationId: `getChartBalance`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `period` | string ⟦1D|1W|1M|3M|6M|1Y⟧ |  | Optional period to group the data by. If not provided, it will default to '1M' or whatever is deemed relevant for the range provided. If you want to know which  |
| `preselected` | string ⟦empty|all|assets|liabilities⟧ |  | Optional set of preselected accounts to limit the chart to. This may be easier than submitting all asset accounts manually, for example. If you want to know whi |
| `accounts[]` | array |  | Limit the chart to these asset accounts or liabilities. Only asset accounts and liabilities will be accepted. Other types will be silently dropped. This list of |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Line chart oriented chart information. Check out the model for more details. Each entry is a line (or bar) in the chart. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/chart/balance/balance?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/chart/budget/overview`

Dashboard chart with budget information

- operationId: `getChartBudgetOverview`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Bar chart oriented chart information. Check out the model for more details. Each entry is a line (or bar) in the chart. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/chart/budget/overview?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/chart/budget/overview-with-limits`

Dashboard chart with budget and budget limit information

- operationId: `getChartBudgetOverviewWithLimits`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Bar chart oriented chart information. Check out the model for more details. Each entry is a line (or bar) in the chart. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/chart/budget/overview-with-limits?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/chart/category/overview`

Dashboard chart with category information

- operationId: `getChartCategoryOverview`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Line chart oriented chart information. Check out the model for more details. Each entry is a line (or bar) in the chart. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/chart/category/overview?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
