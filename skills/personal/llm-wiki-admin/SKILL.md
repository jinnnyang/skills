---
name: llm-wiki-admin
description: "Manage and query the LLM Wiki service and its math-reference project: inspect the ingest queue, retry failed or stuck tasks, rescan sources, resolve Review items, embed or write wiki pages, audit source slugs, run container health/log/restart/backup operations, and read/search/chat with the wiki. Self-contained; use when the user asks to import, rescan, retry, curate, repair, operate, or query the wiki."
---

# LLM Wiki Admin

Administrative operations for the LLM Wiki service, plus read/search/chat helpers. This skill is self-contained: it does not require the separate `llm-wiki` skill.

## Setup

- Container: `llm-wiki` (Docker Compose project `~/Docker/llm-wiki`).
- Project: `math-reference`, UUID `e21b1724-01c4-4331-9523-d57dc4fa9e51`.
- Data: `~/Docker/llm-wiki/data/wiki/math-reference`.
- Queue: `.llm-wiki/ingest-queue.json`; Review state: `.llm-wiki/review.json`.
- Token: `LLM_WIKI_API_TOKEN` in `~/Docker/llm-wiki/.env` (0600). Never print or commit it.
- CLI: `~/.local/bin/llm-wiki-admin` (this skill); the script can also be run directly with `python3`.
- Self-contained: `scripts/llm_wiki.py` is a bundled copy of the HTTP/auth/project client. No sibling `llm-wiki` skill is required.
- Connection config: `~/.config/llm-wiki/config.json` (0600), profiles `local`, `tailnet`, `nginx`, `remote`; run `llm-wiki profiles` to see the effective base URL and token source before switching. Use `llm-wiki-admin --profile remote ...` for API commands; `queue`, `retry-failed`, and `ops` always operate on the local Docker instance.
- Config example: `config.example.json` in this skill directory; copy to `~/.config/llm-wiki/config.json`, `chmod 600`, and fill the token source. The `nginx` profile uses `http://llm-wiki.jinyangmac-mini.hs.local`.


## Other platforms and agents

- The CLI is plain Python and does not import prime-agent. Any agent that can read this skill and run a shell command can use it.
- Copy the whole skill directory; run `python3 scripts/llm_wiki_admin.py ...`. The POSIX `~/.local/bin/llm-wiki-admin` wrapper is optional. On Windows use `scripts\llm-wiki-admin.cmd` (it prefers prime-agent's `kernel-venv` Python, then `python`); set `LLM_WIKI_PYTHON` to override the interpreter.
- API commands work on macOS, Linux, and Windows. On Windows, set `PYTHONUTF8=1` if the console mangles Chinese output; the JSON is UTF-8.
- If the other agent only supports MCP, this CLI is not an MCP server. Call the HTTP API directly, or wrap the CLI in a small MCP tool.
- Local-only commands still need Docker/Compose and the Mac mini's data paths.

## Portability

- **Self-contained:** `scripts/llm_wiki.py` is bundled; no sibling skill is needed. The client uses only the Python standard library (Python 3.9+). The `llm-wiki` skill is now only a compatibility alias: its CLI and `import llm_wiki` load this implementation.
- **API commands** work from any machine that can reach the API and has a config/token: `status`, `projects`, `profiles`, `config`, `files`, `read`, `search`, `chat`, `graph`, `rescan`, `reviews`, `page`, `ops health`.
- **Local-only commands** need the Mac mini's Docker instance and data: `queue`, `queue reset-processing`, `retry-failed`, `ops logs`, `ops restart`, `ops backup`, `slug audit`.
- Local paths can be overridden with environment variables:
  `LLM_WIKI_ROOT`, `LLM_WIKI_PROJECT`, `LLM_WIKI_PROJECT_ROOT`, `LLM_WIKI_STATE_DIR`, `LLM_WIKI_QUEUE`, `LLM_WIKI_REVIEW`, `LLM_WIKI_APP_STATE`, `LLM_WIKI_COMPOSE_DIR`, `LLM_WIKI_CONTAINER`, `LLM_WIKI_BACKUP_DIR`.
- On another host, run `python3 <skill>/scripts/llm_wiki_admin.py ...` or create a small wrapper; Docker is only needed for local-only commands.

## When to use

Use when the user says things like:

- “把这个目录导入 wiki / 加几篇文档 / 重新扫描来源”
- “队列怎么不动了 / 有多少失败 / 重试失败的”
- “处理一下 review / 这些概念页建议怎么办”
- “把这篇页面写进 wiki / 重新 embed”
- “看一下日志 / 重启 wiki / 备份一下”
- “source 文件名太乱，审计一下 slug”

Read/search/chat are available here too (`status`, `search`, `read`, `chat`, `files`, `graph`), so this skill can be the only wiki skill installed.

## 导入原始资料（标准流程）

先决定“进哪个 wiki”，再进 raw；**不要手写 wiki 页面**。app 自带 ingest：生成来源页、实体页、更新 index/log/overview 都由它做。

1. **提取材料信息**：标题、3–8 个关键词、一句话用途、来源类型（视频/图文/文档）、作者与链接。
2. **匹配已有 wiki**：
   - `llm-wiki-admin projects` 列出所有库；
   - 在候选库里 `llm-wiki-admin --project <name> files --root wiki` 或 `search "<关键词>"`，确认是否已有同主题覆盖。
3. **匹配上：先看 raw 的组织方式，再放文件**
   - `find <项目>/raw -maxdepth 2 -type d`，再抽 1–2 个已有文件看命名、目录层级和元数据头。
   - 已有 raw 按主题分目录就进对应主题目录；按来源分目录就进对应来源目录；本来就是扁平 `raw/sources/<type>-<id>.md` 就保持扁平。**不要为几条新材料另起一套结构。**
   - 附件/图片/规范等放进该项目已有的 `raw/assets`、`raw/standards` 等对应位置，不要新造目录。
   - 放好后 `llm-wiki-admin --project <name> rescan --yes`，确认入队。
   - `llm-wiki-admin --project <name> rescan --yes`，再用 `queue` / `.llm-wiki/file-snapshot.json` 确认已入队。
   - 生成结果由 app 负责；agent 不写 `wiki/sources/*`、`wiki/entities/*`、`wiki/concepts/*`。
4. **匹配不上：停下来问用户**——“新建一个 wiki”还是“放弃导入”。不要塞进近似但不相关的库，也不要手写页面代替 ingest。

排障提示：

- `queue` 默认读 `math-reference` 的队列；查看别的项目要用 `LLM_WIKI_PROJECT_ROOT=~/Docker/llm-wiki/data/wiki/<项目> llm-wiki-admin queue`。
- 如果目标项目的 ingest 队列被另一个项目的大批量任务占住，如实报告并问用户是否切换/等待，不要绕过 ingest 手写。
- 已经在别的库里手写过的内容，先问用户是否保留；不要自行删除。

## Create a new wiki project (local Docker)

The HTTP API has no create-project endpoint. On the local Docker host:

1. Scaffold the directory: `data/wiki/<name>/` with `raw/sources`, `raw/assets`,
   `wiki/{entities,concepts,sources,queries,comparisons,synthesis}`, `.llm-wiki/`.
   Write `schema.md`, `purpose.md`, `wiki/{index,log,overview}.md`, and
   `.llm-wiki/project.json` (`{"id":"<uuid>","createdAt":<ms>}`).
2. Minimal state files: `ingest-queue.json` = `[]`, `review.json` = `[]`,
   `ingest-cache.json` = `{"entries":{}}`, `file-change-queue.json` =
   `{"version":1,"tasks":[]}` (an array here causes HTTP 500), `file-snapshot.json` =
   `{"version":1,"files":{}}`.
3. Set `WIKI_PROJECT=<name>` in `~/Docker/llm-wiki/.env`; the entrypoint rewrites
   `lastProject` on every start, so editing `app-state.json` alone does not switch projects.
4. `docker compose up -d` (recreates the container); verify with
   `llm-wiki-admin projects` and `--project <name> status`.
5. Add a `sourceWatchConfig` entry if the project needs auto-ingest; otherwise call
   `--project <name> rescan --yes` explicitly.

Switching `WIKI_PROJECT` pauses the other projects' ingest queues.

## Safety invariants

1. **Read-only by default.** Mutations require an explicit user request and `--yes` where the CLI asks for it.
2. **Back up before bulk edits.** Queue retry and review operations create a `.bak-<timestamp>` next to the state file.
3. **Never delete `raw/sources` or `wiki/` content** without a separate, explicit instruction and a backup.
4. **Queue is app state.** Editing it while the app runs can be overwritten. Prefer `retry-failed --restart` / `queue reset-processing --restart`, or pause the queue in the UI first.
5. **Review resolve is mark-only.** The API marks an item resolved; it does **not** create a concept page. Page creation still happens in the desktop UI.
6. **Page writes stay under `wiki/`.** The CLI rejects other paths; `--allow-overwrite` must be explicit.
7. **One project at a time.** These admin commands target `math-reference` unless `--project` is given. `queue`, `retry-failed` and `slug audit` now resolve `--project` to that project's local state; `queue` prints the path it read.
8. **Permissions are server-side.** The CLI does not enforce a read-only public profile and has no `--allow-public-write` switch. The API token and server-side policy must limit what a remote client can do; `--yes` is only a confirmation guard.

## Decision flow

| User request | Action |
|---|---|
| Add documents / import a folder | Copy into `raw/sources/` preserving structure, then `llm-wiki-admin rescan --yes`; verify queue. See `references/ingest.md`. |
| “Queue is stuck / how many failed?” | `llm-wiki-admin queue`; inspect `failed`; see `references/ingest.md`. |
| Stuck `processing` tasks | `llm-wiki-admin --project <name> queue reset-processing --dry-run`, then `--yes --restart`. |
| Retry failures | `llm-wiki-admin retry-failed --limit N --dry-run`, then `--yes --restart`. |
| Review items / concept pages | `llm-wiki-admin reviews list`; resolve only after the user decides. See `references/reviews.md`. |
| Write or embed a page | `llm-wiki-admin page write/embed`. See `references/pages.md`. |
| Logs / restart / backup | `llm-wiki-admin ops ...`. See `references/ops.md`. |
| Ugly source slugs | `llm-wiki-admin slug audit`; report candidates, do not rename without approval. |

## Common commands

Launcher paths differ by host: on macOS/Linux use `llm-wiki-admin` (or `python3 <skill>/scripts/llm_wiki_admin.py`); on Windows use `<skill>\scripts\llm-wiki-admin.cmd`. Check `llm-wiki-admin config` and `llm-wiki-admin profiles` to confirm the active config and profile.

```bash
# read / search / chat
llm-wiki-admin status
llm-wiki-admin config
llm-wiki-admin search "费马小定理" --top-k 5
llm-wiki-admin read wiki/sources/fermat-little-theorem.md
llm-wiki-admin chat "费马小定理和欧拉定理是什么关系？"

# queue health
llm-wiki-admin queue
llm-wiki-admin queue --json

# retry failed tasks (dry-run first)
llm-wiki-admin retry-failed --limit 10 --dry-run
llm-wiki-admin retry-failed --limit 10 --yes --restart

# source rescan after copying files
llm-wiki-admin rescan --yes

# review items
llm-wiki-admin reviews list --status unresolved --limit 20
llm-wiki-admin reviews resolve <id...> --action "Marked resolved; page created in UI"

# pages
llm-wiki-admin page embed wiki/concepts/example.md --yes
llm-wiki-admin page write wiki/concepts/example.md --file /tmp/example.md --yes

# ops
llm-wiki-admin ops health
llm-wiki-admin ops logs --tail 100
llm-wiki-admin ops restart --yes
llm-wiki-admin ops backup

# slug audit
llm-wiki-admin slug audit --limit 50
```

All commands accept `--project <uuid|path|name|current>`; the default is `math-reference`.

## Public/token access

The `remote` profile is for a token-protected public endpoint. Do not expose the API over plain HTTP on the public internet. Read `references/public-access.md` before enabling Funnel, Cloudflare Tunnel, or a VPS reverse proxy. Keep noVNC tailnet-only; never funnel the full desktop.

## References

- `references/ingest.md` — queue schema, failure classes, retry and rescan procedure.
- `references/public-access.md` — local vs tailnet vs public, Funnel/Cloudflare options, token and path-restriction guidance.
- `references/reviews.md` — Review state, concept-page workflow, bulk-resolve caveats.
- `references/pages.md` — page write/embed contracts, slug rules, embedding.
- `references/ops.md` — Docker Compose, logs, restart, backup, MCP/noVNC/tailnet.
