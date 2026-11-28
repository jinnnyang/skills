# 汇总 (summary)

> 组标签 `summary` · 1 个端点 · Base URL `http://<实例地址>` · 认证 `Authorization: Bearer <令牌>`

## 端点一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/summary/basic` | Returns basic sums of the users data |

---

## `GET /v1/summary/basic`

Returns basic sums of the users data

- operationId: `getBasicSummary`

**查询参数**

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start` | string | ✓ | A date formatted YYYY-MM-DD. |
| `end` | string | ✓ | A date formatted YYYY-MM-DD. |
| `currency_code` | string |  | A currency code like EUR or USD, to filter the result. |

**响应**

| 码 | 含义 | 说明 |
|---|---|---|
| `200` | 成功 | An array of sums. It depends on the user what you can expect to get back, so please try this out on the demo site.，返回 `BasicSummary`（字段展开见下） |
| `400` | Bad request | 请求格式错误（如 JSON 解析失败） |
| `401` | Unauthenticated | 缺少或无效的 Bearer 令牌 |
| `404` | Not found | 资源 ID 不存在或不属于当前用户 |
| `500` | Internal exception | 服务器内部错误 |


**请求示例**

```bash
curl -X GET 'http://<实例地址>/api/v1/summary/basic?page=1&start=…&end=…' \
  -H 'Authorization: Bearer $FF_TOKEN' \
  -H 'Accept: application/json'
```
