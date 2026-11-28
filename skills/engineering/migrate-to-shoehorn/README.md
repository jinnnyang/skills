# migrate-to-shoehorn

Migrate test files from `as` type assertions to @total-typescript/shoehorn. Use when user mentions shoehorn, wants to replace `as` in tests, or needs partial test data.

| Field | Value |
|---|---|
| Origin | Vendored from [mattpocock/skills](https://github.com/mattpocock/skills) v1.3.2（`misc/migrate-to-shoehorn`），与上游逐字节一致 |
| Author / License | Matt Pocock / MIT |
| Local modifications | 剔除 `agents/openai.yaml` |

## 触发条件

- 用户想把测试文件里的 `as` 类型断言迁移到 @total-typescript/shoehorn。
- 用户提到 shoehorn，或需要部分测试数据。
