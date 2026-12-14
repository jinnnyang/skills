# Operation recipes (ego-browser)

All scripts run through `ego-browser nodejs`. Replace `<SKILL_DIR>` with the absolute skill directory. One goal keeps one TaskSpace across replies; finish with `task.finish({ keep: [] })` when the request is done.

## 0. Start or resume

```js
const spaces = await listTaskSpaces();
const entry = spaces.find((s) => s.name === "douyin task");
const task = entry ? await taskSpace(entry.id) : await taskSpace("douyin task");
const page = (await task.pages())[0];
console.log({ spaceId: task.spaceId, page: page.label, url: await page.url() });
```

If the user takes control, stop; do not route around it. After they confirm, `takeOverTaskSpace(id)` and adopt the page.

## 0.1 Resolve the input

Use `scripts/resolve.js` for every user-supplied target. Do this before opening or probing.

```js
const { classifyTarget, resolveTarget } = await import("file:///<SKILL_DIR>/scripts/resolve.js");
const target = await resolveTarget(page, input);
console.log(JSON.stringify(target, null, 2));
if (!target.resolved) {
  await page.screenshot({ path: "<STATE>/resolve_failed.png" });
  throw new Error("unresolved Douyin target; stop");
}
```

- Bare id / `/video/` / `/note/` / `modal_id` / `share/video` / `share/forward`: parsed offline.
- `v.douyin.com/<code>`: follows one redirect. It often lands on `https://www.douyin.com/share/forward/<id>/?...`; use that numeric id. The body may say「加载失败」even when the id is valid. This wrapper is `kind:"forward"`: id known, video/note unknown; fetch detail to decide.
- Short link resolution is not a license to bulk-open links; still one page, one action.
- Do not use `parse_aweme_id()` alone on a short link; it returns `""` by design.

## 1. Probe a page

```js
const { probe } = await import("file:///<SKILL_DIR>/scripts/probe.js");
const facts = await probe(page);
console.log(JSON.stringify(facts, null, 2));
```

Feed `facts` to `classify()` in Python. Do not act on a state the probe does not support.

## 2. Open a known video and read detail

```js
const id = "7555931058954800442";
await page.goto(`https://www.douyin.com/video/${id}`, { timeout: 45000 });
await page.waitForSelector('[data-e2e="video-detail"]', { timeout: 20000 }).catch(() => {});
const facts = await (await import("file:///<SKILL_DIR>/scripts/probe.js")).probe(page);
console.log(JSON.stringify({ url: facts.url, video: facts.video }));
```

Only when the state is `S5_VIDEO_PAGE_OK`:

```js
const qs = new URLSearchParams({
  device_platform: "webapp", aid: "6383", channel: "channel_pc_web",
  aweme_id: id, request_source: "600", origin_type: "video_page",
  update_version_code: "1704",
});
const { fetchJson } = await import("file:///<SKILL_DIR>/scripts/probe.js");
const res = await fetchJson(page, `/aweme/v1/web/aweme/detail/?${qs}`);
const j = JSON.parse(res.text);
console.log({ status: res.status, code: j.status_code, desc: j.aweme_detail?.desc });
```

Do not send this request from `/search?modal_id=`; that context returns HTML.

## 3. Download one video

Check a 2 KB range first; then stream the full file to an absolute path.

```js
const target = playUrl; // url_list[-1] from play_addr_h264 -> play_addr_256 -> play_addr
const headers = {
  Referer: "https://www.douyin.com/",
  "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
};
const head = await fetch(target, { headers: { ...headers, Range: "bytes=0-2047" } });
const headBuf = Buffer.from(await head.arrayBuffer());
if (headBuf.slice(4, 8).toString() !== "ftyp") throw new Error("not an MP4");

const fs = await import("node:fs/promises");
const { Readable } = await import("node:stream");
const { pipeline } = await import("node:stream/promises");
const root = `<SKILL_DIR>/data/<task-slug>`;
const out = `${root}/media/${aweme_id}/video.mp4`;
await fs.mkdir(`${root}/media/${aweme_id}`, { recursive: true });
const full = await fetch(target, { headers });
await pipeline(Readable.fromWeb(full.body), (await import("node:fs")).createWriteStream(out));
const st = await fs.stat(out);
console.log({ bytes: st.size, status: full.status });
```

Rules:

- Ask for scope and destination before downloading more than a few files.
- Verify `bytes > 0` and the `ftyp` magic; delete a partial file on failure.
- Random dwell between videos; do not add fixed "human-timing" sleeps.
- Default budget: 20 videos per run, 5 comment pages. A user-approved full folder run may exceed it; keep 20–30 per batch and checkpoint.

## 3b. Batch download (verified 2026-12-10)

Keep one healthy `/video/<id>` page open and fetch every detail from it with `fetchJson`. Do not navigate to each video page: navigation is slow, and a stuck page blocks the API.

```js
const { fetchJson } = await import("file:///<SKILL_DIR>/scripts/probe.js");
const qs = `device_platform=webapp&aid=6383&channel=channel_pc_web&aweme_id=${id}` +
  "&request_source=600&origin_type=video_page&update_version_code=1704";
const res = await fetchJson(page, `/aweme/v1/web/aweme/detail/?${qs}`);
const j = JSON.parse(res.text);
const d = j.aweme_detail;
```

Rules:

- Path: `<SKILL_DIR>/data/<task-slug>/media/<aweme_id>/video.mp4`; the ID is the key, the title never enters the canonical path. Do not truncate titles into filenames.
- Reuse: skip when the target MP4 exists; write to `.part` and rename only after the size and `ftyp` checks pass.
- Treat JSON without `aweme_detail` as unavailable and continue. Only count transport failures (timeout, non-JSON) toward the stop rule.
- Stop the batch on 2 consecutive transport failures, or immediately on HTTP 403/429 or an HTML body. Report and wait; do not retry through a wall.
- Pacing: 1.6–3.8 s random dwell between videos. No concurrency.
- Verified run: 172 videos, 0 failures (2026-12-10).

## 3c. Archive metadata

The video path is ID-only; the full title and all fields live in `metadata/videos.jsonl`.

```python
import gzip, json
from archive import (
    default_root, media_path, sha256_file, record_from_detail,
    upsert_records, write_csv, read_jsonl,
)

root = default_root("怎么装修")   # <SKILL_DIR>/data/怎么装修
path = media_path(root, aweme_id)
rec = record_from_detail(
    detail,                       # the aweme_detail object, not the wrapper
    root=root,
    folder="怎么装修",
    sha256=sha256_file(path),
    bytes_=path.stat().st_size,
    downloaded_at="2026-12-10T10:22:00Z",
    raw_file=f"raw/{aweme_id}.json.gz",
)
upsert_records(f"{root}/metadata/videos.jsonl", [rec])
write_csv(f"{root}/metadata/videos.csv", read_jsonl(f"{root}/metadata/videos.jsonl"))
```

- Save the raw detail as `raw/<aweme_id>.json.gz` when archiving; it is cheap and makes backfills possible.
- `upsert_records` merges by `aweme_id`, so a later detail fetch does not erase `file`, `bytes`, or `sha256`.
- `title` is the full `desc`. Never truncate it for storage.
- Keep `sha256`; it is the only reliable file-integrity key after a rename.

## 3d. Finder index and 图文 inventory

After the archive records exist:

```python
import json
from archive import default_root, read_jsonl, write_title_links, write_notes_archive

root = default_root("怎么装修")
write_title_links(root, read_jsonl(root / "metadata" / "videos.jsonl"))

snapshot = json.loads((root / "metadata" / "folder-snapshot.json").read_text())
write_notes_archive(root, snapshot["items"])
```

- `by-title/<title>_<aweme_id>.mp4` are symlinks to `../media/<aweme_id>/video.mp4`; Finder/Quick Look sees readable filenames, but the canonical path is still ID-only.
- Rebuild `by-title/` after a new download; stale symlinks are removed, regular files are not.
- `metadata/notes.csv` / `notes.jsonl` list 图文 with title, author, stats, cover, and URL. They are an inventory, not a download.
- `MANIFEST.csv` is the generated cross-type index; `metadata/README.md` explains authoritative files versus logs.
- Title length is byte-trimmed for macOS; the full title stays in `videos.jsonl`.

## 3e. One-command folder archive

```bash
python3 scripts/archive_folder.py "怎么装修" --limit 20
python3 scripts/archive_folder.py "怎么装修" --no-download
python3 scripts/archive_folder.py "怎么装修" --from-snapshot "$PWD/data/抖音收藏_怎么装修/metadata/folder-snapshot.json" --no-download
```

- Browser path: collect snapshot -> compute current video IDs missing from `videos.jsonl` -> download via one healthy `/video` page -> rebuild metadata, notes, `by-title/`, `MANIFEST.csv`, `metadata/README.md`, reconciliation.
- `--limit 20` is the safe first run; `0` means all missing.
- `--no-download` refreshes the inventory only; `--from-snapshot` skips the browser entirely.
- Default root is `data/抖音收藏_<folder>/`, not `data/<folder>/`.

## 3f. Incremental refresh (added/removed items)

Run this before touching an existing archive so you report the delta instead of re-downloading everything.

1. Collect a fresh folder report (`collectFolderReport` from §6) and save it as JSON.
2. Diff it against the stored snapshot:

```bash
# dry run: print added/removed counts and ids
python3 scripts/sync_snapshot.py --root "data/抖音收藏_怎么装修" --report /tmp/folder-report.json

# apply: back up folder-snapshot.json, then replace it with the fresh report
python3 scripts/sync_snapshot.py --root "data/抖音收藏_怎么装修" --report /tmp/folder-report.json --apply
```

The output includes `added`/`removed` counts, `addedIds`/`removedIds`, per-type counts, `declared` vs `collected`, and (with `--apply`) the backup path.

Rules:

- Download or archive only the `added` items after the user confirms; leave existing media untouched.
- `removed` usually means deleted/private, not a local mistake. Do not delete local files unless the user asks.
- Report `declared` vs `collected`; the gap is expected and is not an error.
- Write the backup path into the task report so the delta is auditable.

## 4. Search and open a result

```js
await page.goto(`https://www.douyin.com/search/${encodeURIComponent(keyword)}`, { timeout: 45000 });
await page.waitForTimeout(3000); // render condition: cards are visual, no stable selector
const facts = await probe(page);
// S2_SEARCH_OK: click one card by title text
await page.click(`text=${title}`, { label: "open one search result", timeout: 8000 });
await page.waitForLoadState("domcontentloaded").catch(() => {});
```

After the click the URL carries `?modal_id=<id>` and the state is `S6_VIDEO_MODAL_OK`. Navigate to `/video/<id>` before any API read.

## 5. Read comments

Only from `/video/<id>`, and only if the user asked for comments:

```js
const { fetchJson } = await import("file:///<SKILL_DIR>/scripts/probe.js");
let cursor = 0, pages = 0;
const all = [];
while (pages < 5) {
  const qs = new URLSearchParams({
    device_platform: "webapp", aid: "6383", channel: "channel_pc_web",
    aweme_id: id, cursor: String(cursor), count: "20", item_type: "0",
    update_version_code: "1704",
  });
  const res = await fetchJson(page, `/aweme/v1/web/comment/list/?${qs}`);
  const j = JSON.parse(res.text);
  all.push(...(j.comments || []));
  if (!j.has_more) break;
  cursor = j.cursor || cursor + 20;
  pages++;
  await page.waitForTimeout(800 + Math.random() * 1200);
}
console.log({ comments: all.length });
```

## 6. Favorites (video links only)

Use the JSON endpoints, not DOM scrolling. Open the folder route once so the page has the right same-origin context:

```js
await page.goto("https://www.douyin.com/user/self?showTab=favorite_collection&showSubTab=favorite_folder", { timeout: 45000 });
await page.waitForFunction(() => document.body.innerText.includes("新建收藏夹"), undefined, { timeout: 30000, polling: 500 });
const { collectFolderReport } = await import("file:///<SKILL_DIR>/scripts/collect.js");
const report = await collectFolderReport(page, "怎么装修");
if (!report.ok) throw new Error("favorite folder not found");
console.log({
  folder: report.folder,
  pages: report.pages,
  total: report.total,
  counts: report.counts,
  reconciliation: report.reconciliation
});
```

Verified 2026-12-10 on 「怎么装修」:

- `resolveFolder` returned `{id: "7697942441932003108", total_number: 267}`
- `collectFolder` used 14 pages of 20 and returned **262 items = 172 video + 90 note**
- The 5-item gap is likely deleted/private items; `collectFolderReport` returns `reconciliation` with `declared_total`, `collected_total`, `missing_count`, and `by_type`. Report the gap; do not invent ids for it.
- `archive.reconcile_counts(declared_total, items)` produces the same shape on the Python side.

Each item already carries `desc`, `create_time`, `author`, `stats`, `cover_url`, and `duration_ms`, so this is also the manifest source. Filter `item.type === "video"` for video downloads and `item.type === "note"` for the note inventory.

Rules:

- `/aweme/v1/web/collects/list/` lists folders; `/aweme/v1/web/collects/video/list/?collects_id=<id>&cursor=<n>&count=20` lists contents.
- Paginate until `has_more == 0`; do not stop on a short page alone. The last page returned `cursor: 0`.
- Keep a 400–800 ms random dwell between pages; 14 pages is normal.
- If the API returns HTML or a non-zero `status_code`, stop and report; use the DOM fallback only as a last resort.

DOM fallback (not preferred; it undercounted in a 2026-12-10 re-test):

```js
const items = new Map();
for (let i = 0; i < 80; i++) {
  const batch = await page.evaluate(() =>
    [...document.querySelectorAll('ul > li')]
      .map((li) => li.querySelector('a[href]'))
      .filter(Boolean)
      .map((a) => {
        const m = a.href.match(/\/(video|note)\/(\d+)/);
        return m ? { type: m[1], id: m[2], href: a.href } : null;
      })
      .filter(Boolean)
  );
  for (const it of batch) items.set(`${it.type}:${it.id}`, it);
  await page.evaluate(() => {
    const c = document.querySelector(".route-scroll-container");
    if (c) c.scrollBy(0, Math.round(c.clientHeight * 0.85));
  });
  await page.waitForTimeout(1100);
  const end = await page.evaluate(() => document.body.innerText.includes("暂时没有更多了"));
  if (end && items.size > 30) break;
}
```

## 6b. Manual live smoke test

```bash
./scripts/smoke_live.sh
./scripts/smoke_live.sh <aweme_id>
```

- Opens one video page, probes it, fetches detail, fetches one comment page, and checks a 2 KB media range.
- It does not download a full video and does not write to Douyin.
- It is intentionally manual: run it after a skill change or when a batch starts failing, not on every unit-test run.

## 7. Finish

```js
await task.finish({ keep: [] });
```

Do not call `finish()` after a handoff or an error; leave the space for the user.


## 图文（note）归档

```bash
python3 scripts/note_archive.py "怎么装修" --limit 3
python3 scripts/note_archive.py "怎么装修" --ids <aweme_id>
python3 scripts/note_archive.py "怎么装修" --no-images
python3 scripts/note_archive.py "怎么装修" --refresh --refresh-images
```

- Inventory comes from `metadata/notes.jsonl`; if missing, run `archive_folder.py --no-download` first.
- One healthy `/note/<seed>` page; detail API with `origin_type=note_page`; do not navigate per note.
- `notes/<id>/note.json` is authoritative for one note; `note.md` is human-readable; `metadata/notes.jsonl/csv` are generated indexes.
- Image selection: `images[].url_list` JPEG first; `download_url_list` is watermarked and only a fallback.
- `complete` notes are skipped; `partial`/`failed` retry missing images; `notes/report.md` lists what needs a rerun.
- `note.md` layout: `# <API title>` → bullet metadata (作者/链接/发布时间/图片数/状态) → `## 正文` with the full text → `## 图片` with one `![alt](images/NNN.jpg "caption")` per image, in API order.
- Image recognition / summaries are downstream; the skill stops at text + images + metadata.
