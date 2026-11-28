# fireflyiii-account

记账判断层。按用途场景（个人家庭、小微企业等）路由到对应会计知识，输出结构化记账决定，经 balance_check.py 核验借贷平衡后交给 fireflyiii-admin 写入 Firefly III。当用户要求记账、判断一笔业务该记成什么账户、分类或借贷分录、或询问科目对应关系时使用。

| Field | Value |
|---|---|
| Origin | 自研（原创实现） |
| Author / License | jinnnyang / MIT（仓库默认） |
| Installed copy | `~/.prime/agent/skills/fireflyiii-account`（prime-agent 实际加载的副本；入库后以本仓库为源，更新需双向手工同步） |
| Ingested | 2026-11-28 |
| Upstream status | 无外部上游 |

## 触发条件

- 用户要求记账，或判断一笔业务该记成什么账户、分类、借贷分录。
- 用户询问科目对应关系、按用途场景（个人家庭、小微企业等）选择会计处理。
- 输出结构化记账决定并经 balance_check.py 核验借贷平衡后，交给 fireflyiii-admin 写入。
