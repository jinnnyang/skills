# codebase-design

深模块设计的共享词汇表：module / interface / depth / seam / adapter / leverage / locality，及删除测试、「接口即测试面」「一个 adapter = 假想 seam，两个 = 真 seam」等原则。DEEPENING.md 与 DESIGN-IT-TWICE.md 为进阶参考。

## 触发条件

- 用户想设计或改进模块接口、寻找「深模块」机会、决定 seam 位置、让代码更可测试或对 AI 更可导航。
- 其他技能需要 deep-module 词汇时。

## 依赖

- 无外部依赖。上游 improve-codebase-architecture（未收编）会调用它取词汇；TDD 流程也可参考。

| Field | Value |
|---|---|
| Origin | Vendored from [mattpocock/skills](https://github.com/mattpocock/skills) v1.3.1 (`engineering/codebase-design`)；v1.3.2 同步于 2026-11-28（sub-agent fresh context window 修正 #1341） |
| Author / License | Matt Pocock / MIT（LICENSE 随目录保留） |
| Vendored scope | SKILL.md、DEEPENING.md、DESIGN-IT-TWICE.md 原样拷贝；剔除 `agents/openai.yaml`（Codex UI 元数据） |
| Local modifications | none |
