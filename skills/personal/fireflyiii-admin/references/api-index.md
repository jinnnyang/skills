# Firefly III 端点索引（244 个）

> 表中路径已是完整写法（`/v1/...` 前面再加 `/api` 就是真实 URL）。
> 字段级细节（请求体字段、响应结构、错误码）见 `references/api/NN-<分组>.md`，总目录见 `references/api/README.md`。
> 只想看某个端点：`spec <METHOD> <路径>` 直接切出该章节，不必整份读。

## 按分组速查

| 分组 | 端点数 | 详细文档（相对技能目录） |
|---|---|---|
| 系统信息 (about) | 5 | `references/api/01-about.md` |
| 系统配置 (configuration) | 3 | `references/api/02-configuration.md` |
| 用户 (users) | 5 | `references/api/03-users.md` |
| 用户组 (user groups) | 3 | `references/api/04-user-groups.md` |
| 偏好设置 (preferences) | 4 | `references/api/05-preferences.md` |
| 账户 (accounts) | 8 | `references/api/06-accounts.md` |
| 交易 (transactions) | 10 | `references/api/07-transactions.md` |
| 标签 (tags) | 7 | `references/api/08-tags.md` |
| 分类 (categories) | 7 | `references/api/09-categories.md` |
| 预算 (budgets) | 15 | `references/api/10-budgets.md` |
| 可用预算 (available budgets) | 2 | `references/api/11-available-budgets.md` |
| 账单/订阅 (bills) | 16 | `references/api/12-bills.md` |
| 存钱罐 (piggy banks) | 8 | `references/api/13-piggy-banks.md` |
| 周期交易 (recurrences) | 7 | `references/api/14-recurrences.md` |
| 规则 (rules) | 8 | `references/api/15-rules.md` |
| 规则组 (rule groups) | 8 | `references/api/16-rule-groups.md` |
| 交易关联 (links) | 11 | `references/api/17-links.md` |
| 附件 (attachments) | 7 | `references/api/18-attachments.md` |
| 货币 (currencies) | 18 | `references/api/19-currencies.md` |
| 汇率 (exchange rates) | 12 | `references/api/20-currency-exchange-rates.md` |
| 统计报表 (insight) | 24 | `references/api/21-insight.md` |
| 汇总 (summary) | 1 | `references/api/22-summary.md` |
| 图表 (charts) | 5 | `references/api/23-charts.md` |
| 搜索 (search) | 3 | `references/api/24-search.md` |
| 自动补全 (autocomplete) | 15 | `references/api/25-autocomplete.md` |
| 对象分组 (object groups) | 6 | `references/api/26-object-groups.md` |
| Webhooks | 13 | `references/api/27-webhooks.md` |
| 数据导入导出/删除 (data) | 13 | `references/api/28-data.md` |

## 系统信息 (about)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/about` | System information end point |
| GET | `/v1/about/user` | Currently authenticated user endpoint |
| GET | `/v1/release-notes/{version}` | Release notes endpoint |
| POST | `/v1/batch/finish` | Finish a batch of unprocessed transactions |
| GET | `/v1/cron/{cliToken}` | Cron job endpoint |

## 系统配置 (configuration)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/configuration` | Get Firefly III system configuration values |
| GET | `/v1/configuration/{name}` | Get a single Firefly III system configuration value |
| PUT | `/v1/configuration/{name}` | Update configuration value |

## 用户 (users)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/users` | List all users |
| POST | `/v1/users` | Store a new user |
| GET | `/v1/users/{id}` | Get a single user |
| PUT | `/v1/users/{id}` | Update an existing user's information |
| DELETE | `/v1/users/{id}` | Delete a user |

## 用户组 (user groups)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/user-groups` | List all the user groups available to this user |
| GET | `/v1/user-groups/{id}` | Get a single user group |
| PUT | `/v1/user-groups/{id}` | Update an existing user group |

## 偏好设置 (preferences)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/preferences` | List all users preferences |
| POST | `/v1/preferences` | Store a new preference for this user |
| GET | `/v1/preferences/{name}` | Return a single preference |
| PUT | `/v1/preferences/{name}` | Update preference |

## 账户 (accounts)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/accounts/{id}/transactions` | List all transactions related to the account |
| GET | `/v1/accounts/{id}/attachments` | Lists all attachments |
| GET | `/v1/accounts/{id}/piggy-banks` | List all piggy banks related to the account |
| GET | `/v1/accounts` | List all accounts |
| POST | `/v1/accounts` | Create new account |
| GET | `/v1/accounts/{id}` | Get single account |
| PUT | `/v1/accounts/{id}` | Update existing account |
| DELETE | `/v1/accounts/{id}` | Permanently delete account |

## 交易 (transactions)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/transaction-journals/{id}/links` | Lists all the transaction links for an individual journal (individual split) |
| GET | `/v1/transaction-journals/{id}` | Get a single transaction, based on one of the underlying transaction journals (transaction spli |
| DELETE | `/v1/transaction-journals/{id}` | Delete split from transaction |
| GET | `/v1/transactions/{id}/attachments` | Lists all attachments |
| GET | `/v1/transactions/{id}/piggy-bank-events` | Lists all piggy bank events |
| GET | `/v1/transactions` | List all the user's transactions |
| POST | `/v1/transactions` | Store a new transaction |
| GET | `/v1/transactions/{id}` | Get a single transaction |
| PUT | `/v1/transactions/{id}` | Update existing transaction. For more information, see https://docs.firefly-iii.org/references/ |
| DELETE | `/v1/transactions/{id}` | Delete a transaction |

## 标签 (tags)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/tags/{tag}/attachments` | Lists all attachments |
| GET | `/v1/tags/{tag}/transactions` | List all transactions with this tag |
| GET | `/v1/tags` | List all tags |
| POST | `/v1/tags` | Store a new tag |
| GET | `/v1/tags/{tag}` | Get a single tag |
| PUT | `/v1/tags/{tag}` | Update existing tag |
| DELETE | `/v1/tags/{tag}` | Delete an tag |

## 分类 (categories)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/categories/{id}/transactions` | List all transactions in a category |
| GET | `/v1/categories/{id}/attachments` | Lists all attachments |
| GET | `/v1/categories` | List all categories |
| POST | `/v1/categories` | Store a new category |
| GET | `/v1/categories/{id}` | Get a single category |
| PUT | `/v1/categories/{id}` | Update existing category |
| DELETE | `/v1/categories/{id}` | Delete a category |

## 预算 (budgets)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/budgets/{id}/limits/{limitId}/transactions` | List all transactions by a budget limit ID |
| GET | `/v1/budgets/{id}/limits` | Get all limits for a budget |
| POST | `/v1/budgets/{id}/limits` | Store new budget limit |
| GET | `/v1/budgets/{id}/limits/{limitId}` | Get single budget limit |
| PUT | `/v1/budgets/{id}/limits/{limitId}` | Update existing budget limit |
| DELETE | `/v1/budgets/{id}/limits/{limitId}` | Delete a budget limit |
| GET | `/v1/budget-limits` | Get list of budget limits by date |
| GET | `/v1/budgets/{id}/transactions` | All transactions to a budget |
| GET | `/v1/budgets/{id}/attachments` | Lists all attachments of a budget |
| GET | `/v1/budgets/transactions-without-budget` | All transactions without a budget |
| GET | `/v1/budgets` | List all budgets |
| POST | `/v1/budgets` | Store a new budget |
| GET | `/v1/budgets/{id}` | Get a single budget |
| PUT | `/v1/budgets/{id}` | Update existing budget |
| DELETE | `/v1/budgets/{id}` | Delete a budget |

## 可用预算 (available budgets)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/available-budgets` | List all available budget amounts |
| GET | `/v1/available-budgets/{id}` | Get a single available budget |

## 账单/订阅 (bills)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/bills/{id}/attachments` | List all attachments uploaded to the bill |
| GET | `/v1/bills/{id}/rules` | List all rules associated with the bill |
| GET | `/v1/bills/{id}/transactions` | List all transactions associated with the bill |
| GET | `/v1/bills` | List all bills |
| POST | `/v1/bills` | Store a new bill |
| GET | `/v1/bills/{id}` | Get a single bill |
| PUT | `/v1/bills/{id}` | Update existing bill |
| DELETE | `/v1/bills/{id}` | Delete a bill |
| GET | `/v1/subscriptions/{id}/attachments` | List all attachments uploaded to the subscription |
| GET | `/v1/subscriptions/{id}/rules` | List all rules associated with the subscription |
| GET | `/v1/subscriptions/{id}/transactions` | List all transactions associated with the subscription |
| GET | `/v1/subscriptions` | List all subscriptions |
| POST | `/v1/subscriptions` | Store a new subscription |
| GET | `/v1/subscriptions/{id}` | Get a single subscription |
| PUT | `/v1/subscriptions/{id}` | Update existing subscription |
| DELETE | `/v1/subscriptions/{id}` | Delete a subscription |

## 存钱罐 (piggy banks)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/piggy-banks/{id}/events` | List all events linked to a piggy bank |
| GET | `/v1/piggy-banks/{id}/attachments` | Lists all attachments |
| GET | `/v1/piggy-banks/{id}/accounts` | List all accounts linked to a piggy bank |
| GET | `/v1/piggy-banks` | List all piggy banks |
| POST | `/v1/piggy-banks` | Store a new piggy bank |
| GET | `/v1/piggy-banks/{id}` | Get a single piggy bank |
| PUT | `/v1/piggy-banks/{id}` | Update existing piggy bank |
| DELETE | `/v1/piggy-banks/{id}` | Delete a piggy bank |

## 周期交易 (recurrences)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/recurrences/{id}/transactions` | List all transactions created by a recurring transaction |
| GET | `/v1/recurrences` | List all recurring transactions |
| POST | `/v1/recurrences` | Store a new recurring transaction |
| GET | `/v1/recurrences/{id}` | Get a single recurring transaction |
| PUT | `/v1/recurrences/{id}` | Update existing recurring transaction |
| DELETE | `/v1/recurrences/{id}` | Delete a recurring transaction |
| POST | `/v1/recurrences/{id}/trigger` | Trigger the creation of a transaction for a specific recurring transaction |

## 规则 (rules)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/rules/{id}/test` | Test which transactions would be hit by the rule. No changes will be made |
| POST | `/v1/rules/{id}/trigger` | Fire the rule on your transactions |
| GET | `/v1/rules` | List all rules |
| POST | `/v1/rules` | Store a new rule |
| GET | `/v1/rules/{id}` | Get a single rule |
| PUT | `/v1/rules/{id}` | Update existing rule |
| DELETE | `/v1/rules/{id}` | Delete an rule |
| GET | `/v1/rules/validate-expression` | Validate an action expression |

## 规则组 (rule groups)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/rule-groups/{id}/rules` | List rules in this rule group |
| GET | `/v1/rule-groups/{id}/test` | Test which transactions would be hit by the rule group. No changes will be made |
| POST | `/v1/rule-groups/{id}/trigger` | Fire the rule group on your transactions |
| GET | `/v1/rule-groups` | List all rule groups |
| POST | `/v1/rule-groups` | Store a new rule group |
| GET | `/v1/rule-groups/{id}` | Get a single rule group |
| PUT | `/v1/rule-groups/{id}` | Update existing rule group |
| DELETE | `/v1/rule-groups/{id}` | Delete a rule group |

## 交易关联 (links)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/link-types/{id}/transactions` | List all transactions under this link type |
| GET | `/v1/link-types` | List all types of links |
| POST | `/v1/link-types` | Create a new link type |
| GET | `/v1/link-types/{id}` | Get single a link type |
| PUT | `/v1/link-types/{id}` | Update existing link type |
| DELETE | `/v1/link-types/{id}` | Permanently delete link type |
| GET | `/v1/transaction-links` | List all transaction links |
| POST | `/v1/transaction-links` | Create a new link between transactions |
| GET | `/v1/transaction-links/{id}` | Get a single link |
| DELETE | `/v1/transaction-links/{id}` | Permanently delete link between transactions |
| PUT | `/v1/transaction-links/{id}` | Update an existing link between transactions |

## 附件 (attachments)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/attachments` | List all attachments |
| POST | `/v1/attachments` | Store a new attachment |
| GET | `/v1/attachments/{id}` | Get a single attachment |
| PUT | `/v1/attachments/{id}` | Update existing attachment |
| DELETE | `/v1/attachments/{id}` | Delete an attachment |
| GET | `/v1/attachments/{id}/download` | Download a single attachment |
| POST | `/v1/attachments/{id}/upload` | Upload an attachment |

## 货币 (currencies)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/currencies/{code}/accounts` | List all accounts with this currency |
| GET | `/v1/currencies/{code}/available-budgets` | List all available budgets with this currency |
| GET | `/v1/currencies/{code}/bills` | List all bills with this currency |
| GET | `/v1/currencies/{code}/budget-limits` | List all budget limits with this currency |
| GET | `/v1/currencies/{code}/recurrences` | List all recurring transactions with this currency |
| GET | `/v1/currencies/{code}/rules` | List all rules with this currency |
| GET | `/v1/currencies/{code}/transactions` | List all transactions with this currency |
| GET | `/v1/currencies/{code}/cer` | List all exchange rates for this currency |
| GET | `/v1/currencies` | List all currencies |
| POST | `/v1/currencies` | Store a new currency |
| POST | `/v1/currencies/{code}/enable` | Enable a single currency |
| POST | `/v1/currencies/{code}/disable` | Disable a currency |
| POST | `/v1/currencies/{code}/primary` | Make currency primary currency |
| GET | `/v1/currencies/{code}` | Get a single currency |
| PUT | `/v1/currencies/{code}` | Update existing currency |
| DELETE | `/v1/currencies/{code}` | Delete a currency |
| GET | `/v1/currencies/primary` | Get the primary currency of the current administration |
| GET | `/v1/currencies/default` | Get the default (primary) currency of the current administration |

## 汇率 (exchange rates)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/exchange-rates` | List all exchange rates that Firefly III knows |
| POST | `/v1/exchange-rates` | Store a new currency exchange rate |
| GET | `/v1/exchange-rates/{id}` | List a single specific exchange rate |
| DELETE | `/v1/exchange-rates/{id}` | Delete a specific currency exchange rate |
| PUT | `/v1/exchange-rates/{id}` | Update existing currency exchange rate |
| GET | `/v1/exchange-rates/{from}/{to}` | List all exchange rates from/to the mentioned currencies |
| DELETE | `/v1/exchange-rates/{from}/{to}` | Deletes ALL currency exchange rates from 'from' to 'to' |
| GET | `/v1/exchange-rates/{from}/{to}/{date}` | List the exchange rate for the from and to-currency on the requested date |
| DELETE | `/v1/exchange-rates/{from}/{to}/{date}` | Delete the currency exchange rate from 'from' to 'to' on the specified date |
| PUT | `/v1/exchange-rates/{from}/{to}/{date}` | Update existing currency exchange rate |
| POST | `/v1/exchange-rates/by-date/{date}` | Store new currency exchange rates under this date |
| POST | `/v1/exchange-rates/by-currencies/{from}/{to}` | Store new currency exchange rates under this from/to pair |

## 统计报表 (insight)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/insight/expense/expense` | Insight into expenses, grouped by expense account |
| GET | `/v1/insight/expense/asset` | Insight into expenses, grouped by asset account |
| GET | `/v1/insight/income/revenue` | Insight into income, grouped by revenue account |
| GET | `/v1/insight/income/asset` | Insight into income, grouped by asset account |
| GET | `/v1/insight/transfer/asset` | Insight into transfers, grouped by account |
| GET | `/v1/insight/expense/bill` | Insight into expenses, grouped by bill |
| GET | `/v1/insight/expense/no-bill` | Insight into expenses, without bill |
| GET | `/v1/insight/expense/budget` | Insight into expenses, grouped by budget |
| GET | `/v1/insight/expense/no-budget` | Insight into expenses, without budget |
| GET | `/v1/insight/expense/category` | Insight into expenses, grouped by category |
| GET | `/v1/insight/expense/no-category` | Insight into expenses, without category |
| GET | `/v1/insight/income/category` | Insight into income, grouped by category |
| GET | `/v1/insight/income/no-category` | Insight into income, without category |
| GET | `/v1/insight/transfer/category` | Insight into transfers, grouped by category |
| GET | `/v1/insight/transfer/no-category` | Insight into transfers, without category |
| GET | `/v1/insight/expense/tag` | Insight into expenses, grouped by tag |
| GET | `/v1/insight/expense/no-tag` | Insight into expenses, without tag |
| GET | `/v1/insight/income/tag` | Insight into income, grouped by tag |
| GET | `/v1/insight/income/no-tag` | Insight into income, without tag |
| GET | `/v1/insight/transfer/tag` | Insight into transfers, grouped by tag |
| GET | `/v1/insight/transfer/no-tag` | Insight into expenses, without tag |
| GET | `/v1/insight/expense/total` | Insight into total expenses |
| GET | `/v1/insight/income/total` | Insight into total income |
| GET | `/v1/insight/transfer/total` | Insight into total transfers |

## 汇总 (summary)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/summary/basic` | Returns basic sums of the users data |

## 图表 (charts)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/chart/account/overview` | Dashboard chart with asset account balance information |
| GET | `/v1/chart/balance/balance` | Dashboard chart with balance information |
| GET | `/v1/chart/budget/overview` | Dashboard chart with budget information |
| GET | `/v1/chart/budget/overview-with-limits` | Dashboard chart with budget and budget limit information |
| GET | `/v1/chart/category/overview` | Dashboard chart with category information |

## 搜索 (search)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/search/accounts` | Search for accounts |
| GET | `/v1/search/transactions` | Search for transactions |
| GET | `/v1/search/transactions/count` | Count transactions matching the given filters |

## 自动补全 (autocomplete)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/autocomplete/accounts` | Returns all accounts of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/bills` | Returns all bills of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/budgets` | Returns all budgets of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/categories` | Returns all categories of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/currencies` | Returns all currencies of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/object-groups` | Returns all object groups of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/piggy-banks` | Returns all piggy banks of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/recurring` | Returns all recurring transactions of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/rule-groups` | Returns all rule groups of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/rules` | Returns all rules of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/subscriptions` | Returns all subscriptions of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/tags` | Returns all tags of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/transaction-types` | Returns all transaction types returned in a basic auto-complete array. English only |
| GET | `/v1/autocomplete/transactions` | Returns all transaction descriptions of the user returned in a basic auto-complete array |
| GET | `/v1/autocomplete/transactions-with-meta` | Returns all transactions, complemented with meta information |

## 对象分组 (object groups)

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/object-groups/{id}/piggy-banks` | List all piggy banks related to the object group |
| GET | `/v1/object-groups/{id}/bills` | List all bills with this object group |
| GET | `/v1/object-groups` | List all object groups |
| GET | `/v1/object-groups/{id}` | Get a single object group |
| PUT | `/v1/object-groups/{id}` | Update existing object group |
| DELETE | `/v1/object-groups/{id}` | Delete a object group |

## Webhooks

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/webhooks/{id}/messages` | Get all the messages of a single webhook |
| GET | `/v1/webhooks/{id}/messages/{messageId}` | Get a single message from a webhook |
| DELETE | `/v1/webhooks/{id}/messages/{messageId}` | Delete a webhook message |
| GET | `/v1/webhooks/{id}/messages/{messageId}/attempts` | Get all the failed attempts of a single webhook message |
| GET | `/v1/webhooks/{id}/messages/{messageId}/attempts/{attemptId}` | Get a single failed attempt from a single webhook message |
| DELETE | `/v1/webhooks/{id}/messages/{messageId}/attempts/{attemptId}` | Delete a webhook attempt |
| POST | `/v1/webhooks/{id}/submit` | Submit messages for a webhook |
| POST | `/v1/webhooks/{id}/trigger-transaction/{transactionId}` | Trigger webhook for a given transaction |
| GET | `/v1/webhooks` | List all webhooks |
| POST | `/v1/webhooks` | Store a new webhook |
| GET | `/v1/webhooks/{id}` | Get a single webhook |
| PUT | `/v1/webhooks/{id}` | Update existing webhook |
| DELETE | `/v1/webhooks/{id}` | Delete a webhook |

## 数据导入导出/删除 (data)

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/v1/data/bulk/transactions` | Bulk update transaction properties. For more information, see https://docs.firefly-iii.org/refe |
| DELETE | `/v1/data/destroy` | Endpoint to destroy user data |
| GET | `/v1/data/export/accounts` | Export account data from Firefly III |
| GET | `/v1/data/export/bills` | Export bills from Firefly III |
| GET | `/v1/data/export/subscriptions` | Export subscriptions from Firefly III |
| GET | `/v1/data/export/budgets` | Export budgets and budget amount data from Firefly III |
| GET | `/v1/data/export/categories` | Export category data from Firefly III |
| GET | `/v1/data/export/piggy-banks` | Export piggy banks from Firefly III |
| GET | `/v1/data/export/recurring` | Export recurring transaction data from Firefly III |
| GET | `/v1/data/export/rules` | Export rule groups and rule data from Firefly III |
| GET | `/v1/data/export/tags` | Export tag data from Firefly III |
| GET | `/v1/data/export/transactions` | Export transaction data from Firefly III |
| DELETE | `/v1/data/purge` | Endpoint to purge user data |
