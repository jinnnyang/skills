# Review items and concept pages

## What auto-ingest writes

Auto-ingest writes:

- `wiki/sources/<slug>.md` — source summary
- `wiki/entities/<slug>.md` — people/entities mentioned

It does **not** auto-write `wiki/concepts/`. Concept/query/comparison ideas are stored as suggestions in `.llm-wiki/review.json`.

## Review API is mark-only

`GET /projects/{id}/reviews` lists items.
`PATCH /projects/{id}/reviews/{reviewId}` or `POST /reviews/resolve` changes the `resolved` flag and action label.

The API does **not** create pages. The desktop UI's Review tab has the “Create Page” side effect. If you resolve an item via CLI, you are only clearing it from the pending list.

## Safe workflow

1. List unresolved:

```bash
llm-wiki-admin reviews list --status unresolved --limit 20
llm-wiki-admin reviews list --type missing-page --json
```

2. Read the source/affected pages and decide whether the concept is worth creating.
3. Create the page deliberately (UI, or `llm-wiki-admin page write` with researched content), then embed it.
4. Only then resolve the review item with an action label such as `"Marked resolved; page created in UI"`.

Never bulk-resolve all unresolved items just to clear the badge. Never let a concept suggestion become an unreviewed page.

## Review types

Typical types include `missing-page`, `duplicate`, `contradiction`, `confirm`, `suggestion`. The exact set depends on the app version.

## Backup

`reviews resolve --yes` creates a `.bak-<timestamp>` copy of `.llm-wiki/review.json` before calling the API. Keep that backup until you confirm the result.

## Stale paths

Review entries created before the project rename may carry the old `/data/wiki/math/...` path. Treat `sourcePath` as a hint; resolve the actual page by title/affected pages or by searching `wiki/sources/`. Do not write to the stale path.
