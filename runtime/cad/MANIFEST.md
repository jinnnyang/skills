# cad — text-to-cad 发行物源码存档（Python 内核 + 查看器前端）

- **Origin**: https://github.com/earthtojake/text-to-cad（Thompson Labs LLC）
- **Version**: 上游 `v0.11.21`，基线 commit `bc9d27d8b271c797c9d3d3ede56ddbca1eb0cd24`（2026-11-29）；2026-11-30 归档
- **License**: MIT（`packages/cad/LICENSE` 随目录保留；前端各子包随仓库 MIT）
- **说明**: 本目录归档同一发行物 `cad` 的两部分源码——Python 内核与查看器前端。两者在上游同 monorepo、同版本、同周期发版；前端构建产物在运行时打包进 `cad` wheel 的 `cad_server/_runtime/`，由 `cad_server` 直接托管，故归入同一工具目录，一份台账描述完整源码边界。

## 布局（本地目录 → 上游路径 → 包 / 职责）

| 本地目录 | 上游路径 | 包 / 入口 | 职责 |
|---|---|---|---|
| `packages/cad/` | `packages/cad/` | Python `cad` | 模型库 `cad`、服务端 `cad_server`、命令行 `cad`、MCP stdio 传输 `cad_mcp`；`cadgen` 为旧名别名 |
| `packages/core/` | `packages/core/` | `@cad/core` | 框架无关共享 JS 库：网格→像素/运动，依赖 three / three-mesh-bvh / meshoptimizer |
| `packages/ui/` | `packages/ui/` | `@cad/ui` | 共享 React 组件库（radix-ui / 主题 / FileViewer） |
| `apps/web/` | `apps/web/` | `@cad/web` | 本地文件系统 CAD 查看器 React 客户端；后端为安装的 `cad_server.viewer` HTTP 应用 |
| `apps/mcp/` | `apps/mcp/` | `@cad/mcp` | MCP Apps 宿主下渲染的 CAD 页面（同一 FileViewer / 渲染器，换 MCP Apps 桥宿主） |
| `docs/` | 上游根 `docs/` | — | install / migrations / contributing 等仓库级文档归档 |

## Entry（Python 侧）

- 命令行：`cad`（入口 `cad_server.cli:main`，见 `packages/cad/pyproject.toml` `[project.scripts]`）
- 模型库：`import cad`（`packages/cad/src/cad/`）
- 服务端：`cad_server`（`packages/cad/src/cad_server/`：`_internal` / `cli` / `engine` / `mcp` / `plugin` / `viewer`）
- MCP stdio 传输：`cad_mcp`（`packages/cad/src/cad_mcp/`）；`cadgen` 为旧名别名（`packages/cad/src/cadgen/`）

## Install / Setup

- 本目录为**源码存档**，不是已安装运行环境；本地运行按各技能 Setup 段外部按需安装：
  `uv tool install --managed-python --python 3.14 cad`
- 不要直接用本目录源码替代已安装的 `cad` 工具；源码仅供审计、对照与必要时复建。

## Dependencies

### Python（`packages/cad/pyproject.toml`）

- 必需（server 与无内核模块）：`numpy>=2,<3`、`pillow`
- `build123d` extra（建模内核进程）：`build123d>=0.13.0,<0.14`、`cadquery-ocp-novtk>=8.0,<8.1`、`matplotlib`、`shapely>=2`、`ezdxf`、`scipy>=1.17.1,<2` 等
- 重型可选 extras（外置，不随本目录）：`kicad`（kicode）、`netgen`、`calculix`（cad-ccx）、`trimesh`、`mujoco`、`coacd`、`blender`（bpy）
- 原生 CAD 内核（OpenCASCADE / OCP）属 D2 外置运行时，不随源码目录分发

### npm（`packages/core`、`packages/ui`、`apps/web`、`apps/mcp` 各自 `package.json`）

- three、react、react-dom、radix-ui、lucide-react、meshoptimizer、three-mesh-bvh 等；安装与构建需 Node 工具链，本仓库不锁定其版本。

## Build / 发布关系

- 前端各包 `src/` 构建为 `dist/` ESM / 声明文件；`apps/web`、`apps/mcp` 的构建产物打包进 `cad` wheel 的 `_runtime/`，由服务端直接托管（见 `packages/cad/src/cad_server/assets.py`）。
- 本目录**只存源码**；`node_modules/`、`dist/` 构建产物不在仓库内。本地未搭建 npm 构建链，日常运行使用外部 `cad` 包内预构建产物，不以本目录源码复建前端。

## Self-check

- Python 侧：安装后 `cad --version`；本源码存档不提供独立自检命令。
- 前端侧：源码存档不提供自检；构建/类型检查命令见各子包 `package.json` `scripts`（build / typecheck / test）。

## Referenced by

- `skills/mechanical/build123d-3d-modeling`
- `skills/mechanical/3d-to-pdf-drawing`
- `skills/mechanical/sendcutsend-preflight`
- `skills/mechanical/orca-slicer-3d-print`

## Scope notes

- 归档范围：
  - `packages/cad/`：全部 Python 源码、`pyproject.toml`、`MANIFEST.in`、`setup.py`、`README.md`、`LICENSE`、`cad.pth`、`cad.start`
  - 前端四包：各包 `src/`、`docs/`、`scripts/`（构建辅助）、`package.json`、`README.md`、tsconfig / vite / postcss / vitest 等构建配置
  - `docs/`：上游根仓库级文档
- 未带入：`node_modules/`、`dist/`；上游根 `tests/`（376 项集成/浏览器测试，依赖完整内核与可选 extras，本机未复跑）；上游 `scripts/`（基准 / 打包 / 发布 / CI / 安装脚本，属开发设施）；`apps/docs`（Next.js 官网文档站）、`apps/api`（遥测/事件后端）、`packages/aliases`（PyPI 旧名占位包）属外围设施，未归档。
- 本地未实跑建模→查看器→导出链路，未执行前端安装、构建与浏览器实测；内核与可选 extras 版本约束以 `pyproject.toml` 为准。

## 更新记录

- 2026-11-30：归档基线 v0.11.21（commit `bc9d27d`），Python 内核与前端四包源码与上游逐文件核对一致；未在本机安装运行、未构建前端。
- 2026-11-30：原拆分的 `runtime/cad/`（Python）与 `runtime/viewer/`（前端）合并为本目录；内部按上游 `packages/`、`apps/` 层级组织，路径与上游一一对应。
