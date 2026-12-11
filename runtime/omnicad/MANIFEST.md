# omnicad — OmniCAD 2D 图纸 CLI 源码存档（D1）

- **Origin**: https://github.com/Haruhi764/OmniCAD-Skill
- **Version**: 上游 `v1.3.0`，基线 commit `f717b5b64c79ae8d09d4aa793aac70e9698e6696`（2026-12-02）；2026-11-30 首次归档 v1.2.0，2026-12-11 更新至 v1.3.0
- **License**: MIT（`LICENSE` 随目录保留）
- **Entry**:
  - 命令行：`omnicad`（入口 `omnicad.cli:main`，见 `pyproject.toml` `[project.scripts]`）
  - 模块方式：`python -m omnicad`
  - 源码包：`src/omnicad/`（28 个 Python 文件，250.0 KB）

## Install / Setup

- 本目录为**源码存档**，不是已安装运行环境；在独立虚拟环境外部按需安装：
  - 发行包：`pip install "omnicad-skill[intake,autocad]"`
  - 从本目录源码：`pip install ".[intake,autocad]"`（在 `runtime/omnicad/` 内、独立 venv）
- 不要直接用本目录源码替代已安装的 `omnicad` 命令；源码仅供审计、对照与必要时复建。

## Dependencies

- Python `>=3.10`
- 必需：`ezdxf>=1.4,<2`（纯 Python，无原生内核）
- 可选 extras：
  - `intake`：`pypdf>=5,<7`、`Pillow>=10`（PDF / 图片读取与校验）
  - `autocad`：`pywin32>=306`，仅 Windows；原生 DWG/PDF 发布需授权完整版 AutoCAD
- 系统工具：Poppler（PDF 栅格化比对，外部安装，不随本目录）
- 条件导入：`win32com` / `pythoncom` / `pywintypes` / `winreg` 仅 Windows AutoCAD 分支触发；`fcntl` / `msvcrt` 为跨平台条件锁导入，跨平台不触发

## Self-check

- 安装后运行 `omnicad capabilities`；本源码存档不提供独立自检命令。

## Referenced by

- `skills/mechanical/omnicad-2d-drafting`

## Scope notes

- 归档范围：`src/omnicad/` 全部 Python 源码、`pyproject.toml`、`LICENSE`、`CHANGELOG.md`
- 未带入：`tests/`（离线测试套件，本机未复跑）、`scripts/`（AutoCAD 冒烟与原生回归脚本）、`assets/`（品牌 SVG / gif 宣传资产）、`.github/`（CI 与 issue 模板）、`CONTRIBUTING.md`、`README.md` / `README_EN.md`（产品宣传页）
- 纯 Python、仓库内不含编译二进制；原生能力仅经 Windows AutoCAD COM 适配器，不随本目录分发
- 未验证：本机未安装运行；DXF 制图 / 审计 / OQA 链路未实跑；原生 DWG/PDF 发布未在本机 AutoCAD 环境测试
- 上游自述证据：43 项离线测试（Windows / Python 3.12）、AutoCAD 2023 原生冒烟；除 2023 外版本、macOS、LT 原生验收均未独立验证

## 更新记录

- 2026-11-30：归档基线 v1.2.0（commit `0dabd40`），20 个源码文件与上游逐文件哈希核对一致；未在本机安装运行。
