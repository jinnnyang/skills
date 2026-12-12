# llm-wiki-admin

本机 LLM Wiki 服务的维护技能：看 ingest 队列、重试失败任务、重扫来源、处理 Review、写/embed 页面、审计 slug、看容器日志、重启与备份。普通查询用 `llm-wiki`。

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
references/                 # ingest / reviews / pages / ops / public-access
```

运行依赖同仓库的 `llm-wiki` 技能中的 `llm_wiki.py`（共享 HTTP/auth/project 客户端），两个技能需一起安装。外部入口 `~/.local/bin/llm-wiki-admin`；只读 CLI 是 `~/.local/bin/llm-wiki`。

## 限制

- **默认只读**：修改操作需要用户明确要求；CLI 要求 `--yes` 时才执行。
- **先备份再批量改**：retry 和 Review 操作会在状态文件旁写 `.bak-<timestamp>`。
- **不删内容**：未经单独、明确指令和备份，不删除 `raw/sources` 或 `wiki/`。
- **队列是 app 状态**：app 运行时直接编辑会被覆盖；优先 `retry-failed --restart` 或先在 UI 暂停。
- **Review resolve 只标记**：API 只把条目标为已解决，不创建概念页；页面创建仍在桌面 UI。
- **页面写入限制在 `wiki/`**：CLI 拒绝其他路径；覆盖必须显式 `--allow-overwrite`。
- **remote profile 只读**：对非私有端点，`rescan`、`reviews resolve`、`page write`、`page embed` 默认拒绝，除非在子命令前传 `--allow-public-write`；日常不要传。
- **token 不入输出**：token 在 `~/Docker/llm-wiki/.env`（0600）。

## 验证

`llm-wiki-admin queue` / `ops health` 可用；`retry-failed --dry-run` 只打印计划。写入类命令未在仓库侧自动化测试。
