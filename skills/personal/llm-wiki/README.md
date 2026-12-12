# llm-wiki

查询和使用本机 LLM Wiki（`math-reference` 项目）：搜索、读页、向 wiki 自带 RAG agent 提问、看图谱和 Review。只读；维护操作走 `llm-wiki-admin`。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-12），配套本机 Docker 服务 `llm-wiki`（`jinnnyang/llm-wiki` fork，当前 v0.6.13）；无独立上游技能仓库。原目录与安装副本：`~/.prime/agent/skills/llm-wiki`。仓库副本与安装副本需手工同步。

## 触发

当用户问数学 wiki 里的概念、需要带引用的解释，或另一个 agent 需要通过 HTTP API / 内置 MCP server 访问这个知识库时使用。不用于导入、重试队列、修页面等维护操作。

## 快速开始

```bash
llm-wiki status
llm-wiki search "费马小定理" --top-k 5
llm-wiki read wiki/sources/fermat-little-theorem.md
llm-wiki chat "费马小定理和欧拉定理是什么关系？"
llm-wiki graph --q 数论
llm-wiki reviews --limit 20
```

Python 侧：

```python
import sys; sys.path.insert(0, "<SKILL PATH>")
import llm_wiki
hits = llm_wiki.search("费马小定理", top_k=5)
page = llm_wiki.read("wiki/sources/fermat-little-theorem.md")
answer = llm_wiki.chat("费马小定理的证明思路是什么？")
```

## 文件

```
SKILL.md
llm_wiki.py       # 共享 HTTP/auth/project 客户端，也被 llm-wiki-admin 复用
```

外部依赖（不入库）：`~/.local/bin/llm-wiki` 只读 CLI、`~/.local/bin/llm-wiki-mcp` MCP 包装器、`~/.config/llm-wiki/config.json`（0600）连接 profile。

## 连接 profile

客户端按顺序读取 `~/.config/llm-wiki/config.json` 的 `local` / `tailnet` / `nginx` / `remote`；也可用 `LLM_WIKI_PROFILE` 选择。token 优先级：profile 的 `token` → `token_file` → `token_env`；`LLM_WIKI_API_TOKEN` 只作为 local 便利。remote profile 必须自带 token 并走 `https://`。

## 限制

- **只读**：写入、embed、rescan、队列和 Review 处理都在 `llm-wiki-admin`。
- **不打印 token**：token 在 `~/Docker/llm-wiki/.env`（0600），不写进命令输出或提交。
- **ingest 是串行的**：大队列可能跑几天；`llm-wiki status` 只看健康，不看队列进度。
- **概念页要人工确认**：ingest 只写 source/entity 页，概念页是 Review 建议，不自动创建。
- **MCP 需要 app 里开启**：Settings → API + MCP → Enable MCP access；容器重启后若报 disabled，重新开启。
- **示例项目绑定本机**：默认项目 UUID `e21b1724-01c4-4331-9523-d57dc4fa9e51`，换机器要改 profile 和 project。

## 验证

`llm-wiki status` 返回服务健康与当前项目；`search`、`read`、`chat` 在 math-reference 上实测可用。MCP 工具需在客户端配置 `llm-wiki-mcp` 后验证。
