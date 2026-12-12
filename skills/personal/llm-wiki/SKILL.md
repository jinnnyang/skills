---
name: llm-wiki
description: Query and use the LLM Wiki (math-reference) from an agent or shell over a local, tailnet, or token-protected remote profile — search the wiki, read pages, ask its RAG agent, inspect the graph, list reviews. Use when the user asks about the math wiki, wants a concept explained with citations from it, or wants another agent to access the knowledge base over its HTTP API or built-in MCP server.
---

# LLM Wiki

The wiki is a Docker service named `llm-wiki` on this machine. It runs the LLM Wiki desktop app headlessly and serves an HTTP API on `127.0.0.1:19828`. The active project is `math-reference` (`e21b1724-01c4-4331-9523-d57dc4fa9e51`).

## Fast path: CLI

Use the wrapper from any shell or from `bash()` in the Python kernel:

```bash
llm-wiki status
llm-wiki search "费马小定理" --top-k 5
llm-wiki read wiki/sources/fermat-little-theorem.md
llm-wiki chat "费马小定理和欧拉定理是什么关系？"
llm-wiki files --root wiki
llm-wiki graph --q 数论
llm-wiki reviews --limit 20
```

`search` and `chat` return JSON with `--json`; without it they print a compact human-readable view. `chat` uses the wiki's own agent and returns an answer plus references; it can take up to a few minutes on a cold model.

## Connection profiles

The client reads `~/.config/llm-wiki/config.json` (mode 0600). It ships with four profiles:

| Profile | Base URL | Use |
|---|---|---|
| `local` | `http://127.0.0.1:19828` | default; Docker loopback |
| `tailnet` | `http://100.96.2.49:19828` | direct tailnet API (bypasses nginx) |
| `nginx` | `http://jinyangmac-mini.hs.local/llm-wiki` | nginx reverse proxy on the Mac mini, tailnet |
| `remote` | `https://...` | token-protected public endpoint (fill in) |

```bash
llm-wiki profiles
llm-wiki --profile tailnet status
llm-wiki --profile remote search "费马小定理"
```

Profile selection can also come from `LLM_WIKI_PROFILE`. `LLM_WIKI_API_BASE_URL` overrides the base URL for the selected profile. Token precedence is profile `token` → `token_file` → `token_env`; `LLM_WIKI_API_TOKEN` is only a local-profile convenience, and the legacy `.env` token is used only for private endpoints. A remote profile must define its own token and use `https://`; never put a public token in shell history. The `tailnet` profile may fall back to the local `.env` token because it is the same app on this Mac. `--config <path>` selects a different config file.

## Python

```python
import os
import sys
sys.path.insert(0, os.path.expanduser("~/.prime/agent/skills/llm-wiki"))
import llm_wiki

hits = llm_wiki.search("费马小定理", top_k=5)
page = llm_wiki.read("wiki/sources/fermat-little-theorem.md")
answer = llm_wiki.chat("费马小定理的证明思路是什么？")
```

All functions accept `project=`; the default is `math-reference`.

## HTTP API

Base URL: `http://127.0.0.1:19828/api/v1`

Authentication: `X-LLM-Wiki-Token: <token>` or `Authorization: Bearer <token>`. The token comes from the active profile (`token`, `token_file`, or `token_env`). For the `local` profile, `LLM_WIKI_API_TOKEN` and `~/Docker/llm-wiki/.env` are also accepted as local conveniences. `/health` is unauthenticated.

Common routes:

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | liveness, MCP flag |
| GET | `/projects` | known projects and current |
| GET | `/projects/{id}/files?root=wiki&recursive=true` | file tree |
| GET | `/projects/{id}/files/content?path=wiki/index.md` | read a page |
| POST | `/projects/{id}/search` | `{query, topK, includeContent}` |
| POST | `/projects/{id}/chat` | `{message, mode, sessionId?, topK}` |
| GET | `/projects/{id}/graph` | graph nodes/edges |
| GET | `/projects/{id}/reviews` | review suggestions |
| POST | `/projects/{id}/sources/rescan` | rescan source folder |
| POST | `/projects/{id}/pages/write` | write a page (explicit) |
| POST | `/projects/{id}/pages/embed` | re-embed a page |

The app's `{id}` may be a UUID, a project filesystem path, or `current`. Prefer the UUID in scripts so the result does not depend on which project the UI last opened.

## MCP

The upstream repo ships a stdio MCP server that wraps the same API. It is already built at:

```
~/Projects/llm-wiki/mcp-server/dist/src/index.js
```

It requires MCP access enabled in the app (Settings → API + MCP → Enable MCP access) and a token. Use the wrapper so the token stays out of client JSON:

```json
{
  "mcpServers": {
    "llm-wiki": {
      "command": "<HOME>/.local/bin/llm-wiki-mcp"
    }
  }
}
```

Replace `<HOME>` with your home path; some MCP clients do not expand `~`. The wrapper reads `LLM_WIKI_API_TOKEN` from `~/Docker/llm-wiki/.env`, pins `math-reference`, and exits if the token is missing. If MCP tools report “MCP access is disabled” after a container restart, re-enable the app setting.

Tools: `llm_wiki_status`, `llm_wiki_projects`, `llm_wiki_set_project`, `llm_wiki_files`, `llm_wiki_read_file`, `llm_wiki_reviews`, `llm_wiki_search`, `llm_wiki_chat`, `llm_wiki_graph`, `llm_wiki_rescan_sources`, `llm_wiki_embed_page`, `llm_wiki_write_page`.

Call `llm_wiki_set_project` once with `{"project_id":"e21b1724-01c4-4331-9523-d57dc4fa9e51"}` at the start of a session, or pass `project_id` in each call. Otherwise it uses the app's current project.

## Admin operations

For ingest queue operations, source rescan, Review resolution, page writes/embedding, slug audits, logs, restart, or backups, use the **`llm-wiki-admin`** skill (`llm-wiki-admin` CLI). This skill stays read-only.

## Notes

- The app writes source pages and entity pages automatically during ingest. Concept pages appear as suggestions in `review.json`; they are not auto-written.
- Ingest is serial. A large queue can take days; use `llm-wiki status` only for health, not queue progress. Queue state lives at `data/wiki/math-reference/.llm-wiki/ingest-queue.json`.
- Do not print the token or commit it. It stays in `~/Docker/llm-wiki/.env` (mode 0600).
- For a human view, use noVNC: `http://jinyangmac-mini.hs.local:8080/vnc.html?autoconnect=1&resize=scale`.
