# host-cad-automation

经宿主 CAD 软件的自动化接口完成绘图与编辑：Python（pyautocad / pywin32）、AutoLISP、SendCommand / SCR 脚本驱动 AutoCAD / 中望 / 浩辰，覆盖图元绘制、编辑、图层、标注、块与属性、选择集、三维建模、批量处理、文件转换与出图；含 COM 忙等重试、文档生命周期、选择集纪律、审计验证与国产 CAD 兼容要点。

| Field | Value |
|---|---|
| Origin | Vendor 自 [delancy827/cad-skills](https://github.com/delancy827/cad-skills)（MIT，上游技能 `cad-automation`，v1.2.0） |
| Ingested | 2026-11-30 |
| Runtime source | A 档纯文档技能，技能目录内不含独立 CLI / 运行时包。宿主 CAD（AutoCAD / 中望 / 浩辰）为 E 档外部前提；`pyautocad`、`pywin32`（pywin32 仅 Windows）为外部 Python 依赖，按需安装不入库；无宿主 CAD 时可走 ezdxf 离线生成 DXF 作为 fallback（见 omnicad-2d-drafting） |
| Local modifications | frontmatter 本地规范化（去 `category`/`version`/`author`，补 `license` 与 `metadata.repository`）；剥离 SolidWorks 移植对照括注与 SW API 称谓；脱敏本机安装路径、注册表键、个人用户名 / 地名 / 课程路径；案例目录由中文 `脚本/出图/报告/` 改为英文 `examples/bearing-seat/`（脚本 / `output/` / `report.md`）；正文版本变更记录保留作上游溯源 2026-12-11 按功能侧重二次改名 `cad-automation` → `host-cad-automation`；|

## 触发条件

- 用户要驱动已安装的 CAD 软件批量绘图、重复编辑、出图，或排查 COM / AutoLISP / SendCommand 自动化报错。
- 需要在宿主 CAD 内完成图元、图层、标注、块属性、选择集、三维或批量文件处理，并做实体数 / 图层 / 视觉审计。
- 不用于无宿主 CAD 的离线 DXF 生成（那是 omnicad-2d-drafting 的范畴），也不用于 3D 参数化建模内核路线（见 build123d-3d-modeling）。

## 配套案例

`examples/bearing-seat/` 为轴承座零件图全流程实战案例：探针 `probe.py`、主绘图 `bearing_drawing.py`、关窗纪律 `close_acad.py`、校验渲染图 `output/bearing-seat.png`，以及脱敏后的实测报告 `report.md`。脚本运行产物（`.dwg` / `.pdf`）在 `output/` 生成，不随仓库归档。
