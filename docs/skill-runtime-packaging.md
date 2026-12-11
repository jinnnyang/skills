# 技能工具包安放规范（Runtime Packaging）

> 定案日期：2026-11-30
> 适用范围：本仓库 `C:\Users\jinnn\Documents\skills` 全部技能与其引用的工具包
> 关联：`docs/skill-library-reorg.md`（分类目录改造）、`runtime/README.md`（共享目录）

## 一、原则：契约自包含，本体不必内联

"技能自包含"分两层：

- **调用契约必须自包含**：命令名、参数、版本约束、前提条件、自检方式写进技能 README / SKILL.md，Agent 拿到技能就知道怎么调用、缺什么。
- **工具包本体不必内联**：强绑定的是调用契约，不是文件位置。工具本体按体量、依赖、可移植性、复用范围分档安放，不默认塞进技能目录。

## 二、五档分类

| 档位 | 安放位置 | 工具包特征 | 本地实例 |
|---|---|---|---|
| **A 纯文档型** | 仅 `SKILL.md` + `references/` | 无程序；调用 Agent 通用能力，或假定外部已装 CLI | `browser/playwright-cli`、`gitnexus/gitnexus-cli`、`mechanical/cad-*` 文档层 |
| **B 内联辅助脚本** | 技能目录 `scripts/` | 解释型片段（.py/.mjs/.sh），轻依赖，技能专用，随技能一起修改 | `documents/pdf/*.py`、`browser/chrome-cdp/*.mjs` |
| **C 捆绑小型 CLI / 库** | 技能目录内：`bin/` 启动器 + `lib/` 源码 + 依赖清单 | 纯解释型、体量小、无原生二进制、许可允许再分发、与技能同生共死 | `meta/verifier-hub`（`bin/verifier` + `bin/verifier.cmd` + `lib/*.py` + `requirements.txt`）、`terminal/term-cli`（脚本本体 + install.sh） |
| **D 共享目录外置** | 仓库级 `runtime/<tool-slug>/` | 独立 CLI / Python 包 / 略大型应用；可再分发、体积可控、被一个或多个技能引用 | 待收编：跨技能复用的独立 CLI；体量中等的解释型包 |
| **E 外部宿主 / 服务** | 不打包，技能只声明前提 | 商业软件、重型原生内核、浏览器引擎、需账号授权的云服务 | OmniCAD 路线依赖的完整版 AutoCAD；agentcad 可选云端；text-to-cad 的 OCP/OCCT 内核 |

### D 档内部再分两类

- **D1 入 `runtime/`**：纯解释型或仅轻量原生绑定、体积可控、许可允许再分发的独立包/CLI/小型应用。
- **D2 不入库，外部按需安装**：超大原生内核与重运行时（OpenCASCADE/OCP 绑定、浏览器引擎、重型求解器）、平台绑定商业软件、需授权服务。技能 README 只记安装契约（安装命令、版本约束、自检命令），本体不进仓库。

## 三、归档判据

一个工具包满足**任一**条件，不得 vendor 进技能目录（归 D2 或 E）：

- 含编译二进制或原生库（.so/.dll/.dylib/.pyd/.node、OCP/OCCT 绑定、浏览器引擎、CasADi 等）；
- 体量到几十 MB 级，会撑大技能目录或仓库；
- 有独立版本号与发版节奏，需要跟随上游更新；
- 平台绑定（仅 Windows COM、特定系统库、特定发行版）；
- 许可不允许再分发；
- 被多个技能共用（优先放 `runtime/` 共享，不各拷一份）。

反过来同时满足以下条件，才进 C 档内联：纯 Python/Node 源码、标准库为主、体量小、与技能一起演进、许可允许再分发。

## 四、`runtime/` 目录布局与 MANIFEST 格式

```
runtime/
├── README.md
└── <tool-slug>/              # kebab-case，与工具主名一致
    ├── MANIFEST.md           # 必填
    └── ...                   # 工具本体
```

`MANIFEST.md` 模板：

```markdown
# <tool-slug>

- **Origin**：上游仓库 / 作者（URL）
- **Version**：收编版本 tag / commit / 收编日期
- **License**：许可名与再分发状态
- **Entry**：调用入口（相对路径或命令名）
- **Install / Setup**：安装或恢复方式（命令、目标位置）
- **Dependencies**：运行时依赖与版本约束；可选 extras
- **Self-check**：自检命令（存在性 / 版本 / 依赖导入）
- **Referenced by**：引用本工具的技能目录列表
- **Scope notes**：已知边界、平台限制、未验证项

## 更新记录

- YYYY-MM-DD：收编基线 vX.Y.Z（commit `<sha>`），本机验证：<结果>
- YYYY-MM-DD：vX.Y.Z → vX.Y.Z，变更摘要 <…>，本机验证：<结果>
```

## 五、各档配套约定

1. **依赖声明**
   - B / C 档：技能目录内提供依赖清单（`requirements.txt` / `pyproject.toml` / `package.json` 之一）；C 档不可缺。
   - D 档：依赖写进 `runtime/<tool>/MANIFEST.md`。
   - D2 / E 档：只记版本约束与安装命令，不锁本地环境。
2. **自检**：可选 `scripts/check-runtime`（或 MANIFEST 记录的自检命令），首次调用前检测命令存在、版本、依赖能否导入。
3. **路径**：技能内调用走技能根 / 仓库根相对路径，不写死绝对路径；跨技能引用走注册表技能名；引用 `runtime/` 用仓库根相对路径 `runtime/<tool-slug>/`。
4. **Windows 启动器**：无扩展名脚本不能被 cmd/PowerShell 直接执行。C 档 CLI 须配 `.cmd` 启动器，或文档明确走 `python bin/<entry>` 调用（verifier-hub 先例：`bin/verifier` + `bin/verifier.cmd`）。
5. **共享去重**：同一 CLI 被多技能使用时，放 `runtime/<tool>/` 一份，各技能 README 记录引用；不在各技能目录重复 vendor。
6. **许可核对**：vendor 前确认上游许可允许再分发；Proprietary / internal 版本仅限本机内部使用，不对外分发（verifier-hub 先例）。
7. **可再生产物不入库**：`node_modules/`、`__pycache__/`、拉取缓存 `data/`、日志、临时备份一律 `.gitignore`，不进技能目录本体（参照 `github/github-read-repo/.gitignore`）。

## 六、更新策略（定案 2026-11-30）

- 仓库由用户与 Agent 共同维护；**vendor / 外置工具包不自动跟随上游更新**。
- Agent 检测到上游新版本时，只向用户提示：新版号、变更摘要、兼容性影响；不擅自升级。
- 是否更新由用户显式拍板；更新后替换本体，在 `MANIFEST.md` 更新记录里写明：新旧版本、日期、变更摘要、本机验证结果。
- 收编基线冻结在当前快照；未经验证的上游新版不进仓库。

## 七、校验规则（`scripts/check_skills.py` 落地项）

校验基于 **git 跟踪文件**（`git ls-files`），已忽略的缓存 / 依赖目录不误报。

1. **禁带原生二进制 / 打包本体**：技能目录跟踪文件中出现 `.exe/.dll/.so/.dylib/.pyd/.node/.whl/.jar/.bin` 等本体扩展名 → 报错，应移入 `runtime/<tool>/`（D1）或改为外部安装（D2/E）。
2. **C 档须有依赖清单**：技能目录含 `bin/` 启动器或 `lib/` 包目录（判定为 C 档捆绑 CLI/库）时，必须存在 `requirements.txt` / `pyproject.toml` / `package.json` 之一。
3. **runtime 工具须有 MANIFEST**：`runtime/<tool-slug>/` 目录必须含 `MANIFEST.md`。
4. **大文件提示**：跟踪单文件 > 5 MB 记入告警（`assets/` 图片、`examples/` 示例模型除外，在 README 说明体量来源）。

阈值与扩展名清单集中在 `check_skills.py` 顶部常量，便于调整。

## 八、现有技能归类现状（2026-11-30 盘点）

| 技能 | 档位 | 工具本体现状 | 备注 |
|---|---|---|---|
| `meta/verifier-hub` | C | `bin/` + `lib/` + `requirements.txt` | C 档范本；`lib/__pycache__/` 不入库 |
| `terminal/term-cli` | C | 脚本本体平铺技能根 + `install.sh` | 纯 shebang 脚本；硬依赖 tmux，Windows 需 WSL/MSYS |
| `documents/pdf`、`documents/sheet`、`documents/pptx`、`design/*`、`documents/docx` | B | `scripts/` 内 Python 片段 | 轻依赖，随技能演进 |
| `browser/playwright-cli`、`gitnexus/*` | A | 仅文档；CLI 外部已装 | playwright-cli 依赖外部 Playwright；gitnexus 为全局 npm 包 |
| `mechanical/cad-*`（text-to-cad） | A + D1 + D2 | 技能文档内联；`cad` 发行物源码（Python 内核 + 查看器前端）统一归档 `runtime/cad/`；OCP/OCCT 内核与重型 extras 外部 `uv tool install` 按需安装 | 源码为存档对照用，运行用外部 `cad` 包；原生内核不入库 |
| `mechanical/omnicad-2d-drafting` | A + D1 | 技能文档 + references/examples 内联；`omnicad` CLI 源码归档 `runtime/omnicad/`；ezdxf 必需依赖与 intake/autocad extras 外部独立 venv 安装 | 纯 Python 无原生内核；源码存档对照用，运行用外部 `omnicad-skill` 包；原生 AutoCAD 发布为 E 档宿主前提 |
| `mechanical/host-cad-automation`、`mechanical/gb-cad-standards` | A（宿主 E） | 纯文档；automation 随附轴承座案例脚本（B 档样例）；宿主 CAD（AutoCAD/中望/浩辰）与 `pyautocad`/`pywin32` 外部外置 | 第三条路线：宿主软件 COM 驱动；无宿主 CAD 时走 ezdxf 离线 DXF fallback |
| `mechanical/agentcad-3d-loop` | A + D2 | 技能清单文档内联；`agentcad` CLI 本体与原生 OCP 绑定（build123d 0.10 + cadquery-ocp 7.8 + ocp_gordon <0.3）经 PyPI 外部安装，源码不入 `runtime/`；Python 3.10–3.12 | 3D 参数化建模 + Inspect→Deliver 反馈闭环；CadQuery 为可选 extras；上游 Alpha 阶段 |
| `github/github-read-repo` | B + 可再生产物 | `scripts/`（tsx）；`data/`、`node_modules/` 已 gitignore | 缓存与依赖不入库 |

### runtime/ 归档清单（2026-11-30）

| 目录 | 上游 | 分档 | 说明 |
|---|---|---|---|
| `runtime/cad/` | earthtojake/text-to-cad v0.11.21（MIT） | D1 源码存档 | 同一发行物：Python 模型库、`cad_server`、`cad` 命令、`cad_mcp` stdio 传输（`packages/cad/`）；前端 `@cad/core`、`@cad/ui`（`packages/`）、`@cad/web`、`@cad/mcp`（`apps/`）；含上游根 `docs/`；原生内核与重型 extras 外置（D2）；`node_modules/`、`dist/` 不入库，运行用外部 `cad` 包预构建产物 |
| `runtime/omnicad/` | Haruhi764/OmniCAD-Skill v1.2.0（MIT） | D1 源码存档 | 2D 图纸 CLI：`src/omnicad/` 20 个 Python 文件（DXF 制图 / 限定修订 / OQA 验收 / 可选 AutoCAD COM 发布）；纯 Python ezdxf，无原生内核；`intake`（pypdf/Pillow）、`autocad`（pywin32，仅 Windows）extras 与 Poppler 外置；运行用独立 venv 安装 `omnicad-skill` |

未归档：text-to-cad 上游 `apps/docs`（官网文档站）、`apps/api`（遥测后端）、`packages/aliases`（旧名占位包）、根 `tests/` 与 `scripts/`（集成测试与打包/发布/CI 设施）；OmniCAD 上游 `tests/`、`scripts/`、`assets/`（品牌资产）、`.github/`，定性见各 MANIFEST。

## 九、边界案例

- **OmniCAD 的 `omnicad`**：纯 Python wheel + ezdxf、无原生内核，按体量够得上 C 档；但它是独立 CLI、自带测试与发版记录，按"独立发版"判据更适合 D1（入 `runtime/`）或 D2（pip 装 wheel），技能目录只留调用契约。
- **term-cli**：纯脚本可内联，上游另有独立安装器与发版；现状为脚本本体 vendor 进技能目录、`install.sh` 保留。更新以用户拍板为准，不自动追上游。
- **agentcad CLI**：build123d 0.10 + OCP 7.8 原生绑定，D2 外置、源码不归档；技能薄壳入 `mechanical/agentcad-3d-loop/`，本体经 PyPI `pip install agentcad` 安装。
