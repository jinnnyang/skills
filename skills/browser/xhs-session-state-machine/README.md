# xhs-session-state-machine

用 ego-browser 操作小红书网页版（xiaohongshu.com）的状态机技能：识别登录、首页、搜索结果、笔记详情、限流、验证码、发布表单、草稿箱等状态，选择当前唯一安全动作；目标是完成任务且不触发风控。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-08），基于 ego-browser 和 `gui-state-machine-skill` 的模板；无上游仓库。原目录：`~/.prime/agent/skills/xhs-session-state-machine`。

## 触发

当需要用 ego-browser 搜索、阅读、评论或发布小红书笔记，或需要识别登录、限流、验证码、发布表单、草稿箱等页面状态时使用。

## 快速开始

```bash
cd "<SKILL PATH>"
ego-browser nodejs < scripts/comment_probe.js   # 评论挖掘，写 /tmp/xhs_comments.json
python3 scripts/test_xhs_state.py               # 离线状态测试
```

Python 侧用 `scripts/xhs_state.py` 的 `classify`、`Budget`、`KeywordLedger`、`PublishLog`、`check_publish_gate` 等。SKILL.md 里的 helper 示例用 `<SKILL PATH>` 占位，运行前替换为包含 SKILL.md 的目录。

## 限制

- **需要已登录的小红书会话**：不自动登录、不处理短信/滑块/点选验证码；遇到就交给人。
- **严格预算**：默认每次会话 2 次搜索、3 篇笔记、2 次评论展开、2 页评论、≤15 分钟；搜索间隔 60–120 秒、笔记间隔 20–60 秒；同关键词 24 小时 ≤2 次；发布 ≤1 次/天。超预算必须停。
- **限流/验证码不重试**：也不清 cookie、不换 IP/代理、不换设备/账号来“恢复”；这些会把警告升级成封禁。
- **单飞与单笔记**：一个页面、一次动作；一次只开一篇笔记，读完回搜索页。
- **明确未覆盖**：审核/申诉中的笔记、商品/购物笔记、视频/直播、通知/私信、个人主页 feed 浏览、搜索筛选与分页、多账号切换、创作者分析、超过两页的评论深挖。遇到按 `S_UNKNOWN` 停手询问。
- **评论数据只能走探针**：用 `comment_probe.js` 提取已加载评论，不解析 snapshot；评论在 `.note-scroller` 内，滚动到底会自动加载约 10 条根评论，按预算计数。
- **站点改版会失配**：DOM/类名/文案变化会导致状态误判；需要重新探针和更新信号。
- **发布有门禁**：必须预览 + 用户明确确认；发布频率和同主题间隔由 `PublishLog` 约束。
- **预算是保守默认，不是平台保证**：风控不可预测，预算降低风险但不消除风险。

## 文件

```
SKILL.md                    # 状态表、硬规则、预算、配方
scripts/xhs_state.py        # 分类器、预算、发布门禁
scripts/comment_probe.js    # 评论提取
scripts/test_xhs_state.py   # 离线测试
references/states.md        # 信号细节
references/operations.md    # ego-browser 配方
references/risk-control.md  # 风控依据
```
