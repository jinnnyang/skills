# Firefly III 端点手册（字段级）

244 个端点的完整参考：路径/查询参数/请求体字段（含嵌套）/响应结构/错误码/curl 示例。

## 来源与版本

- 生成自 OpenAPI 规范 `firefly-iii-v6.7.8-v1.yaml`
- 上游：https://github.com/firefly-iii/api-docs（`dist/` 目录，即 api-docs.firefly-iii.org 的数据源）
- 生成日期：2026-11-26
- 覆盖：175 paths / 244 operations，与规范集合完全一致

## 文件与分组

| 文件 | 分组 | 端点数 |
|---|---|---|
| 01-about.md | 系统信息 | 5 |
| 02-configuration.md | 系统配置 | 3 |
| 03-users.md | 用户 | 5 |
| 04-user-groups.md | 用户组 | 3 |
| 05-preferences.md | 偏好设置 | 4 |
| 06-accounts.md | 账户 | 8 |
| 07-transactions.md | 交易 | 10 |
| 08-tags.md | 标签 | 7 |
| 09-categories.md | 分类 | 7 |
| 10-budgets.md | 预算 | 15 |
| 11-available-budgets.md | 可用预算 | 2 |
| 12-bills.md | 账单 | 16 |
| 13-piggy-banks.md | 存钱罐 | 8 |
| 14-recurrences.md | 周期交易 | 7 |
| 15-rules.md | 规则 | 8 |
| 16-rule-groups.md | 规则组 | 8 |
| 17-links.md | 交易关联 | 11 |
| 18-attachments.md | 附件 | 7 |
| 19-currencies.md | 货币 | 18 |
| 20-currency-exchange-rates.md | 汇率 | 12 |
| 21-insight.md | 统计报表 | 24 |
| 22-summary.md | 汇总 | 1 |
| 23-charts.md | 图表 | 5 |
| 24-search.md | 搜索 | 3 |
| 25-autocomplete.md | 自动补全 | 15 |
| 26-object-groups.md | 对象分组 | 6 |
| 27-webhooks.md | Webhooks | 13 |
| 28-data.md | 数据导入导出 | 13 |

## 怎么读（重要）

单份手册最大 88 KiB（约 2.5 万 tokens），**不要整份读进上下文**。按端点切片：

```bash
# 方式一：客户端切片（推荐）
python scripts/ff.py spec GET v1/transactions

# 方式二：先看段首行号，再读区间
grep -n '^## `' references/api/07-transactions.md | head -20
```

每份文件开头有「端点一览」表，之后每个端点独立成节，标题格式为 ``## `METHOD /v1/path` ``。

## 维护

重新生成：从上游 `dist/` 取对应版本的 yaml，按分组渲染为 markdown（生成脚本未随技能分发，属维护者动作）。
规范原始文件不随技能分发（801 KiB）；需要时从上游仓库取。
