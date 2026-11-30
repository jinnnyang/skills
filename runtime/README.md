# runtime/ — 技能共享工具包目录

本目录存放被一个或多个技能引用的**独立工具包、CLI、略大型应用**本体。技能目录本身保持精简：只放 `SKILL.md`、`references/`、`scripts/`（轻量片段）、`assets/`；强绑定但不宜内联进技能目录的工具本体，统一归集到这里。

## 目录布局

```
runtime/
├── README.md              # 本文件
└── <tool-slug>/           # 每个工具一个 kebab-case 目录
    ├── MANIFEST.md        # 来源 / 版本 / 许可 / 入口 / 依赖 / 自检 / 引用技能 / 更新记录（必填）
    └── ...                # 工具本体（源码、解包的包、启动器、必要的资源）
```

- `<tool-slug>` 与工具主名一致，kebab-case，不加技能分类前缀。
- 一个工具只存一份；多个技能共用时在各自 README 引用同一个 `runtime/<tool-slug>/`，不重复 vendor。
- 工具本体的安装/恢复方式写进该目录 `MANIFEST.md`，不在技能目录里散落安装脚本。

## 当前归档工具

| 目录 | 上游 | 内容 | 分档 |
|---|---|---|---|
| `cad/` | earthtojake/text-to-cad v0.11.21（MIT） | 同一发行物源码存档：Python 内核（模型库、`cad_server`、`cad` 命令、`cad_mcp` stdio 传输，置于 `packages/cad/`）与查看器前端（`@cad/core`、`@cad/ui` 置于 `packages/`，`@cad/web`、`@cad/mcp` 置于 `apps/`）；含上游根 `docs/` 归档 | D1 源码存档；原生 OCP/OCCT 内核与重型 extras 外置（D2）；`node_modules/`、`dist/` 不入库，运行用外部 `cad` 包预构建产物 |
| `omnicad/` | Haruhi764/OmniCAD-Skill v1.2.0（MIT） | 2D 图纸 CLI 源码：`src/omnicad/` 20 个 Python 文件（DXF 制图 / 限定修订 / OQA 验收 / 可选 AutoCAD COM 发布）；纯 Python ezdxf，无原生内核 | D1 源码存档；`intake`（pypdf/Pillow）、`autocad`（pywin32，仅 Windows）extras 与 Poppler 外置；运行用独立 venv 外部安装 `omnicad-skill` |

未归档的上游外围设施（仅在各 MANIFEST 记录定性）：`apps/docs`（官网文档站）、`apps/api`（遥测/事件后端）、`packages/aliases`（PyPI 旧名占位包）、根 `tests/` 与 `scripts/`（集成测试与打包/发布/CI 设施）。

## 每个工具必须有 MANIFEST.md

格式见 `docs/skill-runtime-packaging.md` 的「MANIFEST 格式」一节。至少记录：上游来源、收编版本（tag/commit/日期）、许可、调用入口、运行时依赖与版本约束、自检命令、被哪些技能引用、更新记录。

## 什么放这里，什么不放

**放这里（D 档）**：可再分发、体积可控、技能强绑定的独立 CLI / Python 包 / 小型应用；纯解释型或仅带轻量原生绑定。

**不入库，走外部按需安装**：超大原生内核与重运行时（如 OpenCASCADE/OCP 绑定、浏览器引擎、重型求解器）、平台绑定的商业软件、需要账号或授权的服务。这类只在技能 README 记录安装契约（命令、版本约束、自检方式），本体不进仓库。判据与完整分档见规范文档。

## 更新策略（定案 2026-11-30）

- 本仓库由用户与 Agent 共同维护；**vendor / 外置工具包不自动跟随上游更新**。
- Agent 发现上游有新版本时，只向用户提示差异（新版号、变更摘要、兼容性影响），不擅自升级。
- 是否更新由用户显式拍板；更新后替换本体，并在 `MANIFEST.md` 记录：新旧版本、日期、变更摘要、本机验证结果。
