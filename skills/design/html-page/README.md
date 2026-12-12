# html-page

单页 HTML 开发技能：设计、生成自包含 .html 交付物（内联 CSS/JS、响应式、组件设计）。必读链：frontend-design.md（设计立场，改编自 anthropics/skills frontend-design, Apache-2.0）→ 灵动报告 interactive-report.md；图表场景走 chart/atlas.md（图表选型图谱 + 交互实现）。`scripts/shot.py` 一次完成加载+截图+结构/错误/溢出检查（Playwright 优先，自动降级 chrome/edge CLI）。

## 触发条件

- 需要生成或修改可在浏览器直接打开的静态 HTML 页面：单页展示、活动页、原型页、HTML 模板、页面片段。
- 不适用：前后端工程、服务端接口、数据库、构建部署。

| Field | Value |
|---|---|
| Origin | Vendored from Doubao desktop agent workspace skills (`...\.doubao\agent_mode\workspace\.skills\html`) |
| Vendored date | 2026-10-23（上游随 Doubao 桌面端更新，无独立版本号/公开仓库） |
| Author / License | ByteDance Doubao team / 未附许可；仅个人内部使用，不用于商业用途。frontend-design.md 上游为 anthropics/skills（Apache-2.0），文内已注明改编 |
| Vendored scope | SKILL.md、references/、scripts/ 原样拷贝 |
| Local modifications | frontmatter `name: html` → `html-page`（避免与通用技能名冲突）；「发布成 doubao-html 链接」路径改为注明平台不适用；剔除 `agents/`、`assets/` |
| Vendored date | 2026-10-23（上游随 Doubao 桌面端更新，无独立公开仓库） |
| Upstream sync | 2026-12-12 对照 v1.0.83（2026-12-09）：仅新增「禁止 Base64 内嵌」一条规则，其余交付规则 v1.0.79 时已吸收，不整版覆盖（仓库版为设计方法论超集）。2026-11-28 对照上游重构版（SKILL.md v1.0.79，2026-11-25）：上游删除了 references/、SKILL.md 改为交付/发布向。本仓库保留原 SKILL.md 设计方法论与全部 references/（现为唯一存世副本），仅同步新版 `scripts/shot.py`（无自动修复，快检 + 截图 + `--json`），自检小节按新脚本重写，并吸收上游两条 CSS 规则（导航吸顶用 sticky、容器内文字用 span 包裹） |

## 实测

shot.py 在本机跑通（无 Playwright，自动降级 Chrome CLI 截图 + lint 报告 + auto-fix）。

## 与本仓库的关系

与 `creative/claude-design`、`popular-web-designs` 同域互补：本技能强在「报告型 HTML」——图表交互、灵动叙事报告、截图自检管线。
