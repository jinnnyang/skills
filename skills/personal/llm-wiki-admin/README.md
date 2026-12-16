# llm-wiki-admin

LLM Wiki 服务的维护与查询技能：看 ingest 队列、重试失败任务、重扫来源、处理 Review、写/embed 页面、审计 slug、看容器日志、重启与备份；也提供 status/search/read/chat/files/graph。自包含，不依赖 `llm-wiki` 技能。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-12），配套本机 Docker Compose 项目 `~/Docker/llm-wiki`（`jinnnyang/llm-wiki` fork，当前 v0.6.13）；无独立上游技能仓库。原目录与安装副本：`~/.prime/agent/skills/llm-wiki-admin`。仓库副本与安装副本需手工同步。

## 触发

当用户明确要求导入/重扫 wiki、查看或重试 ingest 队列、处理 Review、写入或重新 embed 页面、审计 source slug、看日志、重启或备份服务时使用。不用于普通搜索、读页或问答。

## 快速开始

```bash
llm-wiki-admin queue
llm-wiki-admin retry-failed --limit 10 --dry-run
llm-wiki-admin retry-failed --limit 10 --yes --restart
llm-wiki-admin queue reset-processing --dry-run
llm-wiki-admin --project <name> queue reset-processing --yes --restart
llm-wiki-admin rescan --yes
llm-wiki-admin reviews list --status unresolved --limit 20
llm-wiki-admin page embed wiki/concepts/example.md --yes
llm-wiki-admin ops health
llm-wiki-admin ops logs --tail 100
llm-wiki-admin ops backup
llm-wiki-admin slug audit --limit 50
```

所有命令接受 `--project <uuid|path|name|current>`，默认 `math-reference`。

## 文件

```
SKILL.md
scripts/llm_wiki_admin.py   # CLI 实现
scripts/llm_wiki.py         # bundled HTTP/auth/project 客户端
config.example.json         # profile 示例
references/                 # ingest / reviews / pages / ops / public-access
```

自包含：`scripts/llm_wiki.py` 是打包的 HTTP/auth/project 客户端，无需 `llm-wiki` 技能。外部入口 `~/.local/bin/llm-wiki-admin`；也可直接 `python3 scripts/llm_wiki_admin.py`。

## 其他平台 / 其他 Agent

- CLI 是纯 Python，不 import prime-agent；任何能读 SKILL.md 并执行 shell 的 agent 都能用。
- 复制整个技能目录，直接运行 `python3 scripts/llm_wiki_admin.py ...`。`~/.local/bin/llm-wiki-admin` 是 POSIX 可选包装；Windows 用 `scripts\llm-wiki-admin.cmd`（优先 prime-agent 的 `kernel-venv` Python，再回退 `python`），可用 `LLM_WIKI_PYTHON` 指定解释器。
- API 命令在 macOS/Linux/Windows 都可用；Windows 控制台中文乱码时设 `PYTHONUTF8=1`，JSON 本身是 UTF-8。
- 只支持 MCP 的 agent 不能直接把这个 CLI 当 MCP 工具；直接调 HTTP API，或把 CLI 包成一个小 MCP server。
- 本地命令仍需要 Docker/Compose 和 Mac mini 的数据路径。

## 可移植性

- 自包含，仅用 Python 标准库；Python 3.9+。
- API 命令可在任何能访问 API 的机器上运行：`status/projects/profiles/files/read/search/chat/graph/rescan/reviews/page/ops health`。
- 本地命令需要 Mac mini 的 Docker 与数据：`queue/retry-failed/queue reset-processing/ops logs/ops restart/ops backup/slug audit`。
- 本地路径可用环境变量覆盖：`LLM_WIKI_ROOT`、`LLM_WIKI_PROJECT`、`LLM_WIKI_PROJECT_ROOT`、`LLM_WIKI_STATE_DIR`、`LLM_WIKI_QUEUE`、`LLM_WIKI_REVIEW`、`LLM_WIKI_APP_STATE`、`LLM_WIKI_COMPOSE_DIR`、`LLM_WIKI_CONTAINER`、`LLM_WIKI_BACKUP_DIR`。
- 其他主机直接运行 `python3 <skill>/scripts/llm_wiki_admin.py ...`；Docker 只在本地命令需要。

## 限制

- **默认只读**：修改操作需要用户明确要求；CLI 要求 `--yes` 时才执行。
- **先备份再批量改**：retry 和 Review 操作会在状态文件旁写 `.bak-<timestamp>`。
- **不删内容**：未经单独、明确指令和备份，不删除 `raw/sources` 或 `wiki/`。
- **队列是 app 状态**：app 运行时直接编辑会被覆盖；优先 `retry-failed --restart` / `queue reset-processing --restart`，或先在 UI 暂停。
- **Review resolve 只标记**：API 只把条目标为已解决，不创建概念页；页面创建仍在桌面 UI。
- **页面写入限制在 `wiki/`**：CLI 拒绝其他路径；覆盖必须显式 `--allow-overwrite`。
- **权限由服务端管理**：CLI 不再按 profile 强制只读，也没有 `--allow-public-write`；token/服务端策略负责限制写操作。`--yes` 只是确认，不是授权。
- **token 不入输出**：token 在 `~/Docker/llm-wiki/.env`（0600）。

## 验证

`llm-wiki-admin queue` / `ops health` 可用；`retry-failed --dry-run` 只打印计划。写入类命令未在仓库侧自动化测试。
