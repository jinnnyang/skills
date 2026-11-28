# sheet

表格全场景（本地 Excel/CSV）：创建、读写、分析、计算、财务建模、语义处理、可视化与美化。上游豆包内置技能 v4.2.0 的本地引擎部分，已与豆包/飞书平台完全解耦。

| Field | Value |
|---|---|
| Origin | Vendored from Doubao desktop agent workspace skills（`...\.doubao\agent_mode\workspace\.skills\sheet` v4.2.0） |
| Author / License | ByteDance Doubao team / 未附许可声明；经确认仅个人内部使用，不用于商业用途，不对外分发 |
| Vendored date | 2026-11-28（上游随 Doubao 桌面端更新） |
| Decoupling | 2026-11-28 完成平台解耦：删除飞书表格引擎（lark-cli）与全部 20 份 lark-sheets-* references、10 个 lark_* 脚本、excel_publish.py 上传链路；重写运行环境判定（去 SR/云电脑/Canvas）、引擎选择与交付契约为纯本地；`--publish-state` 上传路径从 excel_apply_edits.py 移除（edit 实测通过）；guide-execution-flow / mode-speed-first / ref-local-compat / ref-windows-compat / 财务与视觉规范同步修订，仅保留「在线表格不支持」提示。保留 7 份通用 references 与 16 个 Excel 引擎脚本。 |
| Sync note | 上游重新同步前先重读其 SKILL.md，对照本表逐项取舍，不可整目录覆盖。 |

## 触发条件

- 用户提供本地表格文件（.xlsx/.xls/.csv）或要求任何表格操作：创建、读写、分析、计算、财务建模、语义处理、可视化、美化。
- 飞书/豆包在线表格不支持——遇到在线链接如实说明，请用户提供本地文件或导出副本。
- openpyxl 必装；LibreOffice 仅本地重算与格式转换需要（缺失时见 ref-local-compat 的降级规则）。
