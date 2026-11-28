# 常用端点半查

| 用途 | 端点 | 备注 |
|---|---|---|
| 健康 | `GET /api/monitoring/health` | 公开；须断言 `status=healthy` 且 `setupComplete=true` |
| combo 列表 | `GET /api/combos` | 返回 `{combos:[…]}`，含 `id`/`name`/`strategy`/`models`/`config` |
| 单个 combo | `GET /api/combos/<id>` | **只认 id**，不认 name |
| 改 combo | `PUT` 或 `PATCH /api/combos/<id>` | 两者同一实现，`PATCH` 也是**局部合并**；改成员传 `{"models":[…]}` |
| 模型目录 | `GET /api/models` | 只列有活动连接的供应商；不含 `bai` 那类靠同步目录的供应商 |
| 同步目录 | `GET /api/synced-available-models?provider=<id>` | 上游真实模型清单（含非 chat 模型，需自行过滤） |
| 单模型测试 | `POST /api/models/test` | body `{providerId, modelId}` → `{status:"ok", latencyMs, responseText}` |
| 连接列表 | `GET /api/providers` | 含 `isActive`/`priority`/`testStatus` |
| 连接测试 | `POST /api/providers/<id>/test` | 真实探活 |
| Key 列表 | `GET /api/keys` | 元数据，无明文 |
| Key 新建 | `POST /api/keys` | `{name}` → 201，返回明文 `key` |
| Key 改权限 | `PATCH /api/keys/<id>` | `{"scopes":["manage"]}` |
| Key 删除 | `DELETE /api/keys/<id>` | 破坏性 |
| CLI 令牌 | `GET·POST /api/cli/tokens`、`DELETE /api/cli/tokens/<id>` | `{name, scope, expiresInDays}` |
| 设置读 | `GET /api/settings` | 含 `hideAllProviders`/`hideNoauthProviders`/`hidePaidModels`/`requireLogin` |
| 设置写 | `PATCH /api/settings` | 局部合并 |
| 用量预算 | `POST /api/usage/budget` | `{apiKeyId, monthlyLimitUsd, …}` |

## combo 成员的结构

```json
{
  "id": "heavy-model-2-volcengine-coding-plan-glm-5-3",
  "kind": "model",
  "model": "volcengine-coding/glm-5.3",
  "providerId": "volcengine-coding",
  "weight": 0
}
```

- `kind` 还有 `combo-ref`（引用另一个 combo，`comboName` 字段），聚合层靠它实现「零直连」。
- `model` 的 provider 前缀是**路由键**；`providerId` 必须与之一致。
- `config.candidatePool` 是供应商 id 数组：非空时只在这些供应商里选，**空数组 = 不限**。

## 判定「模型真的能用」

不要只看目录。判定顺序：

1. `GET /api/synced-available-models?provider=<id>` 拿上游清单（注意过滤 image/video/audio/embedding）。
2. 对候选逐个 `POST /api/models/test`。
3. 结果分类：`status=ok` 可用；`not available in the active live catalog` = 目录里没有；`402 requires an … API key` = **套餐/额度不覆盖**；`404 does not support the coding/agent plan feature` = **套餐不含该模型**；`200 but no text content` = 上游空正文，不可用。
