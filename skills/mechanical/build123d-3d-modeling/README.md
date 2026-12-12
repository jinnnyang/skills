# build123d-3d-modeling

3D 参数化零件、装配体、机构与 2D 切割轮廓建模：模型写成 build123d Python 脚本，由本地 `cad` 命令构建并在查看器中展示，可导出 STEP / STL / 3MF / GLB / DXF，并做 CNC、钣金、注塑、3D 打印的可制造性检查。

| Field | Value |
|---|---|
| Origin | Vendor 自 [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad) v0.11.21（MIT，上游技能 `cad`）；2026-12-11 更新至 v0.11.25（tag 1166020） |
| Ingested | 2026-11-30 |
| Runtime source | `cad` 发行物源码存档 `runtime/cad/`：Python 内核（`packages/cad/`）与查看器前端（`packages/core`、`packages/ui`、`apps/web`、`apps/mcp`）；运行时按 SKILL.md 外部 `uv tool install cad` 安装，源码仅供审计对照 |
| Local modifications | 技能改名 `cad` → `cad-modeling`；Setup 段改为外部 uv 工具按需安装说明；剔除 `agents/openai.yaml`；跨技能引用改为本地技能名；未收编的 FEA、机器人描述技能相关引用已删除 2026-12-11 按功能侧重二次改名 `cad-modeling` → `build123d-3d-modeling`； 2026-12-11 同步上游 v0.11.25：SKILL.md 更新（制造性检查改为形状定型后一次执行、自选工艺视为假设须报告、Setup 简化为 uv tool install --force、FEA/机器人引用保持本地策略删除）、references/exports.md 与 manufacturing-printing.md 更新、examples 新增 assemblies/parallel_jaw_gripper 与 sandworm（GSL 隐式模型）、models README 同步；|

## 触发条件

- 用户要建模、修改、测量、检查、动画化或导出零件 / 装配体 / CAD 文件（STEP、STL、3MF、GLB、DXF、xbf）。
- 用户要判断一个零件能否机加工、切割折弯、注塑或 3D 打印（DFM 检查）。
