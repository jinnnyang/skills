# setup-pre-commit

Set up Husky pre-commit hooks with lint-staged (Prettier), type checking, and tests in the current repo. Use when user wants to add pre-commit hooks, set up Husky, configure lint-staged, or add commit-time formatting/typechecking/testing.

| Field | Value |
|---|---|
| Origin | Vendored from [mattpocock/skills](https://github.com/mattpocock/skills) v1.3.2（`misc/setup-pre-commit`），与上游逐字节一致 |
| Author / License | Matt Pocock / MIT |
| Local modifications | 剔除 `agents/openai.yaml` |

## 触发条件

- 用户想在当前仓库配置 Husky pre-commit hooks（lint-staged/Prettier、类型检查、tests）。
- 用户提到 pre-commit、提交时格式化/类型检查/测试。
