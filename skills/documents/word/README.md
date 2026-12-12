# word

中文文书写作与 Word 交付：党政公文、机关/国企职场文书、合同与法律文书、专业领域文书、简历的阅读、新建与修改；18 套公文/纪要/简历模板 + 13 份体裁文风指南。上游为豆包内置 word 技能（SKILL.md v62），已与飞书/豆包在线文档（Canvas/云文档/lark-doc）完全解耦。

| Field | Value |
|---|---|
| Origin | Vendored from Doubao desktop agent workspace skills（`...\.doubao\agent_mode\workspace\.skills\word`，SKILL.md v62，2026-12-11 上游状态） |
| Author / License | ByteDance Doubao team / 未附许可声明；经确认仅个人内部使用，不用于商业用途，不对外分发（同 `documents/sheet` 先例） |
| Vendored date | 2026-12-12 |
| Decoupling | 剥离 Canvas 在线文档链路：删除 references/workflows/canvas-doc{,-ooxml,-recovery,-close}.md、references/protocol/ 全部（Canvas Fetch/协议/TOC/CLI/XML）、scripts/canvas_help.py 与 render.py；SKILL.md 改为纯本地路由（删除云电脑/Canvas/token 模式判定与 `<system-reminder>` 依赖，附件模式 vs 代码模式二分），体裁表保留并注明「云文档默认载体一律按 Word 交付」，`interaction.ask`/`present_files` 改为普通本地交付措辞 |
| Kept | assets/templates 18 份 .docx 模板；references/style 13 份体裁指南；workflows 5 份（docx-editing / local-docx-editing / image-to-word / windows-compat / citations）；scripts/doc2docx.py、docx_citations.py；requirements.txt |
| 与 docx 技能的分工 | `documents/docx`（anthropic 路线）管 .docx/.dotx 文件格式手术（unpack-edit-repack、跟踪修订、OOXML 校验）；本技能管中文文书「写什么、怎么排、用什么模板」——按场景路由，格式手术复杂案例可转 docx 技能 |

## 触发条件

- 用户要求撰写党政公文、机关/国企正式文书、合同/法律文书、专业领域文书、简历，或基于模板/附件生成与修改 .docx。
- 图片中的正文/表格/公式转 Word（image-to-word workflow）。
- 不适用：交付 PDF、飞书/豆包在线文档、PPT/表格类产物。
