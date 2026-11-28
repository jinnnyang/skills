# 汇率 (exchange rates)

> 组标签 `currency_exchange_rates` · 12 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/exchange-rates` | List all exchange rates that Firefly III knows |
| `POST` | `/v1/exchange-rates` | Store a new currency exchange rate |
| `GET` | `/v1/exchange-rates/{id}` | List a single specific exchange rate |
| `DELETE` | `/v1/exchange-rates/{id}` | Delete a specific currency exchange rate |
| `PUT` | `/v1/exchange-rates/{id}` | Update existing currency exchange rate |
| `GET` | `/v1/exchange-rates/{from}/{to}` | List all exchange rates from/to the mentioned currencies |
| `DELETE` | `/v1/exchange-rates/{from}/{to}` | Deletes ALL currency exchange rates from 'from' to 'to' |
| `GET` | `/v1/exchange-rates/{from}/{to}/{date}` | List the exchange rate for the from and to-currency on the requested date |
| `DELETE` | `/v1/exchange-rates/{from}/{to}/{date}` | Delete the currency exchange rate from 'from' to 'to' on the specified date |
| `PUT` | `/v1/exchange-rates/{from}/{to}/{date}` | Update existing currency exchange rate |
| `POST` | `/v1/exchange-rates/by-date/{date}` | Store new currency exchange rates under this date |
| `POST` | `/v1/exchange-rates/by-currencies/{from}/{to}` | Store new currency exchange rates under this from/to pair |

---

## `GET /v1/exchange-rates`

List all exchange rates that Firefly III knows

- operationId: `listCurrencyExchangeRates`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of all available currency exchange rates.，返回 `CurrencyExchangeRateArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyExchangeRateArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<CurrencyExchangeRateRead> | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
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
curl -X GET 'http://<实例地址>/api/v1/exchange-rates?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `POST /v1/exchange-rates`

Store a new currency exchange rate

- operationId: `storeCurrencyExchangeRate`

**请求体 `CurrencyExchangeRateStore`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `date` | date | 必填 | The date to which the exchange rate is applicable. |
| `from` | string | 必填 | The base currency code. |
| `to` | string | 必填 | The destination currency code. |
| `rate` | string | 可选 | The exchange rate from the base currency to the destination currency. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New exchange stored, result in response. If a rate already exists for this currency pair and date, it will be updated.，返回 `CurrencyExchangeRateSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyExchangeRateSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CurrencyExchangeRateRead | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X POST 'http://<实例地址>/api/v1/exchange-rates?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"date": "2026-11-01", "from": "USD", "to": "EUR", "rate": "2.3456"}'
```

---

## `GET /v1/exchange-rates/{id}`

List a single specific exchange rate

- operationId: `listSpecificCurrencyExchangeRate`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the requested currency exchange rate. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | The exchange rate requested.，返回 `CurrencyExchangeRateSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyExchangeRateSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CurrencyExchangeRateRead | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/exchange-rates/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `DELETE /v1/exchange-rates/{id}`

Delete a specific currency exchange rate

- operationId: `deleteSpecificCurrencyExchangeRate`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the requested currency exchange rate. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Currency exchange rate deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/exchange-rates/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/exchange-rates/{id}`

Update existing currency exchange rate

- operationId: `updateCurrencyExchangeRate`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{id}` | string | The ID of the currency exchange rate. |

**请求体 `CurrencyExchangeRateUpdate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `date` | date | 必填 | The date to which the exchange rate is applicable. |
| `rate` | string | 必填 | The exchange rate from the base currency to the destination currency. |
| `from` | string | 可选 | The base currency code. |
| `to` | string | 可选 | The destination currency code. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated exchange rate stored, result in response，返回 `CurrencyExchangeRateSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |


**成功响应体 `CurrencyExchangeRateSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CurrencyExchangeRateRead | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/exchange-rates/{id}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"date": "2026-11-01", "rate": "2.3456", "from": "USD", "to": "EUR"}'
```

---

## `GET /v1/exchange-rates/{from}/{to}`

List all exchange rates from/to the mentioned currencies

- operationId: `listSpecificCurrencyExchangeRates`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{from}` | string | The currency code of the 'from' currency. |
| `{to}` | string | The currency code of the 'to' currency. |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of currency exchange rates.，返回 `CurrencyExchangeRateArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyExchangeRateArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<CurrencyExchangeRateRead> | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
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
curl -X GET 'http://<实例地址>/api/v1/exchange-rates/{from}/{to}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `DELETE /v1/exchange-rates/{from}/{to}`

Deletes ALL currency exchange rates from 'from' to 'to'

- operationId: `deleteSpecificCurrencyExchangeRates`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{from}` | string | The currency code of the 'from' currency. |
| `{to}` | string | The currency code of the 'to' currency. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Currency exchange rate(s) deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/exchange-rates/{from}/{to}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `GET /v1/exchange-rates/{from}/{to}/{date}`

List the exchange rate for the from and to-currency on the requested date

- operationId: `listSpecificCurrencyExchangeRateOnDate`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{from}` | string | The currency code of the 'from' currency. |
| `{to}` | string | The currency code of the 'to' currency. |
| `{date}` | string |  |

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `limit` | integer |  | Number of items per page. The default pagination is per 50 items. |
| `page` | integer |  | Page number. The default pagination is per 50 items. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | A list of currency exchange rates.，返回 `CurrencyExchangeRateArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyExchangeRateArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<CurrencyExchangeRateRead> | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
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
curl -X GET 'http://<实例地址>/api/v1/exchange-rates/{from}/{to}/{date}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `DELETE /v1/exchange-rates/{from}/{to}/{date}`

Delete the currency exchange rate from 'from' to 'to' on the specified date

- operationId: `deleteSpecificCurrencyExchangeRateOnDate`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{from}` | string | The currency code of the 'from' currency. |
| `{to}` | string | The currency code of the 'to' currency. |
| `{date}` | string |  |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `204` | 成功 | Currency exchange rate(s) deleted. |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X DELETE 'http://<实例地址>/api/v1/exchange-rates/{from}/{to}/{date}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```

---

## `PUT /v1/exchange-rates/{from}/{to}/{date}`

Update existing currency exchange rate

- operationId: `updateCurrencyExchangeRateByDate`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{from}` | string | The currency code of the 'from' currency. |
| `{to}` | string | The currency code of the 'to' currency. |
| `{date}` | string |  |

**请求体 `CurrencyExchangeRateUpdateNoDate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `rate` | string | 必填 | The exchange rate from the base currency to the destination currency. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | Updated exchange rate stored, result in response，返回 `CurrencyExchangeRateSingle`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |


**成功响应体 `CurrencyExchangeRateSingle`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | CurrencyExchangeRateRead | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
| └ └ `self` | uri | 可选 |  |
| └ └ `0` | object | 可选 |  |
| └ └ └ `rel` | string | 可选 |  |
| └ └ └ `uri` | string | 可选 |  |

**请求示例**

```bash
curl -X PUT 'http://<实例地址>/api/v1/exchange-rates/{from}/{to}/{date}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"rate": "2.3456"}'
```

---

## `POST /v1/exchange-rates/by-date/{date}`

Store new currency exchange rates under this date

- operationId: `storeCurrencyExchangeRatesByDate`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{date}` | string |  |

**请求体 `CurrencyExchangeRateStoreByDate`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `from` | string | 必填 | The 'from'-currency |
| `rates` | object | 必填 | The actual entries for this data set. They 'key' value is 'to' currency. The value is the exchange rate. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New exchange rates stored, result in response. If a rate already existed for any submitted entry, it will be updated.，返回 `CurrencyExchangeRateArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyExchangeRateArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<CurrencyExchangeRateRead> | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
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
curl -X POST 'http://<实例地址>/api/v1/exchange-rates/by-date/{date}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{"from": "EUR", "rates": {"USD": "1.2345", "GBP": "6.3456"}}'
```

---

## `POST /v1/exchange-rates/by-currencies/{from}/{to}`

Store new currency exchange rates under this from/to pair

- operationId: `storeCurrencyExchangeRatesByPair`

**路径参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `{from}` | string | The currency code of the 'from' currency. |
| `{to}` | string | The currency code of the 'to' currency. |

**请求体 `CurrencyExchangeRateStoreByPair`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | New exchange rates stored, result in response. If a rate already existed for any submitted entry, it will be updated.，返回 `CurrencyExchangeRateArray`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `422` | Validation error | 字段校验失败，`errors` 对象里是 字段→错误数组 |
| `500` | Internal exception | 服务器内部错误 |


**成功响应体 `CurrencyExchangeRateArray`**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data` | array<CurrencyExchangeRateRead> | 必填 |  |
| └ `type` | string | 可选（只读） | Immutable value |
| └ `id` | string | 可选（只读） |  |
| └ `attributes` | CurrencyExchangeProperties | 可选 |  |
| └ └ `created_at` | date-time | 可选（只读） |  |
| └ └ `updated_at` | date-time | 可选（只读） |  |
| └ └ `from_currency_id` | string | 可选（只读） | Base currency ID for this exchange rate entry. |
| └ └ `from_currency_name` | string | 可选（只读） | Base currency name for this exchange rate entry. |
| └ └ `from_currency_code` | string | 可选（只读） | Base currency code for this exchange rate entry. |
| └ └ `from_currency_symbol` | string | 可选（只读） | Base currency symbol for this exchange rate entry. |
| └ └ `from_currency_decimal_places` | int32 | 可选（只读） | Base currency decimal places for this exchange rate entry. |
| └ └ `to_currency_id` | string | 可选（只读） | Destination currency ID for this exchange rate entry. |
| └ └ `to_currency_name` | string | 可选（只读） | Destination currency name for this exchange rate entry. |
| └ └ `to_currency_code` | string | 可选（只读） | Destination currency code for this exchange rate entry. |
| └ └ `to_currency_symbol` | string | 可选（只读） | Destination currency symbol for this exchange rate entry. |
| └ └ `to_currency_decimal_places` | int32 | 可选（只读） | Destination currency decimal places for this exchange rate entry. |
| └ └ `rate` | string | 可选（只读） | The actual exchange rate. How many 'to' currency will you get for 1 'from' currency? |
| └ └ `date` | date-time | 可选（只读） | Date and time of the exchange rate. |
| └ `links` | ObjectLink | 可选 |  |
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
curl -X POST 'http://<实例地址>/api/v1/exchange-rates/by-currencies/{from}/{to}?page=1' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json' \
  -d '{}'
```
