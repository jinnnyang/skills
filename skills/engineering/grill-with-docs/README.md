# grill-with-docs

拷问式访谈 + 文档沉淀：在 grilling 基础上把谈定的领域语言写进 `GLOSSARY.md`、重大决策写成 ADR，跨 session 复用。主流程 idea-to-ship 的起点。

## 触发条件

- 同 grilling 的场景，且希望拷问过程中同步产出 ADR 与词汇表；薄封装，转发 grilling + domain-modeling。

## 依赖

- 运行时调用 `grilling` 与 `domain-modeling`（均在本仓库 `skills/engineering/`），三者必须同时安装。

| Field | Value |
|---|---|
| Origin | Vendored from [mattpocock/skills](https://github.com/mattpocock/skills) v1.3.1 (`engineering/grill-with-docs`) |
| Author / License | Matt Pocock / MIT（LICENSE 随目录保留） |
| Vendored scope | SKILL.md 原样拷贝；剔除 `agents/openai.yaml`（Codex UI 元数据） |
| Local modifications | none |
