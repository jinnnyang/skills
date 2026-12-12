# github-state-machine

把 GitHub 当作状态机来操作：先探针 session（认证、scope、sudo、2FA、限流、权限），再识别页面/API 结果状态，最后只做一个安全动作并读回验证。API/CLI 是主通道，浏览器是回退。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-11），是 `gui-state-machine-skill` 的 GitHub 实例；无上游仓库。原目录与安装副本：`~/.prime/agent/skills/github-state-machine`。仓库副本与安装副本需手工同步。

## 触发

当需要自动化 GitHub 的 issue、PR 与 review、release、Actions、Projects、Discussions、wiki、通知、搜索、个人资料或仓库设置时使用；也用于 GitHub 调用返回 401/403/404/429 后判断下一步：刷新 scope、交给用户 sudo、退避或停止。

## 快速开始

```bash
cd "<SKILL PATH>"
python3 scripts/probe.py --repo OWNER/REPO > /tmp/github_probe.json
python3 scripts/classify.py /tmp/github_probe.json
python3 scripts/test_classify.py
python3 scripts/test_fixtures.py
```

浏览器回退：把 URL 写入临时目录的 `url.txt`，运行
`ego-browser nodejs < scripts/probe_page.js`，把 page 对象合并进 API probe 后再分类。分类器 `scripts/classify.py` 是单一事实来源，返回 `Decision(session, page, result, action, forbidden, handoff, retry_after)`。

## 文件

```
SKILL.md
scripts/classify.py       # 会话/页面/结果三层状态分类
scripts/probe.py          # gh / API 探针
scripts/probe_page.js     # 浏览器 DOM 探针（只报事实，不判定）
scripts/test_*.py         # 分类与 fixtures 回归
references/               # states / actions / permissions / review / web-pages / field-notes
fixtures/                 # 探针样本与分类用例
```

## 限制

- **API 优先**：`git` + `gh` + REST/GraphQL 优先；只有 UI-only 页面才用 ego-browser。
- **单一 bot 身份**：使用 `mistfolio`，不混用人类账号 `jinnnyang` 的 session/cookie/token。
- **不自动登录**：登录、CAPTCHA、2FA、sudo 重认证、计费/支付、创建 PAT/OAuth App 一律交给用户。
- **写操作有门禁**：破坏性或高影响动作需要明确确认和读回验证；结果未知不盲重试。
- **预算**：默认每批 20 次页面/请求；用完即停。
- **未知即停**：`P_UNKNOWN` / `R_UNKNOWN` 不写、不重试；截图只能作证据，不是继续操作的许可。
- **不抓内部接口**：只用官方 API，不调用 `_graphql`、不抓 HTML。

## 验证

`scripts/test_classify.py` 与 `scripts/test_fixtures.py` 覆盖会话、页面、结果三层分类和 fixtures；在线写入未自动化测试。
