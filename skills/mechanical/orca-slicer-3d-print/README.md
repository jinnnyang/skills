# orca-slicer-3d-print

3D 打印交付：用 OrcaSlicer 命令行把 STL / 3MF / OBJ 切片为 G-code；Bambu Lab 打印机通过 Bambu Connect 交付切片文件，其他打印机交付 G-code 由本机 app / 网页界面 / SD 卡打印。

| Field | Value |
|---|---|
| Origin | Vendor 自 [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad) v0.11.21（MIT，上游技能 `print3d`）；2026-12-11 更新至 v0.11.25（tag 1166020） |
| Ingested | 2026-11-30 |
| Runtime source | `cad` 发行物源码存档 `runtime/cad/`：Python 内核（`packages/cad/`）与查看器前端（`packages/core`、`packages/ui`、`apps/web`、`apps/mcp`）；运行时按 SKILL.md 外部 `uv tool install cad` 安装，源码仅供审计对照 |
| Local modifications | 技能改名 `print3d` → `cad-print3d`；Setup 段改为外部 uv 工具按需安装说明；剔除 `agents/openai.yaml`；可打印性检查的引用改为 build123d-3d-modeling 技能 2026-12-11 按功能侧重二次改名 `cad-print3d` → `orca-slicer-3d-print`； 2026-12-11 同步上游 v0.11.25：SKILL.md 更新（Setup 简化、新增 orcaslicer thumbnails 打印机屏缩略图流程）、跨技能引用保持本地名；|

## 触发条件

- 用户要把模型切片、打印或发送到打印机（Prusa、Bambu Lab、Creality、Voron 及多数 FDM 打印机）。
- 零件本身的设计与可打印性检查（壁厚、悬垂、支撑、朝向）属于 build123d-3d-modeling 技能。
