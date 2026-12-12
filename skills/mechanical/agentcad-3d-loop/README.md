# agentcad-3d-loop

面向 AI Agent 的 CLI 驱动 3D CAD 反馈闭环：Inspect → Specify → Build → Validate → Deliver。执行 build123d Python 脚本（可选 CadQuery 兼容运行时），产出版本化 STEP 文件、PNG 渲染、网格导出（STL/GLB/OBJ）、几何指标、版本 diff 与拓扑检查报告；适用于新建 3D 参数化模型，以及对导入 STEP/BREP 的限定范围编辑。

| Field | Value |
|---|---|
| Origin | Vendor 自 [jdilla1277/agentcad-skill](https://github.com/jdilla1277/agentcad-skill)（Apache-2.0，作者 James Dillard）；skill 清单基线 commit `2b44ac5`（2026-12-06，2026-12-11 自 f54e98a 更新），release.json 标 CLI v0.8.5；CLI 源码仓库 [jdilla1277/agentcad](https://github.com/jdilla1277/agentcad) HEAD `90aa99d`（pyproject v0.8.5，Alpha，2026-12-11 自 2741783 更新） |
| Ingested | 2026-11-30 |
| Runtime source | D2 外置：`agentcad` CLI 本体经 PyPI `pip install agentcad` 外部安装，源码不入库、不入 `runtime/`。硬依赖含原生 OpenCascade 绑定（`build123d` 0.10.x + `cadquery-ocp` 7.8 + `ocp_gordon` <0.3）；Python 要求 >=3.10,<3.13（OCP 绑定不支持 3.13+）。可选 extras：`cadquery`（CasADi 原生栈）、`cloud`、`mcp`。技能目录仅 A 档清单文档 |
| Local modifications | 技能改名 `agentcad` → `cad-agentcad`；frontmatter 剔除规范外字段 `compatibility`、`allowed-tools`、`version` 与 `metadata.openclaw`（OpenClaw 平台安装清单），补 `license` 与 `metadata.repository`/`upstream_skill`/`cli_repository`；SKILL.md 英文操作契约原样保留；未带入上游市场宣传 README 与 `release.json`（版本/摘要信息并入本 README 与规范现状表） 2026-12-11 按功能侧重二次改名 `cad-agentcad` → `agentcad-3d-loop`； 2026-12-11 同步上游 2b44ac5：SKILL.md 正文按上游 v0.8.5 契约更新（--experimental-changes 受控修订流、丢失响应恢复语义、MCP Apps viewer 与 sketch regions），frontmatter upstream_version 同步 0.8.5；|

## 触发条件

- 用户要新建 3D 参数化零件/装配、对导入的 STEP/BREP 做限定范围编辑，或需要版本对比、几何健康检查、尺寸/特征核验、STEP/STL/GLB/OBJ 导出。
- 需要 Agent 按"检查 → 约定 → 建模 → 验证 → 交付"闭环产出带证据的 3D 工件。
- 不用于 2D DXF 工程图（那是 omnicad-2d-drafting 的范畴）；不用于驱动已安装的宿主 CAD 软件出 DWG（那是 host-cad-automation 的范畴）。

## 安装与自检

```bash
pip install agentcad          # 需 Python 3.10–3.12
agentcad --help               # 命令参考；agentcad docs <section> 读内置文档
```

CLI 与原生 OCP 绑定不随本技能分发；若 `agentcad` 不在 `$PATH` 或导入 OCP 失败，先在兼容 Python 环境完成安装，再使用本技能的工作流。
