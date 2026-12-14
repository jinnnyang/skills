# Known issues (observed 2026-12-10)

Real-run friction, with the workaround that worked. Keep this list short; fold fixes into the recipes once verified.

## 1. `page.fetch` stops working after a few calls

- Symptom: the first detail calls return JSON in <1 s; later calls hang and time out at 12–30 s, even while the page shows a loaded video.
- Cause: not established. The page's own detail request succeeds; only the `page.fetch` wrapper hangs.
- Workaround: call `fetchJson()` from `scripts/probe.js`, which runs `page.evaluate(fetch)` with `credentials: "include"` and an `AbortController`. Verified on 150+ detail reads.
- Tested alternative: `page.evaluate` with plain `fetch` works; Node `fetch` also works for media.

## 2. A video page can stay on 视频数据加载中 for 45 s+

- Symptom: `page.goto('/video/<id>')` resolves, but `[data-e2e=video-detail]` never appears; the page makes no detail request.
- Workaround: do not navigate per video. Keep one healthy `/video` page and request each detail by `aweme_id`. If a batch starts on a stuck page, navigate once to any known-good video and wait for `video-detail`.
- Do not reload the stuck page repeatedly; stop after one bounded wait.

## 3. Favorites collection: DOM scrolling undercounts

- Symptom: a scroll loop over `document.querySelectorAll("ul > li")` stopped after 10 items while the folder held 262; a later 60-step run saw only 68 anchors and mixed in unrelated recommendations.
- Cause: the selector mixed sidebar, recommendation, and folder lists; lazy rendering and virtualization made a stable count unreliable.
- Resolution: use the JSON endpoints via `scripts/collect.js`:
  - `/aweme/v1/web/collects/list/` for folders
  - `/aweme/v1/web/collects/video/list/?collects_id=<id>&cursor=<n>&count=20` for contents
- Verified 2026-12-10: 14 pages returned **262 items = 172 video + 90 note**, matching the rendered folder exactly; the sidebar said 267 (5 deleted/private). DOM scrolling is now fallback only.

## 4. Titles carry hashtags and mentions

- Symptom: title-based filenames became long and noisy (`... #装修避坑 #装修知识_<id>.mp4`), up to 204 bytes; `safe_stem` also clipped titles at 60 characters.
- Resolution: do not use titles as the canonical media path. Use `media/<aweme_id>/video.mp4` and keep the full title in `metadata/videos.jsonl`. `safe_stem` remains only for human-facing fallback names.

## 5. JSON size varies

- Same detail endpoint returned 43 KB and 99 KB for different IDs, and an earlier call returned 99 KB for an ID that later returned 43 KB. Parse `aweme_detail`; do not branch on size.

## 6. Short links land on a share page, not a video page

- Tested 2026-12-11 with an old `https://v.douyin.com/JkWqeKr/` link.
- It followed to `https://www.douyin.com/share/forward/6868098872082697487/?...`; the page body said「加载失败，请刷新重试」, but the numeric id in the URL is the aweme id.
- Resolution: `scripts/resolve.js` follows the short link once, parses `/share/forward/<id>` (and `/share/video/<id>` / `/share/note/<id>`), and returns `{kind:"forward", aweme_id, resolved:true}` without trusting the body. `forward` means id known, video/note not yet known.
- `parse_aweme_id()` intentionally returns `""` for short links; it cannot resolve without a browser.
- Do not bulk-open short links; resolve one, then use the normal ID-first flow.

## 7. Favorites API called before the folder UI is ready

- Symptom (2026-12-11): after `goto` + 3.5 s, `/aweme/v1/web/collects/list/` returned `Failed to fetch` / no JSON; the same call returned 200 once the folder UI finished rendering.
- Workaround: wait for `新建收藏夹` (or a folder card) before calling `resolveFolder` / `collectFolderReport`; do not retry the API in a tight loop.
- This is a page-context readiness issue, not a request-header issue.

## 8. `page.evaluate` has a hard ~15 s limit

- Symptom (2026-12-11): increasing the inner `fetch` timeout above 15 s did nothing; `page.evaluate` still failed with `PageEvaluationTimeoutError`.
- Fix: `fetchJson` now starts the fetch in the page, returns a window slot immediately, and polls that slot with short `page.evaluate` calls. The inner fetch can run longer without holding one evaluate open.
- Favorites collection also retries one timed-out page after 1.5 s. Do not loop retries; two consecutive transport failures still stop the batch.
- `page.evaluate()` has no timeout option; keep long work out of a single evaluate.

## 9. Risk control stayed quiet

- Pacing: 1.6–3.8 s random dwell per video, no concurrency, one page. 172 videos in ~25 min produced no captcha, no 403, no rate-limit notice.
- Stop rules: 2 consecutive transport failures, or any 403/429/HTML. Treat JSON without `aweme_detail` as unavailable, not as a failure.


## 图文 (2026-12-11)

- Note detail uses `origin_type=note_page`; `aweme_detail.images[]` is the type signal.
- `images[].url_list` is the clean viewer image; `images[].download_url_list` carries the `dy-water-v2` watermark. Use `url_list` JPEG first.
- Do not return the full detail JSON from one `page.evaluate`; it can exceed the ~15 s evaluate limit. Use `fetchJson` start-and-poll.
- Download images immediately; signed `x-expires` URLs expire.
- `note_archive.py --ids` must still rebuild the index from the full inventory; `--ids` only limits the current request.

## 10. 图文 JSON 正文被截断

- Symptom (2026-12-14): `aweme_detail.desc` stopped at ~107 chars, ending with「…版本过低，升级后可展示全部信息」; the rendered note page showed the full text.
- Resolution: read the detail page DOM in the same tab (`document.body.innerText` or the note container), take the body between the first paragraph and the hashtag line, and backfill `note.json` / `note.md`. Set `desc_source: "page_dom"` so the provenance is explicit. Keep the truncated API `title` if filenames or `by-title/` links depend on it.
- Do not record the note as unavailable because the API body is short.

## 11. 传输失败不等于限流

- Symptom (2026-12-14): detail calls hung and the page reported `ERR_NETWORK_CHANGED` after the machine switched to a phone hotspot; it looked like a Douyin rate limit.
- Check first: `await page.evaluate(() => navigator.onLine)`, reload the Douyin tab once, and confirm basic connectivity. If the network changed, wait for it and retry once; do not stop the batch as risk control.
- Classify as rate limit only on an explicit 403/429/HTML response or the rate-limit notice in the page.
