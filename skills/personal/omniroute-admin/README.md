# omniroute-admin

操作 OmniRoute 网关（生产 aptapi.dev）的管理 API —— 健康断言、combo 成员查询与增删、供应商连接清单、模型真实可用性探测、API Key 与 CLI 令牌管理、关键设置读写。当用户提到 OmniRoute、aptapi.dev、combo / 路由组合、供应商连接、某个模型到底能不能用、管理 API 怎么调用、批量改成员或清理失效模型时使用。

| Field | Value |
|---|---|
| Origin | 自研（原创实现） |
| Author / License | jinnnyang / MIT（仓库默认） |
| Installed copy | `~/.prime/agent/skills/omniroute-admin`（prime-agent 实际加载的副本；入库后以本仓库为源，更新需双向手工同步） |
| Ingested | 2026-11-28 |
| Upstream status | 无外部上游 |

## 触发条件

- 用户提到 OmniRoute、aptapi.dev、combo / 路由组合、供应商连接、某个模型能否用、管理 API 怎么调。
- 批量改 combo 成员、清理失效模型、管理 API Key 与 CLI 令牌、关键设置读写。
- 注意：面向生产网关 aptapi.dev，管理操作影响真实服务。
