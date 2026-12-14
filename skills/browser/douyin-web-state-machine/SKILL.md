---
name: douyin-web-state-machine
description: Operate Douyin (douyin.com) with ego-browser as a state machine for video and image-post tasks. Detect the current page state (home feed, search results, video/note detail, search modal, comments, favorites folders, login wall, captcha, rate limit) from a probe, then choose the next safe action. Use when opening a Douyin video or note link, reading a page, searching Douyin, listing favorites or a favorites folder, reading comments, downloading videos, or archiving image posts (图文) with their images.
---

# Douyin Web State Machine

Goal: finish a Douyin video or image-post task (read a page, list favorites, download mp4, archive 图文 text + images) without guessing page state or triggering risk control, and stop cleanly at login, captcha, rate limit, or unknown states.

`<SKILL_DIR>` means this skill's directory. The agent operates through `ego-browser`; no other browser tool.

## Scope

- **In scope:** home feed, search results, video detail page, note detail page, search modal, comments, favorites folders and favorited items, downloading video files, and archiving image posts (正文 + images).
- **Accepted inputs:** full `/video/<id>` or `/note/<id>` URLs, `modal_id` URLs, `share/video`, `share/forward`, bare `aweme_id`, and `v.douyin.com` short links.
- **Out of scope:** publishing, liking, favoriting, commenting, following, login automation, account recovery, OCR/vision summaries (downstream).
- Only download when the user asked; confirm scope and destination first.

## Core principles

1. **Probe first, act second.** Never click from memory; classify the current page.
2. **One page, one action.** Single-flight; no parallel tabs for the same task.
3. **Read-only by default.** This skill never writes to Douyin.
4. **Real browser, no spoofing.** Use the logged-in ego-browser profile; do not fake UA or fingerprints.
5. **API reads only on a detail page.** Use `/video/<id>` for videos and `/note/<id>` for notes; the same request from `/search?modal_id=` returns HTML (verified).
6. **Stop on suspicion.** Captcha, login wall, rate-limit notice, or unknown state: hand off and stop. Never retry the same URL immediately.
7. **Budget every run.** Default 20 videos or 20 notes, 5 comment pages. A user-approved full folder run may exceed it; use 20–30 per batch and checkpoint after each batch.
8. **Self-contained storage.** Keep media and metadata under `data/<task-slug>/` inside this skill unless the user explicitly asks for another destination. Do not write archives to `~/Downloads` or a project directory by default.

## State table (summary)

Full signals, precedence, and forbidden actions: `references/states.md`.

| State | Typical signal | Allowed action |
|---|---|---|
| S0_LOGIN_REQUIRED | `HasUserLogin != 1`; 登录/注册 labels | `handOff()`, stop |
| S1_HOME_OK | `/jingxuan`, `data-aweme-id` > 0 | Read IDs or search |
| S2_SEARCH_OK | `/search/<kw>`, 综合/视频/用户/直播 | Open one card |
| S3_SEARCH_EMPTY | 暂无搜索结果 | Change keyword once |
| S4_VIDEO_LOADING | “视频数据加载中”, no `video-detail` | Bounded wait, re-probe once |
| S5_VIDEO_PAGE_OK | `[data-e2e=video-detail]` / `player-container` | Fetch detail JSON, download |
| S6_VIDEO_MODAL_OK | `modal_id=`, `modal-video-container` | `goto /video/<id>` first |
| S7_COMMENTS_OPEN | `comment-list`, `comment-item` | Cursor loop; download still allowed |
| S8_RATE_LIMITED | Page notice 访问频繁/操作频繁 | Stop, tell the user |
| S9_CAPTCHA | Real challenge container/text | `handOff()`, stop |
| S10_VIDEO_UNAVAILABLE | 不存在/已删除/无法播放 | Record, skip |
| S11_FAVORITES_FOLDERS | `showSubTab=favorite_folder` | `resolveFolder` (API) |
| S12_FAVORITES_VIDEOS | `showTab=favorite_collection` | Collect `/video/<id>` only |
| S13_FOLDER_OPEN | 添加视频 + 返回 | `collectFolder` (API), DOM fallback |
| S14_LOAD_ERROR | No content + 加载失败 | Re-probe once, stop |
| S15_NOTE_DETAIL_OK | `/note/<id>`, detail API returns `images[]` | Fetch note detail, download images |
| S16_NOTE_UNAVAILABLE | Empty detail / deleted / private note | Record, skip |
| S_UNKNOWN | Anything else | Screenshot, stop |

## Workflow

1. **Start/resume the TaskSpace** and resolve the input. Full URLs and IDs go through `classify_target()`; short links go through `resolveTarget()` in `scripts/resolve.js`. See `references/operations.md` §0.1.
2. **Open the resolved target** (if needed) and **probe:** load `scripts/probe.js` and run `probe(page)`; feed the JSON to `classify()` in `scripts/douyin_state.py`.
3. **Act on the state:**
   - `S4` wait for `video-detail` (up to ~20 s), re-probe once.
   - `S5` fetch detail JSON; if the user asked, download the mp4.
   - `S15` fetch note detail JSON, download images to `notes/<aweme_id>/`, write `note.json` + `note.md`; use `scripts/note_archive.py` for batches. If `desc` ends with「版本过低，升级后可展示全部信息」, backfill from the page DOM (known issue 10).
   - `S16` record as unavailable and skip; do not retry the same note.
   - `S6` take `modal_id`, navigate to `/video/<id>`, re-probe.
   - `S11/S12/S13` list or collect via `scripts/collect.js`; use `collectFolderReport` to get the declared-vs-collected reconciliation. Split `item.type === "video"` from `note`; video downloads and note archives use separate paths. Use DOM scrolling only if the API fails.
   - `S7` page comments with `cursor`/`has_more` if asked.
4. **Verify downloads:** non-zero size and `ftyp` magic at bytes 4–8.
5. **Finish:** `task.finish({ keep: [] })` after the user-visible result is done.

## One-command folder archive

```bash
python3 scripts/archive_folder.py "怎么装修" --limit 20
python3 scripts/archive_folder.py "怎么装修" --no-download
python3 scripts/archive_folder.py "怎么装修" --from-snapshot /path/to/folder-snapshot.json --no-download

# Image posts (图文), after the note inventory exists:
python3 scripts/note_archive.py "怎么装修" --limit 3
python3 scripts/note_archive.py "怎么装修" --ids <aweme_id>[,<aweme_id>]
python3 scripts/note_archive.py "怎么装修" --no-images
python3 scripts/note_archive.py "怎么装修" --refresh --refresh-images
```

- Default root: `data/抖音收藏_<folder>/` (`archive.default_favorites_root`).
- It collects the folder snapshot, computes missing video IDs, downloads them from one healthy `/video` page, then rebuilds `videos.jsonl/csv`, `notes.csv/jsonl`, `by-title/`, and `reconciliation.json`.
- `--limit` bounds a first run; `--no-download` only refreshes inventory; `--from-snapshot` is the offline recovery path.
- Stop rules remain: two consecutive transport failures, or 403/429/HTML.
- Before re-running an existing archive, follow §3f in `references/operations.md`: diff the fresh snapshot by `item.id`, back up the old snapshot, and only process `added` items.

## Manual smoke test

```bash
./scripts/smoke_live.sh
```

Checks one video page, detail JSON, one comment page, and a 2 KB media range. It is manual and live; do not add it to the unit suite. If the page is stuck on 视频数据加载中, try one known-good video id, then stop.

## Input resolution

Use `scripts/resolve.js` before probing or navigating. It accepts full video/note URLs, `modal_id` URLs, `share/video`, `share/forward`, bare IDs, and `v.douyin.com` short links.

```js
const { classifyTarget, resolveTarget } = await import("file:///<SKILL_DIR>/scripts/resolve.js");
const target = await resolveTarget(page, input);
// target: {kind:"video"|"note"|"forward", aweme_id, url, resolved, final_url?, short_url?}
// kind:"forward" means the id is known but the post type is not; fetch detail.
if (!target.resolved) throw new Error("unresolved target; screenshot and stop");
```

- Full URLs and bare IDs are parsed without navigation.
- Short links are followed once; a 302 to `/share/forward/<id>` is normal. The numeric id in the final URL is authoritative even when the page body says 加载失败. `share/forward` returns `kind:"forward"` because it does not prove video vs note; fetch detail before download.
- `resolved=false` means stop and screenshot; do not guess an id from a share page.

## Verified data path

- Detail JSON: `/aweme/v1/web/aweme/detail/` with `aweme_id`, `device_platform=webapp`, `aid=6383`, `channel=channel_pc_web`, `request_source=600`, `origin_type=video_page`, `update_version_code=1704`; read it with `fetchJson` (`page.evaluate(fetch)`), not `page.fetch`.
- Play URL order: `play_addr_h264` → `play_addr_256` → `play_addr`, `url_list[-1]`.
- Download: Node `fetch` with `Referer: https://www.douyin.com/` and the browser UA; range check then stream.
- Comments: `/aweme/v1/web/comment/list/` with `aweme_id`, `cursor`, `count=20`, `item_type=0`.

Evidence, response samples, and caveats: `references/api.md`. Recipes: `references/operations.md`.

## Archive model (default)

Media and metadata are separate. The default root is inside this skill:

```text
<SKILL_DIR>/data/<task-slug>/media/<aweme_id>/video.mp4
<SKILL_DIR>/data/<task-slug>/by-title/<title>_<aweme_id>.mp4 -> ../media/<aweme_id>/video.mp4
<SKILL_DIR>/data/<task-slug>/metadata/videos.jsonl
<SKILL_DIR>/data/<task-slug>/metadata/videos.csv
<SKILL_DIR>/data/<task-slug>/metadata/notes.jsonl
<SKILL_DIR>/data/<task-slug>/metadata/notes.csv
<SKILL_DIR>/data/<task-slug>/metadata/README.md
<SKILL_DIR>/data/<task-slug>/MANIFEST.csv
<SKILL_DIR>/data/<task-slug>/notes/<aweme_id>/note.json
<SKILL_DIR>/data/<task-slug>/notes/<aweme_id>/note.md
<SKILL_DIR>/data/<task-slug>/notes/<aweme_id>/images/001.jpg
<SKILL_DIR>/data/<task-slug>/notes/by-title/<title>_<id>.md -> ../<id>/note.md
<SKILL_DIR>/data/<task-slug>/notes/report.md
<SKILL_DIR>/data/<task-slug>/raw/<aweme_id>.json.gz
```

Example: `<SKILL_DIR>/data/抖音收藏_怎么装修/`.

Use `archive.default_root("<task-slug>")` to resolve it; the helper sanitizes the name and never escapes `data/`. Do not put a truncated title in the canonical path. Keep the full title, desc, author, stats, cover, duration, bytes, and sha256 in `videos.jsonl`; use `scripts/archive.py` for records and upserts. A title-based filename is only a human convenience, never the index. For favorites, `archive.reconcile_counts(declared_total, items)` reports the declared-vs-collected gap without inventing IDs.

`archive.write_title_links(root, records)` builds flat `by-title/` symlinks for Finder/Quick Look; it never copies media and never deletes regular files. `archive.write_notes_archive(root, items)` writes `metadata/notes.csv` and `notes.jsonl` for the 图文 inventory; `scripts/note_archive.py` downloads each note's text and images into `notes/<aweme_id>/`. `archive.write_manifest(root, videos, notes)` writes the generated cross-type `MANIFEST.csv`, and `archive.write_metadata_readme(root)` documents which metadata file is authoritative versus a log.

For notes, `note.json` is authoritative for one note (text, image list, hashes), `note.md` is the human-readable version, and `metadata/notes.jsonl` / `notes.csv` are the generated index. Do not truncate the title into the canonical directory; the directory stays `<aweme_id>`. Image order is the API order, zero-padded (`001.jpg`, `002.jpg`).

## Hard rules

- Do not call the detail/comment API from a search modal or a favorites page.
- Do not keep using `page.fetch` after it times out; use `fetchJson` (`page.evaluate(fetch)`).
- For more than one video, keep one healthy video page and read details by ID; do not navigate per video.
- If the API returns `text/html`, send `Accept: application/json, text/plain, */*` and the video-page `Referer`; retry once, then stop instead of hammering.
- Do not treat the always-present `rmc-nocaptcha` iframe as a captcha; require a challenge container or challenge text.
- Do not scan video descriptions or card titles for penalty text; only page-level notices count.
- Do not reload a loading video page immediately; wait for `video-detail`.
- Keep video and note paths separate: `media/<id>/video.mp4` for videos, `notes/<id>/` for 图文. Never put note images in `media/`.
- For notes, use the detail API with `origin_type=note_page`; `images[]` non-empty is the note signal. Do not infer type from the title.
- Prefer `images[].url_list` JPEG/clean viewer URLs. `download_url_list` is the watermarked “save” variant; use it only if `url_list` is empty.
- Download note images immediately after fetching detail; signed CDN URLs expire.
- Verify image magic and size before saving; reject HTML/JSON error bodies.
- Canonical media path is `media/<aweme_id>/video.mp4`; never truncate a title into the primary path.
- Do not trust a favorites sidebar count over the rendered list; report both.
- Do not automate login, captcha, or account recovery.
- Do not add fixed “human-timing” sleeps; randomize dwell between videos and use fixed waits only for render state.
- Short links must go through `scripts/resolve.js`; they often land on `/share/forward/<id>` (or an app-download page). Parse the numeric id from the final URL and do not guess from the body text.

## Files

- `scripts/douyin_state.py` — classifier, URL/API helpers, filename and MP4 checks.
- `scripts/archive.py` — ID-first media paths, archive records, JSONL upsert, CSV export, Finder `by-title/` symlinks, and the 图文 inventory.
- `scripts/resolve.js` — resolve short links and normalize video/note/share/modal inputs.
- `scripts/collect.js` — favorites folder and contents via JSON APIs, with counts, metadata, and a reconciliation report; uses the shared `fetchJson` from `probe.js`.
- `scripts/media.js` — detail/comment API helpers and CDN range/download helpers.
- `scripts/archive_folder.js` — browser side of the one-command folder archive.
- `scripts/archive_folder.py` — one-command collect -> missing-id download -> metadata/notes/by-title/reconciliation.
- `scripts/note_archive.js` — note detail/image download in the browser; writes `notes/<id>/note.json` + `note.md`.
- `scripts/sync_snapshot.py` — diff a fresh folder report against `metadata/folder-snapshot.json`; `--apply` backs up and replaces the snapshot.
- `scripts/note_archive.py` — note inventory -> detail/images -> index/by-title/report/MANIFEST.
- `scripts/smoke_live.sh` — manual live smoke test; checks page, detail, comments, and media range.
- `data/抖音收藏_<folder>/` — default favorites archive root; runtime data, not part of the code.
- `scripts/probe.js` — ego-browser page probe and the polling `fetchJson`.
- `scripts/test_douyin_state.py` — regression tests; run `python3 scripts/test_douyin_state.py`.
- `fixtures/` — real probe snapshots from 2026-12-10.
- `references/states.md`, `references/operations.md`, `references/api.md`, `references/known-issues.md`, `references/notes.md`.
