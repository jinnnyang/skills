---
name: llm-wiki-admin
description: "Manage the local LLM Wiki service and its math-reference project: inspect the ingest queue, retry failed or stuck tasks, rescan sources, resolve Review items, embed or write wiki pages, audit source slugs, and run container health/log/restart/backup operations. Use only when the user explicitly asks to import, rescan, retry, curate, repair, or operate the wiki — not for ordinary wiki search, reading, or Q&A (use the llm-wiki skill for that)."
---

# LLM Wiki Admin

Administrative operations for the local LLM Wiki service on this machine. This skill is for **explicit maintenance requests**; ordinary search/read/chat belongs to the `llm-wiki` skill.

## Setup

- Container: `llm-wiki` (Docker Compose project `~/Docker/llm-wiki`).
- Project: `math-reference`, UUID `e21b1724-01c4-4331-9523-d57dc4fa9e51`.
- Data: `~/Docker/llm-wiki/data/wiki/math-reference`.
- Queue: `.llm-wiki/ingest-queue.json`; Review state: `.llm-wiki/review.json`.
- Token: `LLM_WIKI_API_TOKEN` in `~/Docker/llm-wiki/.env` (0600). Never print or commit it.
- CLI: `~/.local/bin/llm-wiki-admin` (this skill); read-only CLI: `~/.local/bin/llm-wiki`.
- Dependency: the `llm-wiki` skill's `llm_wiki.py` supplies the shared HTTP/auth/project client. Keep both skills installed side by side (`<skills root>/llm-wiki/llm_wiki.py`).
- Connection config: `~/.config/llm-wiki/config.json` (0600), profiles `local`, `tailnet`, `nginx`, `remote`; run `llm-wiki profiles` to see the effective base URL and token source before switching. Use `llm-wiki-admin --profile remote ...` for API commands; `queue`, `retry-failed`, and `ops` always operate on the local Docker instance.

## When to use

Use when the user says things like:

- “把这个目录导入 wiki / 加几篇文档 / 重新扫描来源”
- “队列怎么不动了 / 有多少失败 / 重试失败的”
- “处理一下 review / 这些概念页建议怎么办”
- “把这篇页面写进 wiki / 重新 embed”
- “看一下日志 / 重启 wiki / 备份一下”
- “source 文件名太乱，审计一下 slug”

Do **not** use for ordinary questions (“wiki 里费马小定理怎么说”), searches, reading pages, or chat. Use `llm-wiki` for those.

## Safety invariants

1. **Read-only by default.** Mutations require an explicit user request and `--yes` where the CLI asks for it.
2. **Back up before bulk edits.** Queue retry and review operations create a `.bak-<timestamp>` next to the state file.
3. **Never delete `raw/sources` or `wiki/` content** without a separate, explicit instruction and a backup.
4. **Queue is app state.** Editing it while the app runs can be overwritten. Prefer `retry-failed --restart` or pause the queue in the UI first.
5. **Review resolve is mark-only.** The API marks an item resolved; it does **not** create a concept page. Page creation still happens in the desktop UI.
6. **Page writes stay under `wiki/`.** The CLI rejects other paths; `--allow-overwrite` must be explicit.
7. **One project at a time.** These admin commands target `math-reference` unless `--project` is given; queue paths are only for `math-reference`.
8. **Public profiles are read-only.** With `--profile remote` (a non-private endpoint), `rescan`, `reviews resolve`, `page write`, and `page embed` are refused unless `--allow-public-write` is passed before the subcommand. Do not pass it for ordinary work.

## Decision flow

| User request | Action |
|---|---|
| Add documents / import a folder | Copy into `raw/sources/` preserving structure, then `llm-wiki-admin rescan --yes`; verify queue. See `references/ingest.md`. |
| “Queue is stuck / how many failed?” | `llm-wiki-admin queue`; inspect `failed`; see `references/ingest.md`. |
| Retry failures | `llm-wiki-admin retry-failed --limit N --dry-run`, then `--yes --restart`. |
| Review items / concept pages | `llm-wiki-admin reviews list`; resolve only after the user decides. See `references/reviews.md`. |
| Write or embed a page | `llm-wiki-admin page write/embed`. See `references/pages.md`. |
| Logs / restart / backup | `llm-wiki-admin ops ...`. See `references/ops.md`. |
| Ugly source slugs | `llm-wiki-admin slug audit`; report candidates, do not rename without approval. |

## Common commands

```bash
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
