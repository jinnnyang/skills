# fireflyiii-admin

操作 Firefly III 个人财务系统：查询/创建/修改/删除账户、交易、预算、分类、标签、账单、存钱罐、规则、webhook，跑汇总与统计报表，管理数据导入导出，排查 API 报错，或查某个端点怎么调。当用户要求"记到 Firefly III / 账本 / 火萤"、查询或修改已有账目、维护主数据、看预算或支出分析、或需要直呼 Firefly III API 时使用。只负责操作，不判断"这笔钱该记成什么"（账户归类、分类预算选择、金额拆分、票据识别）——那是记账类技能的职责。

| Field | Value |
|---|---|
| Origin | 自研（原创实现） |
| Author / License | jinnnyang / MIT（仓库默认） |
| Installed copy | `~/.prime/agent/skills/fireflyiii-admin`（prime-agent 实际加载的副本；入库后以本仓库为源，更新需双向手工同步） |
| Ingested | 2026-11-28 |
| Upstream status | 无外部上游 |

## 触发条件

- 用户要求操作 Firefly III：查询/创建/修改/删除账户、交易、预算、分类、标签、账单、存钱罐、规则、webhook。
- 跑汇总与统计报表、管理数据导入导出、排查 Firefly III API 报错、查某个端点怎么调。
- 依赖：需一个可达的 Firefly III 6.x 实例（连接配置见 config.example.json）。
