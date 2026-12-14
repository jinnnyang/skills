---
name: llm-wiki
description: 已并入 llm-wiki-admin。查询、导入和维护 LLM Wiki 都使用 llm-wiki-admin。
---

# llm-wiki（已并入 llm-wiki-admin）

本技能只保留兼容入口，命令和实现都在 `llm-wiki-admin`。

- 查询：`llm-wiki-admin status | projects | profiles | config | files | read | search | chat | graph | reviews`
- 写入、导入、队列、运维：见 `llm-wiki-admin` 的 `SKILL.md` 和 `references/ingest.md`
- `llm-wiki` CLI 仍然可用，内部转发到 admin
- Python 写 `import llm_wiki` 仍然可用，加载的是 admin 的客户端实现

不要在这里新增命令；改 `llm-wiki-admin`。
