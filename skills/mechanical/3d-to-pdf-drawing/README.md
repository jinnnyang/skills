# 3d-to-pdf-drawing

由 3D 零件几何投影生成带尺寸的 PDF 工程图：正交视图、隐藏线、中心线、孔标注、注释与标题栏；模型改动后重跑图纸脚本，视图与标注数值跟随更新。

| Field | Value |
|---|---|
| Origin | Vendor 自 [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad) v0.11.21（MIT，上游技能 `engineering-drawing`） |
| Ingested | 2026-11-30 |
| Runtime source | `cad` 发行物源码存档 `runtime/cad/`：Python 内核（`packages/cad/`）与查看器前端（`packages/core`、`packages/ui`、`apps/web`、`apps/mcp`）；运行时按 SKILL.md 外部 `uv tool install cad` 安装，源码仅供审计对照 |
| Local modifications | 技能改名 `engineering-drawing` → `cad-drawing`；Setup 段改为外部 uv 工具按需安装说明；剔除 `agents/openai.yaml`；2D 轮廓 / 展开图的引用改为 build123d-3d-modeling 技能 2026-12-11 按功能侧重二次改名 `cad-drawing` → `3d-to-pdf-drawing`；|

## 触发条件

- 用户要工程图、带尺寸的图纸、车间 / 制造图纸、蓝图，或“这个零件的 2D 视图”。
- 不用于 DXF 下料轮廓或钣金展开（那是 build123d-3d-modeling 技能的范畴）。
