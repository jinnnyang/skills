---
name: fireflyiii-admin
description: 操作 Firefly III 个人财务系统：查询/创建/修改/删除账户、交易、预算、分类、标签、账单、存钱罐、规则、webhook，跑汇总与统计报表，管理数据导入导出，排查 API 报错，或查某个端点怎么调。当用户要求"记到 Firefly III / 账本 / 火萤"、查询或修改已有账目、维护主数据、看预算或支出分析、或需要直呼 Firefly III API 时使用。只负责操作，不判断"这笔钱该记成什么"（账户归类、分类预算选择、金额拆分、票据识别）——那是记账类技能的职责。
compatibility: 需要 Python 3.6+（仅标准库）与一个可达的 Firefly III 6.x 实例（6.7.9 已实测）。Windows 上 python3 可能是应用商店占位符，见「0. 环境准备」。
---

# Firefly III 管理（操作层）

本技能只负责**操作**：怎么连、怎么调、怎么查文档、怎么排错。

**不做业务判断**。一笔消费该挂哪个账户、归什么分类预算、一张小票怎么拆——这些属于记账决策，本技能不替你决定。若当前环境另有记账类技能，由它产出"要执行什么"，本技能负责准确执行并把结果讲清楚；没有的话，就按用户明确给出的字段执行，缺字段就问。

## 0. 环境准备（冷启动先做这四步）

### 0.1 找到能用的 Python

Windows 上 `python3` 常是 Microsoft Store 的占位存根：**执行无输出、退出码 49**。先探一次，确认能打印版本再用：

```bash
for c in python3 python py; do "$c" -V 2>/dev/null && break; done
```

- 输出 `Python 3.x.y` → 就用这个命令名。
- 全部失败（或有输出但退出码非 0）→ 让用户给出解释器绝对路径，例如 `~/.prime/agent/kernel-venv/Scripts/python.exe`。
- 本技能只依赖标准库，不需要 pip 安装任何东西。

下文所有示例用 `<PY>` 代表你刚才验证过的解释器。

### 0.2 确定技能目录

`<SKILL_DIR>` = 本 `SKILL.md` 所在目录的绝对路径。**下面的命令都写成绝对路径，从任何工作目录执行都能跑**：

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" check
```

如果嫌长，可以先 `cd "<SKILL_DIR>"` 再用 `scripts/ff.py`，但不要假设用户的工作目录就是技能目录。

### 0.3 配置：一个地址 + 一个令牌

配置按以下规则生效（`check` 会回显用的是哪一份、哪些字段被环境变量覆盖）：

1. **配置文件**按序查找，先命中者生效：`--config <路径>` → 环境变量 `FIREFLY_III_CONFIG` 指定的路径 → **`<SKILL_DIR>/config.json`（技能目录，随技能分发的默认位）** → 当前工作目录 `config.json` → `~/.prime/agent/fireflyiii-admin/config.json`（本机用户级，推荐，凭证不随技能目录走）。
2. **环境变量与文件合并**：URL+KEY 完整来自同一处（都在文件、或都在环境变量，另一处为空）→ 静默生效。同一字段两处重复设置，或凭证分散两处（一处 URL、另一处 KEY）→ 向 stderr 输出警告，**以环境变量覆盖文件值**；某字段的环境变量为空则跳过该字段（保留文件值）。可组合（例如文件存令牌、环境变量只改地址），但会收到分散警告——排查问题时优先把 URL+KEY 合并到一处。
3. 合并后仍缺地址或令牌 → 报错并列出已尝试的候选路径与配置方法。

需要用户提供两样东西：

**地址**：Firefly III 的根 URL，不带 `/api`。例：`http://192.168.1.10`、`https://firefly.example.com`。
验证：`curl -s -o /dev/null -w '%{http_code}' <地址>` 返回 200/302 即可达。

**个人访问令牌**：只能由用户从网页生成——
**登录 → 右上角头像 → 个人档案(Profile) → 左侧 OAuth → 个人访问令牌 → 创建新令牌**。
两个坑：
- 要的是**个人访问令牌（命令行令牌）**，不是「创建 OAuth 客户端」（那个要跳转网址，走授权码流程，命令行用不上）。
- 令牌只在创建后显示一次，`eyJ...` 开头约 1000 字符。**复制截断是最常见的 401 原因**（签名段应约 683 字符）。

写入配置：

```bash
mkdir -p ~/.prime/agent/fireflyiii-admin
cat > ~/.prime/agent/fireflyiii-admin/config.json <<'EOF'
{
  "FIREFLY_III_BASE_URL": "http://your-firefly-host-or-ip",
  "FIREFLY_III_ACCESS_TOKEN": "完整令牌",
  "FIREFLY_III_BYPASS_PROXY": true,
  "FIREFLY_III_TIMEOUT": 30
}
EOF
```

- `FIREFLY_III_BYPASS_PROXY` 默认 `true`：Windows 上 Python 会读注册表代理，Clash 一开就把内网请求打进代理返回 502。保持 `true`。
- 配置含令牌，不要提交到任何仓库。

**自检**：`<PY> "<SKILL_DIR>/scripts/ff.py" check` → `{"ok": true, "version": "6.7.9", ...}`。

| 现象 | 原因 | 处理 |
|---|---|---|
| 找不到配置 | 上表 5 条路径都没有 | 按上面写一份 |
| `401 Unauthenticated` | 令牌截断 / 过期 / 不是个人访问令牌 | 重新生成，整串复制 |
| `502 Bad Gateway` | 代理拦截 | 确认 `BYPASS_PROXY: true`；仍失败就临时关代理 |
| 连接失败 / 超时 | 地址错或服务未起 | 先 curl 地址 |
| `404 Resource not found` | 端点拼错，或多写了 `/api` | 见 2.2 路径写法 |

### 0.4 新实例先设主币种（否则首页全是 €）

Firefly III 装上后主币种默认是 **EUR**，所有汇总、图表、首页"本周期收支"都带 € 符号。即使你把每个账户建成 CNY，汇总行仍可能是 €。

主币种挂在 **user group（财务组）** 上，不在 `/v1/configuration` 里：

```bash
# 1. 查当前主币种
<PY> "<SKILL_DIR>/scripts/ff.py" raw GET v1/user-groups

# 2. 查目标币种的 id（不确定就先列全部）
<PY> "<SKILL_DIR>/scripts/ff.py" raw GET v1/currencies?limit=200

# 3. 改（title 必填，原样回填即可）
<PY> "<SKILL_DIR>/scripts/ff.py" raw PUT v1/user-groups/1 \
  --data '{"title":"你的邮箱","primary_currency_code":"CNY"}'
```

验证：`raw GET v1/summary/basic?start=2026-01-01&end=2026-12-31` 应返回 `net-worth-in-CNY` 这类键，而不是 `*-in-EUR`。

**必须在建账户之前做**。建完账户再改主币种不会转换历史数据，只会让新旧两套符号混在报表里。

## 1. Firefly III 是什么

开源个人财务管理系统（PHP/Laravel + MySQL；本技能在 **6.7.9** 上实测），核心是**复式记账**：每笔钱从一个账户流到另一个账户。收入、支出也建成账户，所以资产负债表与收支表天然自洽。数据挂在单个用户下，通过 REST API（`/api/v1`）完整读写。

必懂的数据模型——**ID 用错是绝大多数报错的来源**：

| 概念 | 说明 |
|---|---|
| 账户 `account` | 四类：`asset` 资产（银行卡/现金/支付宝）、`expense` 支出（商户/去向）、`revenue` 收入（工资来源）、`liability` 负债（信用卡/房贷）。另有 `import`、`initial-balance` 等内部类型 |
| 交易组 `transaction group` | 用户眼里"一笔交易"，即详情里的 `data.id` |
| 分录 `split` / `transaction journal` | 组内的具体行，有自己的 `transaction_journal_id`。一笔钱拆多条分类就是同组多 split |
| 预算 `budget` | 只对支出有效；`limits` 用 `start`/`end`/`amount` 设，**任意区间**，不必按月 |
| 分类 `category` | 自由归类，与预算互相独立 |
| 标签 `tag` | 多对多，可挂任意多条交易 |
| 账单 `bill` | 周期性支出（房租、订阅） |
| 存钱罐 `piggy bank` | 储蓄目标，可绑账户 |
| 规则 `rule` | 写入时自动加工（改分类、打标签、改预算） |
| webhook | 交易事件回调到外部 URL |

**最容易搞错的一条**：交易组 ID ≠ split ID。改整笔交易用组 ID，改单条分录要在 body 里带 `transaction_journal_id`。

## 2. 能做什么

244 个端点，28 个分组。**完整清单在 `references/api-index.md`**（方法 + 路径 + 一句话说明），不要在这里重复记忆。

高频分组速览：

| 想干的事 | 分组 | 参考手册 |
|---|---|---|
| 看/建/改账户 | accounts | `references/api/06-accounts.md` |
| 记账、查账、改账、删账 | transactions | `07-transactions.md` |
| 预算与额度 | budgets / available-budgets | `10-`、`11-` |
| 分类 / 标签 | categories / tags | `09-`、`08-` |
| 支出统计、看钱花哪了 | insight / summary / charts | `21-`、`22-`、`23-` |
| 按名字找 ID | autocomplete / search | `25-`、`24-` |
| 账单 / 存钱罐 | bills / piggy-banks | `12-`、`13-` |
| 挂发票/收据/凭证 | attachments | `18-attachments.md`（用 `attach` 命令） |
| 导入导出、批量改、清空 | data | `28-data.md` |

### 2.1 不知道用哪个端点时

| 用户说 | 用 |
|---|---|
| "这个月花了多少 / 收入多少 / 净资产" | `GET v1/summary/basic?start=&end=` |
| "各分类花了多少"、"哪个分类最贵" | `GET v1/insight/expense/category` |
| "哪些支出没挂预算" | 汇总用 `v1/insight/expense/no-budget`；明细要拉 `v1/transactions` 按 `budget_id` 为空过滤 |
| "预算还剩多少" | `GET v1/available-budgets?start=&end=` |
| "余额趋势 / 曲线" | `GET v1/chart/account/overview?start=&end=&period=1M` |
| "查某笔交易 / 找关键词" | `GET v1/search/transactions?query=` |
| "这个账户 / 这个分类的 ID 是几" | `GET v1/autocomplete/<资源>?query=` |
| "余额和 App 对不上 / 月度对账 / 改期初" | `GET v1/accounts` 看 `current_balance`；流程见 `references/operations.md` §11 |
| "改这笔交易的分类/预算/金额" | 先 `GET v1/transactions/{组ID}`，再 `PUT` 回写 split |
| "导出 / 清空" | `v1/data/export/*`、`v1/data/destroy`（后者不可逆） |

### 2.2 端点写法

三种等价，客户端都会拼成 `/api/v1/<path>`：

```
v1/accounts     /v1/accounts     accounts
```

Git Bash 会把 `/v1/accounts` 改写成 `C:/Programs/Git/.../v1/accounts`，客户端已自动修复，但**优先写不带前导斜杠的 `v1/accounts`**。

## 3. 怎么操作

### 3.1 日常命令

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" check           # 连通 + 鉴权 + 版本
<PY> "<SKILL_DIR>/scripts/ff.py" meta            # 账户/分类/标签/预算 一次取全
<PY> "<SKILL_DIR>/scripts/ff.py" list v1/accounts --type asset
<PY> "<SKILL_DIR>/scripts/ff.py" list v1/transactions --start 2026-11-01 --end 2026-11-30 --type withdrawal
<PY> "<SKILL_DIR>/scripts/ff.py" spec POST v1/transactions   # 切出手册里该端点章节
<PY> "<SKILL_DIR>/scripts/ff.py" delete v1/categories/7
<PY> "<SKILL_DIR>/scripts/ff.py" index budget    # 检索端点索引
```

#### 挂证明材料（发票、收据、合同、回款凭证）

一条命令完成「建元数据 + 上传字节」：

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" attach TransactionJournal 123 ./invoice.pdf \
  --title "餐饮发票" --notes "2026-11 报销"
```

- 第一个参数是挂载类型：`TransactionJournal`（**分录 ID，不是交易组 ID**）、`Transaction`、`Account`、`Budget`、`Bill`、`PiggyBank`、`Tag`
- 可选 `--filename` 覆盖存储文件名（默认取源文件名）
- 返回 `attachment_id` 和 `upload_status`（`204` 表示字节已传）

配套命令：

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" attach-list                    # 全部附件
<PY> "<SKILL_DIR>/scripts/ff.py" attach-list v1/transactions/123/attachments
<PY> "<SKILL_DIR>/scripts/ff.py" attach-get 7
<PY> "<SKILL_DIR>/scripts/ff.py" attach-download 7 ./out.pdf
```

上传走 `Content-Type: application/octet-stream`（原样二进制，不是 multipart）。单文件大小受实例 PHP 配置限制（默认 2 MB 量级），大文件先压缩或分拆。

#### 记账用 `tx`，不要手写 JSON

单笔交易的全部字段都是命令行开关，**不碰引号**：

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" tx \
  --type withdrawal \
  --amount 26.50 \
  --description "麻辣烫" \
  --date 2026-11-26T12:30:00+08:00 \
  --source 招商信用卡 --destination 餐饮 \
  --category 午餐 --budget 餐饮预算 \
  --tags workday,lunch \
  --notes "Items: 麻辣烫 1 份"
```

必填：`--type`（`withdrawal`/`deposit`/`transfer`）、`--amount`、`--description`。
其余可选：`--date`（只给 `YYYY-MM-DD` 时自动补当前真实时刻，不会用 00:00:00）、`--source`/`--source-id`、`--destination`/`--destination-id`、`--category`/`--category-id`、`--budget`/`--budget-id`、`--tags`（逗号分隔）、`--notes`、`--group-title`、`--apply-rules false`。

#### 复杂 payload 用文件，永不内联长 JSON

`--data` 支持四种写法，按场景选：

```bash
--data '{"a":1}'           # 极短的内联 JSON（能用但别用来写交易）
--data payload.json        # 文件路径，自动识别
--data @payload.json       # curl 风格显式文件
--data -                   # 从 stdin 读（配合 heredoc 或管道）
```

推荐写法——heredoc 写文件再传路径，引号问题彻底消失：

```bash
cat > /tmp/tx.json <<'JSON'
{
  "group_title": "超市采购",
  "transactions": [
    {"type":"withdrawal","amount":"60.00","description":"超市-食品","date":"2026-11-26T18:00:00+08:00","source_name":"现金","destination_name":"超市","category_name":"食品"},
    {"type":"withdrawal","amount":"40.00","description":"超市-日用品","date":"2026-11-26T18:00:00+08:00","source_name":"现金","destination_name":"超市","category_name":"日用品"}
  ]
}
JSON
<PY> "<SKILL_DIR>/scripts/ff.py" raw POST v1/transactions --data /tmp/tx.json
```

每次请求会在 stderr 打印实际 URL，方便核对参数有没有拼错；参数名不在手册里时会直接告警。

退出码：`0` 成功 / `1` 用法错误 / `2` 配置或连接失败 / `3` 自检失败 / `4` HTTP 4xx-5xx。

### 3.2 查文档（三级，从粗到细，全部在技能内）

| 层级 | 位置 | 什么时候用 |
|---|---|---|
| 1. 端点索引 | `references/api-index.md` | 知道想干什么，要找端点 |
| 2. 字段手册 | `references/api/NN-<分组>.md` | 已知端点，要请求体字段/类型/枚举/响应结构/错误码 |
| 3. 操作配方 | `references/operations.md` | 要现成的 payload 模板、统计维度矩阵、错误码全表 |

**找文件路径用 `index`，不要凭记忆拼编号**（分组顺序是 OpenAPI 的 tag 顺序，账户是 `06` 不是 `05`）：

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" index accounts     # → references/api/06-accounts.md
```

**手册不要整份读**。单份最大 88 KiB（约 2.5 万 tokens）。用 `spec` 切片：

```bash
<PY> "<SKILL_DIR>/scripts/ff.py" spec GET v1/transactions
```

或者先看段首行号再读区间：`grep -n '^## \`' "references/api/07-transactions.md"`。

未知字段时最快的确认方式：`spec` 查手册 → 仍不确定就 `GET` 一条真实数据看结构。

## 4. 口径（数字对不上多半是这里）

| 项 | 说明 |
|---|---|
| 日期区间 | `start` / `end` 用 `YYYY-MM-DD`，两端**都含**；要求 `start < end`，同一天会 422 |
| 时区 | 实例时区（`GET v1/about` 之外可用 `v1/configuration` 看），交易日期用带偏移的 ISO 8601 |
| "花了多少" | 优先 `v1/summary/basic` 的 `spent` 键，口径与网页首页一致；`insight/expense/*` 只统计挂了分类的支出，数值通常更小 |
| 多币种 | `summary` 返回 `spent-in-<币种>` 多套键，先看用户主币种（`v1/configuration` 或 `accounts` 的 `currency_code`），不要混加 |
| 转账不算支出 | `summary` 的 spent 不含 transfer；自己聚合时要排除 `type=transfer` |
| 负数 | 支出金额在 API 里是正数，方向由 `type` 决定；`opening_balance` 可为负 |

## 5. 操作硬规则

踩过的坑，违反会静默出错：

1. **写操作先展示再执行**：删除、批量更新、改预算额度、提交交易前，把要动的东西（ID + 名称 + 金额/影响范围）列给用户，确认后再调。
2. **改交易用 split 数组**：`PUT v1/transactions/<组ID>` 的 body 是 `{"transactions":[{...}]}`，每个已有 split 必须带 `transaction_journal_id`（新增的 split 不带）；只改一条也要放在数组里。**改成多 split 时 body 顶层还要带 `group_title`**（缺了 422「在有多笔交易时，组标题为必填项」）。改核心字段时先 `GET` 拿完整 split 再整体回写，最小局部更新容易漏。
3. **预算额度用 `POST v1/budgets/{id}/limits`**，不是 `/v1/budget-limits`（后者只有 GET）。改预算本身传 `budget_id`，`budget_name` 在 update schema 里标为只读。
4. **`source_name` 不会自动建账户**：名字对不上直接 422（"没有找到有效的来源账户"）。目标方向 `destination_name` 缺失时会自动新建，会污染账户表——优先用 ID，或先建账户。
5. **金额是字符串**：`"amount": "20.00"`。日期 ISO 8601 带时区，不要用 `00:00:00` 占位。
6. **分页**：列表默认 50 条/页，`meta.pagination.total_pages` 给总页数。要全量用 `list`（自动翻页，超上限会告警）；`--limit` 只是每页条数，不是总数。
7. **返回码**：创建 `200`（不是 201）、更新 `200`、删除 `204` 无 body、校验失败 `422`（`errors` 是"字段 → 错误数组"）。
8. **规则会改写结果**：`apply_rules: true` 可能改掉你提交的分类/预算/标签；要原样保留就传 `false`。
9. **删除是软删除，数据还在库里**：`DELETE` 只给行打 `deleted_at` 时间戳，API 从此看不见，但记录和字节仍占空间。所以"删掉了"和"抹掉了"是两件事——
    - 想让数据真正消失：`DELETE v1/data/purge`（清全部软删除数据）
    - **例外**：`data/purge` 不清附件表，附件行会残留（磁盘文件倒是会删）
    - `archive --purge` 也只做软删除。它的目的是"实例里不再显示、附件不占空间"，不是合规意义上的彻底抹除
    - **不要直连数据库改数据**。任何清理都走 API；API 做不到的（如附件行残留）就如实告诉用户，让他决定要不要在实例侧手工处理
10. **单笔记账用 `tx` 开关，多 split 或批量用 JSON 文件**：不要把长 JSON 内联在命令行里，引号会在 shell 里层层转义，出错时都不好看。写文件的唯一正确姿势是 `cat > f.json <<'JSON' ... JSON`（单引号包裹的 heredoc 不做变量替换）。
11. **上传附件前先处理图片**：`attach` 原样上传字节，不做任何转换。手机原图往往 2–8 MB，直接传会让实例磁盘一年涨几个 GB，而且 Firefly 不会自动缩图。
    上传前按这个规则处理（**用你自己的图像能力做，不要在 shell 里硬拼**）：
    - 只对图片（jpg/png/webp/heic/svg 之外的光栅图）；PDF / CSV / 扫描 PDF **一律不动**（重编码可能损坏发票二维码和文字层）
    - 长边缩到 ≤1600px，转 JPEG（发票/合同质量 85–90，照片可低至 65）
    - 目标 ≤150 KB；仍超就降质量重试，最低到 55
    - 压缩前先看尺寸：≤150 KB 且长边 ≤1600 的图不要重编码，重编码只会更大
    - 处理完再 `attach`，并在 stderr 或回复里说明"原 X MB → Y KB"；用户要原图就保留原文件另存
    这是策略不是命令：你若没有图像库可用，就直接传原图并明确告知用户它有多大。
    技能内有一个可选兜底：`scripts/imgprep.py`（探测 Pillow / ImageMagick / sips / ffmpeg，都没有则退出码 2）。用不用随你：
    ```bash
    <PY> "<SKILL_DIR>/scripts/imgprep.py" ./receipt.jpg          # → receipt-opt.jpg
    <PY> "<SKILL_DIR>/scripts/imgprep.py" ./photos --all          # 批量
    <PY> "<SKILL_DIR>/scripts/imgprep.py" ./receipt.jpg --info    # 只看不处理
    ```
    它会跳过 PDF/CSV 和已合规的图，跳过自己生成的 `*-opt.jpg`。
12. **负债账户要补 `interest`，否则 UI 露 `% ((firefly.interest_calc_null))`**：这是 Firefly 模板缺翻译键的 bug，不是数据坏了。建完负债账户后 `PUT /v1/accounts/{id}` 补 `{"interest": "2.05", "interest_period": "yearly"}`；无息借款填 `"0"`。详见 `references/operations.md` §8。
13. **账户类型决定 `type`**：`transfer` 两端必须都是 asset（银行卡、信用卡、预付卡、证券户都算 asset）；`withdrawal` 的目标只能是 expense 户——把 asset 填成目标会 422「找不到有效的目标账户」（例如 银行卡 → 预付/抖音团购券 要用 `transfer`，不能用 `withdrawal`）；`deposit` 的来源同理只能是 revenue（或负债，见 §10）。
14. **改期初余额要带日期**：`PUT v1/accounts/{id}` 改 `opening_balance` 时必须同时传 `opening_balance_date`，否则期初不变（余额也不变）。新建资产户时 `opening_balance` + `opening_balance_date` 一起给。
15. **对账（余额校准）**：`GET v1/accounts` 的 `current_balance` 是字符串，比余额前先 `float()`；差额先归因再补录，说不清来源就记对账调整。完整流程与对账调整账户的用法见 `references/operations.md` §11。
16. 更多 payload 模板、统计维度矩阵、错误码全表见 `references/operations.md`。

## 6. 边界

- 本技能不判断记账业务：不决定账户归类、不决定分类预算、不做票据/截图识别、不设计记账规则。
- 若环境里存在记账类技能，它负责"记成什么"，本技能负责"怎么落库"。
- 纯知识性问题（Firefly III 是什么、某功能在哪）直接答，不必调 API。
