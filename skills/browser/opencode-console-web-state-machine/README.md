# opencode-console-web-state-machine

用 ego-browser 操作 OpenCode Console（opencode.ai/console）的状态机技能：读套餐、Go 用量、余额、API key、账单和请求日志；买 credits、轮换 key、取消/恢复订阅等写操作必须经过内容绑定的确认。

本技能只操作网页 Console；不管理 OpenCode CLI、模型服务或本地 server。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-08），基于 ego-browser 和 `gui-state-machine-skill` 的模板；无上游仓库。原目录：`~/.prime/agent/skills/opencode-console-web-state-machine`。

## 触发

当需要查看 OpenCode Console 的套餐、Go 用量、余额、API key、账单或请求日志，或执行充值、轮换 key、取消/恢复订阅等写操作时使用。

## 快速开始

```bash
cd "<SKILL PATH>"
ego-browser nodejs < scripts/probe.js          # 只读，写 /tmp/oc_probe.json
python3 scripts/oc_state.py quota  /tmp/oc_probe.json   # 只看剩余额度
python3 scripts/oc_state.py report /tmp/oc_probe.json
python3 scripts/test_oc_state.py               # 66 个离线用例
```

多 workspace 时先把目标 org id 写到 `/tmp/oc_org.txt`。探针复用 ego space `opencode console` 的 `p1`，不接管用户标签页。

## 限制

- **需要已登录的浏览器会话**：凭据在 ego-browser 里；不自动输密码、不导出 cookie、不把 API key 打进页面。
- **只针对当前 Console**：页面结构、`/console/*` 接口或字段一变，探针和分类器就可能失配；先跑只读 probe 再动作。
- **单飞**：一个任务空间、一个页面、一次浏览器动作；不要并行。
- **多 workspace 要显式指定**：否则可能读错组织；先写 `/tmp/oc_org.txt`。
- **读操作 GET-only，写操作有门禁**：买 credits、取消/恢复订阅、建/删 key 需要精确确认（金额/key/套餐绑定），10 分钟内有效；过期预览不算同意。
- **不可逆与不重试**：金额和密钥操作不可逆；401 要重新登录/换 key，402 要充值，429 要改预算或退避，5xx 至多重试一次。
- **权限/地区差异**：免费层、Go 权益、403 scope 取决于账号；错误文本要读，不能盲目重试。
- **不是通用计费 API**：只覆盖 Console 暴露的读接口和受控写流程。

## 文件

```
SKILL.md                 # 状态表、原则、快速配方
scripts/probe.js         # 只读探针
scripts/oc_state.py      # 分类与报告
scripts/test_oc_state.py # 66 个离线用例
references/              # states / operations / risk-gates / site-map
```
