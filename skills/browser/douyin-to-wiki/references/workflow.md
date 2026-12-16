# Workflow and manifest

## Run model

A run is identified by a source snapshot (`metadata/source-snapshot.json`) and a manifest
(`manifest.json`). The manifest is per item, not per step.

```
{
  "source": {kind, name, ref, url, declared},
  "snapshot_at": "<collected_at>",
  "items": {
    "<aweme_id>": {
      "id", "type", "url", "desc", "pinned",
      "phase": "LISTED|MEDIA|TEXT|RAW|QUEUED",
      "first_seen", "updated_at",
      "wiki_project"
    }
  },
  "added": [ids], "removed": [ids]
}
```

`added`/`removed` are computed once per snapshot, not once per command. Re-planning the same
snapshot preserves them; a new `collect` recomputes them.

## Phase rules

| Phase | Enter when | Never do |
|---|---|---|
| LISTED | item in the snapshot, no artifact | treat as complete |
| MEDIA | video file exists and is non-zero | re-download without a diff |
| TEXT | transcript or full note body exists | store a truncated body as complete |
| RAW | raw file written under the wiki project | write wiki pages by hand |
| QUEUED | rescan accepted the raw file | claim pages are generated |

### Text phase

- Video: `transcribe prepare` calls `batch_folder.py` with a manifest (`file,title,aweme_id`),
  merges short videos into one batch, and prefixes each segment with the nonce marker `哔啵`.
  Boundaries come from `mapping.json` (`content_start/end`), never from the ASR's spelling of
  the marker. `transcribe run` passes the prepared batch audio to
  `qianwen-audioread-web-state/scripts/batch_upload_export.py`, which uploads <=10 files per chunk,
  waits for each export, saves `qwen-exports/<title>/原文.md`, then splits every batch.
- After exporting `原文.md`, `transcribe split` calls `split_transcript.py`; paragraphs are
  assigned by time overlap, and a paragraph spanning two videos appears in both with a
  "（跨段）" note. `split-report.json` reports `uncovered`, `low_coverage`, `shared_blocks`,
  and `nearest_blocks`; `uncovered` is a stop, not a warning.
- `transcribe prepare` takes any video without a `transcript` path, including `MEDIA`, `RAW`,
  and `QUEUED` rows; the phase alone does not mean the transcript exists. Completed batch
  directories (with `batches.json`) are skipped; `--rebatch` overrides.
- `batch_folder.py` needs ffmpeg, but the CLI finds one automatically: PATH, `FFMPEG_BINARY`,
  `imageio_ffmpeg`, then the kernel venv's bundled binary. `--ffmpeg` overrides.
- Note: the douyin note archive writes `note.json`/`note.md`; if the API body is shorter than the
  rendered page, backfill from the DOM and record `provenance: page_dom`.

### Wiki phase

- `wiki match` is read-only. It prints projects and keywords; the agent decides.
- `wiki import` writes `raw/sources/<type>-<id>.md` for items at MEDIA/TEXT/RAW/QUEUED. If the
  target exists, it compares content: identical → skip, changed → rewrite, absent → write. It then
  calls `rescan` once and marks RAW. Only real changes reach the app.
- QUEUED requires an explicit queue/page check; do not mark it from `rescan`'s HTTP 200 alone.

## Budgets and stop rules

- Per batch: 20–30 new items; `--limit` bounds the first run.
- Stop on captcha, login wall, explicit 403/429, or a transport failure with no HTTP status.
- Two consecutive transport failures stop the batch; one network-change check first.
- One wiki rescan per import batch; do not rescan per item.

## Idempotency

| Step | Duplicate guard |
|---|---|
| `collect` | snapshot replaced; items deduped by `id` |
| `plan` | phases rebuilt from disk; diff kept for the same snapshot |
| `archive` | missing = no metadata row **or** no `media/<id>/video.mp4`; existing files and wiki-RAW ids skipped |
| `transcribe prepare` | IDs in a completed batch (`batches.json`) skipped; `--rebatch` overrides |
| `transcribe run` | completed batches skipped; helper skips existing exports before upload; <=10 files per upload chunk |
| `transcribe split` | same output names; rerun overwrites |
| `wiki import` | identical body skipped; changed body updated; same id under another `raw/sources` subdir skipped |
| `wiki verify` | only marks QUEUED when queue is empty and failure-free |
| `rescan` | file-snapshot based; unchanged files not enqueued |

A batch directory without `batches.json` means the merge failed; its IDs stay eligible for the
next `prepare`. Keep successful batch directories until `split` finishes: they are the local
dedupe ledger. Deleting one makes its IDs eligible again.

## Resume

`plan` rebuilds each phase from local artifacts, so a crash between phases is safe. To force a
re-check, delete `manifest.json` and run `plan` again; the snapshot stays authoritative.
