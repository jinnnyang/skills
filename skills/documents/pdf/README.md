# pdf

处理所有 PDF 任务：读取、创建、编辑、转换、内容提取、页面处理、表单填写和扫描件解析。上游豆包内置技能（SKILL.md v21），纯本地 Python 实现，平台无关。

| Field | Value |
|---|---|
| Origin | Vendored from Doubao desktop agent workspace skills（`...\.doubao\agent_mode\workspace\.skills\pdf`，SKILL.md v21）；SKILL.md 无平台耦合，原样收编 |
| Author / License | ByteDance Doubao team / 未附许可声明；经确认仅个人内部使用，不用于商业用途，不对外分发 |
| Vendored date | 2026-11-28（v20）；2026-12-12 同步上游 v21 |
| Local modifications | 保留本地增强：editing.md（v21 上游把编辑规则并入 SKILL.md「Edit Existing PDF Text」，本文件保留为扩展速查）、scripts/analyze_pdf_layout.py、scripts/locate_pdf_figures.py；v21 新增字体子集化防体积膨胀、insert_htmlbox/redaction 中文替换、ReportLab CJK 字体规则 |
| Fills | `documents/` 的 PDF 空缺（原计划自研替代 anthropic 非再分发版，改以本技能落地） |

## 触发条件

- 用户提供、提及或要求生成 PDF：读取、创建、编辑、转换、提取、页面处理、表单填写、扫描件解析。
- 编辑优先改原 PDF 副本；依赖安装用 `python -m pip install -r requirements.txt`。
