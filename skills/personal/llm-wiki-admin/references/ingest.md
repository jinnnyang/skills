# Ingest and queue operations

## Import decision flow (do this first)

1. **Extract**: title, keywords (3–8), one-sentence purpose, media type, author, URL/ID.
2. **Match an existing wiki**:
   - `llm-wiki-admin projects`
   - `llm-wiki-admin --project <name> files --root wiki`
   - `llm-wiki-admin --project <name> search "<keyword>" --top-k 5`
   - Also check `wiki/overview.md` and the topic sections in `wiki/index.md`.
3. **If a wiki matches**:
   - Copy the original material into that project’s `raw/sources/` (keep subdirectory structure).
   - Name it `<video|note|doc>-<id>.md`; keep the metadata header (type, author, category, group, duration, URL) then the body/transcript/images.
   - `llm-wiki-admin --project <name> rescan --yes`
   - Verify: `queue` (see the project-queue caveat below) and `.llm-wiki/file-snapshot.json`.
   - Stop here. The app writes `wiki/sources/*`, entities, index, log, overview.
4. **If no wiki matches**: stop and ask the user — create a new wiki, or abandon the import. Do not force the material into an unrelated wiki and do not hand-write wiki pages.

Rules:

- **Never hand-write `wiki/` pages for a new source.** The ingest pipeline is the source of truth for generated pages, backlinks and index/log updates.
- One source file per item; do not duplicate an already-ingested file under a second slug.
- If another project’s queue is large, report it; don’t bypass ingest.

### Project queue selection

`queue`, `retry-failed` and `slug audit` accept `--project` and resolve it to that project's `.llm-wiki/` state:

```bash
llm-wiki-admin --project home-renovation queue
llm-wiki-admin --project home-renovation retry-failed --dry-run
```

`queue` prints the actual `queuePath` (also present in `--json`), so you can verify which project you are looking at. Environment variables (`LLM_WIKI_PROJECT_ROOT`, `LLM_WIKI_STATE_DIR`, `LLM_WIKI_QUEUE`) still override the derived path.

### What `rescan` reports

- `changedTasks` mixes two kinds of events: new/changed `raw/sources` files (kind `created`/`modified`) and edits to existing `wiki/` pages (kind `created`/`deleted`).
- A new raw file whose slug already has a `wiki/sources/<slug>.md` page may produce **no ingest task**. This is expected: the app treats the source as already represented.
- Empty `changedTasks` means “no changes detected”, not “scan failed”. Confirm with `queue` and `.llm-wiki/file-snapshot.json`.

### Raw source shape (examples)

Video:

```markdown
# <title>

- 类型：视频
- 作者：<author>
- 分类：<category>
- 分组：<group>
- 时长：<minutes> 分钟
- 原链接：https://www.douyin.com/video/<aweme_id>

## 转写

<千问原文 with timestamps>
```

Note:

```markdown
# <title>

- 类型：图文
- 作者：<author>
- 分类：<category>
- 图片：<n> 张
- 原链接：https://www.douyin.com/note/<aweme_id>

## 正文与图片描述

<note.md content, including per-image descriptions>
```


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

## Stuck processing tasks

If `queue` shows tasks stuck in `processing` and the queue file has not changed for several minutes, reset the stuck tasks to `pending`:

```bash
llm-wiki-admin --project <name> queue reset-processing --dry-run
llm-wiki-admin --project <name> queue reset-processing --yes --restart
```

The command backs up the queue, resets every `processing` task to `pending`, and restarts the container. It refuses to edit a running queue without `--restart`. Do not reset repeatedly in a loop; wait a few minutes for the restarted app to pick the tasks up. If the same tasks stall again, inspect their source files and the provider error instead of retrying blindly.

## Pause / cancel

The UI queue footer has **Pause** and **Cancel all**. Pausing is safer than editing the queue while the app runs. A provider usage limit also triggers an automatic pause/resume in the app.

## Throughput expectations

Serial ingest measured on this machine: ~4 min for a 1.6 KB stub, ~8–10 min for 4 KB, ~20 min for 11 KB. A queue of thousands is a multi-day/week job. Do not promise completion time; report queue counts and current task.
