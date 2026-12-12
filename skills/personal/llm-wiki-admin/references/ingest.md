# Ingest and queue operations

## Layout

```
~/Docker/llm-wiki/
  data/wiki/math-reference/
    raw/sources/                 # copied source documents (preserve structure)
    wiki/sources/                # generated source pages
    wiki/entities/               # generated entity pages
    .llm-wiki/ingest-queue.json  # serial ingest queue
    .llm-wiki/ingest-cache.json  # already-ingested source identities
```

## Queue schema

Each task is roughly:

```json
{
  "id": "ingest-<timestamp>-<index>",
  "projectId": "e21b1724-01c4-4331-9523-d57dc4fa9e51",
  "sourcePath": "raw/sources/shuxueji.com/w/18700.md",
  "folderContext": "",
  "status": "pending",
  "addedAt": 1797000000000,
  "error": null,
  "retryCount": 0
}
```

Statuses: `pending`, `processing`, `failed`. The app processes one task at a time.

## Adding documents

1. Copy files into `raw/sources/`, preserving the upstream directory structure (for example `shuxueji.com/`, `matrix67.com/`, `lidf/`, `mathmodel-datawhale/`).
2. Do not copy a document that is already ingested under a clean slug; remove duplicates or exclude them.
3. Trigger a rescan:

```bash
llm-wiki-admin rescan --yes
```

4. Verify:

```bash
llm-wiki-admin queue
llm-wiki-admin queue --json
```

A rescan enqueues new or changed sources; it does not re-ingest unchanged cached sources. The scan itself can take minutes for thousands of files.

## Common failure classes

| Error | Meaning | Action |
|---|---|---|
| `HTTP 502: Bad Gateway — upstream: ConnectTimeout` | LLM/provider timeout | Retry later; check `ops logs`; provider may be rate-limited |
| `generation reached its output limit` / `15,000 token output limit` | Document too large for one generation | Split the source or accept partial; retry won't fix alone |
| `generation resume produced no valid wiki files` | Second-pass generation failed | Retry once; if repeated, inspect the source |
| Embedding/provider usage limit | Quota or rate limit | Wait for auto-resume or retry after quota resets |

## Retry procedure

```bash
llm-wiki-admin retry-failed --limit 10 --dry-run
llm-wiki-admin retry-failed --limit 10 --yes --restart
```

`--restart` stops the container, re-reads the queue, rewrites it, then starts the container. Without `--restart`, the CLI refuses to edit while the container is running; use the UI Retry button or stop the container first.

## Pause / cancel

The UI queue footer has **Pause** and **Cancel all**. Pausing is safer than editing the queue while the app runs. A provider usage limit also triggers an automatic pause/resume in the app.

## Throughput expectations

Serial ingest measured on this machine: ~4 min for a 1.6 KB stub, ~8–10 min for 4 KB, ~20 min for 11 KB. A queue of thousands is a multi-day/week job. Do not promise completion time; report queue counts and current task.
