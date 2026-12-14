---
name: douyin-to-wiki
description: Orchestrate Douyin collection into an LLM Wiki. Collect a favorites folder or a creator's works, diff against a snapshot, archive media and image posts, optionally merge short videos for Qianwen transcription and split the transcript back, then write raw sources into a matched wiki and rescan. Reuses douyin-web-state-machine and qianwen-audioread-web-state; this skill owns only the workflow, manifest, and gates.
---

# Douyin to Wiki

A fixed workflow: **source → snapshot → diff → archive → optional transcript → wiki raw → ingest**.
It does not reimplement browser control, media download, or transcription. It calls the
existing skills and records per-item phase so a run can stop and resume.

## Phases

```
LISTED → MEDIA → TEXT → RAW → QUEUED
```

- `LISTED`: in the source snapshot, no local artifact.
- `MEDIA`: video file exists (or note images/text exist).
- `TEXT`: transcript or full note body exists.
- `RAW`: a raw source file is written into the wiki project.
- `QUEUED`: `rescan` accepted it; page generation is asynchronous.

A run may stop at any phase. Re-running `plan` rebuilds phases from local artifacts and
never re-downloads an item whose phase is already past it.

## Commands

```bash
# 1. collect (favorites: reuse an existing archive snapshot; creator: browse the profile)
python3 scripts/douyin_to_wiki.py collect --source "creator:<profile URL|sec_uid>"
python3 scripts/douyin_to_wiki.py collect --source "favorites:<folder name>"

# 2. diff against the previous manifest and build phases
python3 scripts/douyin_to_wiki.py plan --root data/creator_<name>

# 3. archive media/notes through the douyin skill
python3 scripts/douyin_to_wiki.py archive --root data/creator_<name> --limit 20

# 4. optional: merge short videos for one Qianwen upload, split back
python3 scripts/douyin_to_wiki.py transcribe prepare --root data/creator_<name> --limit 10
#    add --rebatch to include IDs already merged into a previous batch
#    upload the produced batch .m4a with qianwen-audioread-web-state, export 原文.md
python3 scripts/douyin_to_wiki.py transcribe split --root data/creator_<name> \
  --mapping <batch>/mapping.json --transcript <原文.md>

# 5. wiki gate
python3 scripts/douyin_to_wiki.py wiki match --root data/creator_<name>
python3 scripts/douyin_to_wiki.py wiki import --root data/creator_<name> --project <name> --subdir 钟灏论道
python3 scripts/douyin_to_wiki.py wiki verify --root data/creator_<name> --project <name>

# status
python3 scripts/douyin_to_wiki.py status --root data/creator_<name>
```

## Gates

1. **Wiki match is a gate, not a guess.** `wiki match` lists projects plus keywords; the agent
   searches each candidate. If no project matches, stop and ask the user: create a new wiki or
   abandon the import. Do not force the material into an unrelated wiki.
2. **Raw layout follows the target wiki.** Inspect `raw/` structure first (flat `sources/`,
   by topic, or by source site); do not invent a new layout.
3. **Ingest is asynchronous.** `wiki import` writes raw files and calls `rescan`; a `QUEUED`
   phase means accepted, not generated. Verify pages/queue separately.
4. **No silent re-download.** An unchanged snapshot produces zero media writes; only `added`
   items may be processed.
5. **Stop on transport, not on a timeout-based limit.** If a request fails with no HTTP status,
   check connectivity before treating it as Douyin risk control.

## Idempotency

- `collect`: replaces the snapshot and dedupes items by `id`; a rerun without new works yields the same set.
- `plan`: rebuilds phases from local artifacts; `added`/`removed` are diffs against the previous manifest. Re-planning the same snapshot keeps its original diff.
- `archive`: treats an item as missing when either its metadata row is absent **or** `media/<id>/video.mp4` is gone; existing media is skipped. IDs already `RAW`/`QUEUED` or present in any wiki `raw/sources` are excluded from the download queue (`skipped_wiki_raw`).
- `transcribe prepare`: skips IDs already merged into a completed batch (a batch dir with `batches.json`). `--rebatch` overrides. A failed merge leaves no `batches.json`, so those IDs are retried.
- `transcribe split`: rewrites the same per-item transcript files; rerunning does not duplicate them.
- `wiki import`: compares the generated body with the existing raw file. Identical → skipped (`skipped_identical`); changed → updated (`updated`); absent → written. A `video-<id>.md` found in any other `raw/sources/*` subdir also skips the item (`skipped_elsewhere`). Only real changes reach `rescan`.
- `wiki verify`: moves `RAW → QUEUED` only when the queue is empty and has no failures; repeated runs mark nothing.
- `rescan`: file-snapshot driven; identical raw files are not enqueued again.

Keep `transcribe/batch-*` directories until `split` is done: `batches.json` is the local ledger that stops the same videos from being merged and uploaded twice.

## Data layout

```
data/creator_<name>/
  source.json
  metadata/source-snapshot.json
  manifest.json
  media/<id>/video.mp4
  notes/<id>/...
  transcripts/<id>.md
  transcribe/batch-.../        # merge output + mapping
  raw/<id>                     # local staging for wiki raw (optional)
```

## Reuse policy

- Media download, metadata rebuild, note archiving: `douyin-web-state-machine/scripts/archive_folder.py`.
- Merge/split: `qianwen-audioread-web-state/scripts/batch_folder.py` and `split_transcript.py`.
- Wiki import: `llm-wiki-admin` (`rescan`, `page`, `queue`).
- This skill must not copy selectors, API params, or the state policy from those skills.

## Known limitations

- Creator collection scrolls the profile's inner list; it takes minutes for a large account.
- `batch_folder.py` needs an ffmpeg binary, but a system install is optional. The CLI auto-detects
  `ffmpeg` on PATH, `FFMPEG_BINARY`, `imageio_ffmpeg.get_ffmpeg_exe()`, or the binary bundled in
  `~/.prime/agent/kernel-venv/.../imageio_ffmpeg/binaries/`. `--ffmpeg` overrides. System
  `/usr/bin/python3` has no `imageio_ffmpeg`; that is why a bare `python3` run can report ffmpeg missing.
- Qianwen upload is agent-driven; this skill stops after producing the batch and after splitting.
- The wiki ingest queue may be busy with another project; `QUEUED` can wait.
