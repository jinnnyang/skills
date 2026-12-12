# pptx

Create, edit, and analyze PowerPoint decks (.pptx/.potx): unpack-edit-repack,
slide duplication/reordering, template filling, validation.

## When to use

- Any .pptx/.potx involvement: creating decks, reading or extracting content, editing slides, duplicating/reordering, filling templates, layouts, speaker notes, or comments. Trigger on mentions of "deck", "slides", "presentation", or a .pptx/.potx filename.

| Field | Value |
|---|---|
| Origin | Original work (SKILL.md, scripts, validators) |
| License | Apache-2.0 (see `LICENSE.txt`) |
| Notable third-party content | `scripts/office/schemas/` — verbatim ECMA-376 / W3C standard XSDs; `mc.xsd` from docx4j (Apache-2.0). Notices in `scripts/office/schemas/SCHEMAS-LICENSE.md` |
| Reference material | Anthropic's `document-skills/pptx` was reviewed for domain context only (source-available, not redistributable, no content included). Local copy: `Documents/anthropics-skills/reference/document-skills` |
| Style guides (2026-12-12) | `references/style/government-and-party.md`、`references/style/business-deck.md` 迁自豆包内置 ppt 技能 `references/style/`（ByteDance，未附许可，仅个人内部使用）；风格语言与工具无关，适用于本地 pptx 生成时的风格与结构参考。另四份（学术/品牌/金融/教学）留在豆包侧，需要再迁 |

## For developers

- Same architecture as `documents/docx`: unpack → edit XML → `validate.py` → repack.
- Do not copy from the Anthropic reference copies; extend per the
  `ooxml-skill-authoring` skill's license gates.

