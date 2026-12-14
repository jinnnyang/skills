# Record schema

One row per stored field. The diff key and completeness field are required.

| Field | Type | Source | Required | Notes |
|---|---|---|---|---|
| id | string | list/detail | yes | diff key; never a title |
| url | string | detail | yes | canonical URL |
| fetched_at | ISO time | run | yes | which run produced it |
| provenance | `api` / `page_dom` / `manual` | run | yes | how the body was obtained |
| completeness | `R_NEW` / `R_PARTIAL` / `R_COMPLETE` / `R_UNAVAILABLE` / `R_DOWNLOADED` | check | yes | see `state-model.md` §1b |
| | | | | |

## Manifest columns

`data/<collection>/MANIFEST.csv` carries the per-item outcome.

| Column | Meaning |
|---|---|
| id | stable ID (diff key) |
| outcome | added / downloaded / present / partial / failed; see the mapping in `state-model.md` §1b |
| first_seen | date the id first appeared in a snapshot |
| last_seen | date of the latest snapshot containing it |
| present | true if in the latest snapshot; false after removal (do not delete the row) |
| path | local artifact path, empty until stored |

- Diff key: ___
- Snapshot path: `data/_snapshots/<YYYYmmdd-HHmmss>.json`
- Backup: previous snapshot kept before overwrite (last N: ___)
- Idempotency: unchanged input produces zero downloads and zero record writes (snapshot files are expected)
- Completeness check: `check_record()` (rendered-page comparison / documented cap / marker string)
