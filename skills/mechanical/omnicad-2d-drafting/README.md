# omnicad-2d-drafting

面向可编辑 2D 工程图的 DXF 制图、限定范围修订与证据驱动工程 QA（OQA）：按已审定尺寸生成 / 修订 DXF，实测几何对照契约校验，证据与工件哈希绑定；可选经 Windows 完整版 AutoCAD 发布原生 DWG/PDF。

| Field | Value |
|---|---|
| Origin | Vendor 自 [Haruhi764/OmniCAD-Skill](https://github.com/Haruhi764/OmniCAD-Skill) v1.2.0（MIT，上游技能 `omnicad-skill`）；2026-12-11 更新至 v1.3.0（基线 commit f717b5b） |
| Ingested | 2026-11-30 |
| Runtime source | CLI 源码存档 `runtime/omnicad/`（D1，纯 Python ezdxf，供审计与复建对照）；运行时在独立 venv 外部安装 `omnicad-skill`，见 SKILL.md Setup 段 |
| Local modifications | 技能改名 `omnicad-skill` → `cad-omnicad`；Setup 段改为外部 venv 安装契约并引用 `runtime/omnicad/`；剔除 `assets/` 品牌 SVG/gif、`scripts/` 冒烟回归脚本、`tests/`、`.github/`、`CONTRIBUTING.md` 与宣传页 README、QQ 群与徽章链接；`evidence-index.md` 中指向未随附 `tests/`、`scripts/` 的链接改为纯文本标注；`references/` 九份文档原样带入（上游 release 链接作为出处保留）；2026-12-11 v1.3.0 增量同步：`references/` 新增 drafting-v13 / omnigb-rc1-audit / rc2-experiments / rc3-workflows / design-backlog-v121，指向未随附 `tests/`、`scripts/` 的链接改为纯文本标注；同日按功能侧重二次改名 `cad-omnicad` → `omnicad-2d-drafting` |

## 触发条件

- 用户要 2D 工程图、轴 / 法兰 / 机械零件图、土建 / 建筑 / 工艺 / 车间布局 2D 几何，或限定范围的 DXF 修订。
- 需要尺寸与图层校验、图纸核验、证据化验收，或 Windows 完整版 AutoCAD 下的 DWG/PDF 原生发布与回读审计。
- 不用于通用 3D 建模、BIM、CNC 刀路编程、图纸自动矢量化或工程认证；缺失关键参数时先询问，不凭空补全。
