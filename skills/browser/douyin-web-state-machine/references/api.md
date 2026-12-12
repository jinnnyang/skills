# Douyin API and media facts

Verified on 2026-12-10 with a logged-in ego-browser profile (ego lite 0.6.4.33, Chromium 158 UA). Re-verify before relying on any number here.

## 1. Detail JSON

Call from a `/video/<id>` page for videos, or a `/note/<id>` page for image posts. Never from a search modal page.

```
/aweme/v1/web/aweme/detail/?device_platform=webapp&aid=6383&channel=channel_pc_web&aweme_id=<id>&request_source=600&origin_type=video_page&update_version_code=1704
```

For 图文 use `origin_type=note_page`; the rest of the query stays the same.

**Send these headers**; read with `fetchJson` (`page.evaluate(fetch)`):

```
Accept: application/json, text/plain, */*
Referer: https://www.douyin.com/video/<id>   # or /note/<id>
```

Without them the same path returned a 200 `text/html` SPA document (861 KB). With them: 99,726 bytes of JSON in 770 ms.

Adapter note: `page.fetch()` returned JSON for the first few calls, then hung on every later call (12–30 s timeouts) even while the page was healthy. A single `page.evaluate(fetch)` works but has a hard ~15 s evaluate limit. Use `fetchJson()` exported by `scripts/probe.js`: it starts the fetch in the page, returns a window slot, and polls it with short evaluates, so the inner fetch can use a 25 s timeout without holding one evaluate open.

Result (3 samples, 99–122 KB):

- HTTP 200, `content-type: application/json`
- `status_code: 0`, `aweme_detail` present
- fields used by this skill: `aweme_id`, `desc`, `author.nickname`, `video.duration`, `video.play_addr_h264`, `video.play_addr_256`, `video.play_addr`, `images`, `statistics`
- `images[]` non-empty means a 图文 note; each image has `url_list` (clean viewer image) and `download_url_list` (watermarked save variant).

Context rule (important):

| Page when calling | Result |
|---|---|
| `https://www.douyin.com/video/<id>` | JSON |
| `https://www.douyin.com/search/<kw>?modal_id=<id>` | `text/html` SPA document (357 KB) |
| `/user/self?...` | do not call; go to `/video/<id>` first |

The real browser's own detail requests include `a_bogus`, `msToken`, and `webid`; this minimal set still returned JSON on 2026-12-10. If it starts failing, read the page's most recent successful `/aweme/v1/web/aweme/detail/` URL from `performance.getEntriesByType("resource")` and replay that exact query string.

## 2. Comments

```
/aweme/v1/web/comment/list/?device_platform=webapp&aid=6383&channel=channel_pc_web&aweme_id=<id>&cursor=0&count=20&item_type=0&update_version_code=1704
```

Use the same `Accept` and `Referer` headers as the detail call. Without them this endpoint can also return HTML.

Result: HTTP 200, `status_code: 0`, `comments` array, `has_more`, `cursor`, `total`.
Sample: 20 comments, `has_more=1`, `cursor=20`, `total=3827`; a 5-comment probe returned 19,461 bytes in 960 ms.

The same context rule applies: call it from `/video/<id>`.

## 3. Video URL selection

`store/douyin/__init__.py:_extract_video_download_url` in the MediaCrawler fork uses:

```
play_addr_h264.url_list -> play_addr_256.url_list -> play_addr.url_list
```

and takes `url_list[-1]`. For one video the list held 3 URLs; the first CDN URL and the last `/aweme/v1/play/?video_id=...` URL both worked.

For image posts (`aweme_detail.images` non-empty), there is no video file. Use `url_list` JPEGs, not `download_url_list` (which carries a `dy-water-v2` watermark). `scripts/note_archive.js` implements the selection and download.

## 4. Download

Node `fetch` (standard Node, not `page.fetch`) with:

```
Referer: https://www.douyin.com/
User-Agent: <the same Chrome UA the browser uses>
```

Observed:

- `Range: bytes=0-2047` -> 206, `video/mp4`, `content-range: bytes 0-2047/93201266`
- full GET -> 200, 93,201,266 bytes in ~11 s
- first 12 bytes: `000000206674797069736f6d` (`ftypisom`), QuickLook produced a frame

`page.fetch` also worked for a 2047-byte range on this CDN, but Node fetch avoids tying a long download to the page.

## 5. Short links

Verified 2026-12-11 with `https://v.douyin.com/JkWqeKr/` in the logged-in browser:

1. `page.goto(shortUrl)` follows a 302.
2. The final URL was `https://www.douyin.com/share/forward/6868098872082697487/?region=CN&utm_source=copy_link...`.
3. The page body said「加载失败，请刷新重试」, but `/share/forward/<id>` contains the aweme id.

Patterns to parse: `/share/forward/<id>`, `/share/video/<id>`, `/share/note/<id>`, plus the existing `/video/<id>`, `/note/<id>`, and `modal_id`. Use `scripts/resolve.js`; do not trust the share page body. A `/share/forward/<id>` proves the id but not video vs note; fetch detail before download.

## 6. Login state

- `localStorage.HasUserLogin == "1"`
- cookies include `login_time`, `UIFID`, `s_v_web_id`, `bd_ticket_guard_*`
- logged-in pages show the avatar link `/user/self` and no 登录/注册 button

Do not read or store cookie values; only use the boolean and visible UI.

## 7. Favorites (API-first)

Use these endpoints from a logged-in `douyin.com` page; `scripts/collect.js` wraps both.

### Folder list

```
/aweme/v1/web/collects/list/?device_platform=webapp&aid=6383&channel=channel_pc_web&cursor=0&count=20&update_version_code=170400
```

- JSON keys: `collects_list[]`, `cursor`, `has_more`, `status_code`
- Each folder: `collects_id_str`, `collects_name`, `total_number`, `item_type`
- Paginate with `cursor` while `has_more == 1`

### Folder contents

```
/aweme/v1/web/collects/video/list/?device_platform=webapp&aid=6383&channel=channel_pc_web&collects_id=<id>&cursor=0&count=20&update_version_code=170400
```

- JSON keys: `aweme_list[]`, `cursor`, `has_more`, `status_code`
- Each `aweme_list` item is a full aweme detail (author, statistics, video, cover, duration), so one pass yields both the ID list and the metadata
- `images[]` non-empty means a 图文 note; split video and note paths before downloading
- Verified on 「怎么装修」 (`collects_id=7697942441932003108`): 14 pages, **262 items = 172 video + 90 note**; the sidebar `total_number` was 267, so 5 items are not returned (likely deleted/private). Report both counts.
- The last page returned `cursor: 0` with `has_more: 0`; stop on `has_more`, not on a short page.

### DOM fallback

- Folder route: `/user/self?showTab=favorite_collection&showSubTab=favorite_folder`
- Folder contents scroll inside `div.route-scroll-container`, not the window
- End marker: `暂时没有更多了`
- A 2026-12-10 DOM re-test undercounted (68 anchors vs 267) and mixed in recommendations; prefer the API.
