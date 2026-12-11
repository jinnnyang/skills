# gb-cad-standards

CAD 设计规范与方法指导：国标制图规范（幅面、比例、图线、图层命名与配色、标注顺序 / 字高 / 公差 / 形位公差 / 粗糙度、块设计、DWT 模板、打印出图策略）、参数化设计、性能优化、AI+CAD 工作流、机械 / 建筑 / 市政公路 / 电气行业模板与设计检查清单；附 L1–L4 验证层级与设计-验证迭代环。

| Field | Value |
|---|---|
| Origin | Vendor 自 [delancy827/cad-skills](https://github.com/delancy827/cad-skills)（MIT，上游技能 `cad-designer`，v1.1.0） |
| Ingested | 2026-11-30 |
| Runtime source | A 档纯文档技能，技能目录内不含独立 CLI / 运行时包；不绑定特定 CAD 软件，规范适用于宿主 CAD 出图与离线 DXF 两条路线 |
| Local modifications | frontmatter 本地规范化（去 `category`/`version`/`author`，补 `license` 与 `metadata.repository`）；剥离 SolidWorks 移植对照括注、SW API 称谓与上游昵称"设计狮"；第十一 / 十二章验证层级与迭代环保留为通用 CAD 方法论 2026-12-11 按功能侧重二次改名 `cad-designer` → `gb-cad-standards`；|

## 触发条件

- 用户要判断图纸"怎么设计才对"：幅面 / 比例 / 图层 / 标注 / 公差 / 粗糙度 / 块与模板是否符合国标，或需要出图前的设计检查清单。
- 需要组织设计-验证迭代：从返回值、实体数、对象审计到视觉 QA 的分级验收。
- 与 host-cad-automation 配套：本技能定规范与验收标准，automation 负责在宿主 CAD 内实现绘图。
