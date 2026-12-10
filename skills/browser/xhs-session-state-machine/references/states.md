# State signals and edge cases

Detection order is defined by `scripts/xhs_state.py::classify`; that code is the single source of truth. Order: S5 → S4_ACCOUNT_PENALTY → S4_RATE_LIMITED → S4_PAGE_LIMIT → S0/S6 → S20_LOAD_ERROR → S4_SOFT_NOTICE → S14 → S13A/B (or S15 if the draft panel is visible) → S15 → S8 → S7/S9 → S2/S3/S20 → S1 → S_UNKNOWN.

## S0 / S6 — login

Signals:
- Snapshot contains `button ... name="登录"`, "扫码登录" or "手机号登录".
- URL host is `passport.xiaohongshu.com` or contains `/passport`.
- Mid-session: a login modal appears while the "我" anchor disappears.

Distinguish:
- S0: no working state before the login marker.
- S6: `prior_state` was S1/S2/S7/S9 and now a login marker appears.

Do: `await task.handOff()`, end the round, ask the user to log in. Do not fill phone numbers or scan QR codes.

After the user confirms: `takeOverTaskSpace(spaceId)`, adopt the active tab, re-probe.

## S1 / S11 — home and warm-up

- URL `https://www.xiaohongshu.com/explore`.
- Snapshot has anchor `name="我"` and many note anchors.
- Fresh session or fresh login: no interaction yet.

S11 is a session phase, not a page state; `classify` does not return it. Do: dwell 20–60s; 1–2 scrolls of 250–600px with 0.6–1.5s pauses; then search.

## S2 / S3 / S20 — search results

Count unique note ids from **both** URL forms:
- `/search_result/<id>`
- `/explore/<id>?xsec_token=...`

Never count raw anchors; the snapshot repeats nodes. Dedupe by note id.

- S2: ≥1 unique card. Confidence high at ≥6, medium at 1–5.
- S3: **0 cards AND an explicit empty marker** ("暂无搜索结果", "没有找到相关").
- S20: 0 cards without an empty marker, or with load/skeleton/omitted markers.

Do:
- S2: read the first 2–3 screens, pick ≤3 notes.
- S3: change keyword or sort once; do not reload the same URL; after one retry, stop.
- S20: wait and re-probe once. **Never switch keywords on S20** — a blank/loading page is not an empty result, and keyword churn is a risk signal.

Note: `document.body.innerText` on search pages may show only the footer. Use `page.snapshot()` for content and DOM queries for counts.

## S4 / S4_SOFT_NOTICE / S4_PAGE_LIMIT / S4_RATE_LIMITED / S4_ACCOUNT_PENALTY — rate limits

Account penalty (S4_ACCOUNT_PENALTY): `账号异常|账号存在风险|身份异常|账号受限`.
- Stop all automation ≥7 days. Manual review only.

Site rate limit (S4_RATE_LIMITED): `访问频繁|访问频次异常|请求过于频繁`.
- Stop the session. Cool down ≥6h, counted from the **last** observed signal.
- `访问频次异常` often marks an account-level check. If it returns after the cooldown, escalate to S4_ACCOUNT_PENALTY (L3).
- One read-only probe after the cooldown; if it fails, escalate, do not chain attempts.
- After recovery: 24h read-only; no publish, no draft deletion.

Page limit (S4_PAGE_LIMIT): `操作频繁` on a single action.
- Stop 30 min; one read-only probe. Do not clear cookies or change IP.

Risk text is read from page-level notices (`notice_text` / `dom.notice_text` / probe `notice` and its booleans), never from a note body or comment. Exception: when the page has no note container (`dom.note_container` false, no comment/expand markers) **and** no feed cards, or the URL is a note, the first 40 lines are scanned so a full-page ban ("访问频繁" as body text on `/explore/...`) is not misread as S7. A feed with cards and a page with note content are never scanned: card titles can contain "账号异常" as content.

Soft notice (S4_SOFT_NOTICE): `请稍后再试|网络开小差`.
- Wait 30–60s, one re-probe. Do not switch keywords. Do not cool down the whole session.
- A failed resource is not a rate limit: `加载失败|网络错误|请重试` with zero cards is S20.

Forbidden "recovery" actions: clear cookies, change IP/proxy/VPN, restart the router, switch Wi-Fi/cellular, toggle airplane mode, clear cache/reinstall the app, switch browser profile, switch account, change UA, delete local storage, use the mobile app on the same account during cooldown, delete and repost a note.

## S5 — captcha

Signals:
- DOM: `#captcha`, `iframe[src*="captcha"]`, `[class*="captcha"]` (pass `dom.captcha`).
- Text: "请完成安全验证", "拖动滑块", "按顺序点击".

Do: `await task.handOff()` (try/catch), ask the user to solve it manually. Never script the slider.

Escalation: 1st captcha in 24h → hand off; 2nd → stop automation for the day; 3rd → L3, stop ≥7 days. Wire it: `n = CaptchaLog(...).record()`; pass `captcha_count=n` to `classify`.

## S7 / S8 / S9 — note detail

- URL `/explore/<id>` or `/user/profile/<hex-uid>/<hex-note-id>`.
- Snapshot contains "共 N 条评论" or the note title + body.

Important: `page.snapshot()` is **viewport-only**. For note pages use `page.snapshot({ scope: "full_page" })`, or scroll first. A `[more content below the viewport: ...]` line means nodes are omitted, not absent.

S8 (unavailable) requires a strict phrase: "当前笔记暂时无法浏览", "笔记不存在", "该笔记已删除", "笔记已删除". A bare "已删除" in a comment is not S8. A missing/expired `xsec_token` also looks like S8; record it as "unavailable (token/visibility unknown)" unless the page explicitly says deleted.

S9 (comments partial): `共 N 条评论` exceeds rendered roots, or a `.show-more` reply link exists.
Verified 2026-12-08:
- The first screen renders **10 root threads**; scrolling `.note-scroller` to the bottom auto-loads the next 10. There is no "查看更多评论" button and no comment sort control on web.
- Each load is one comment-page request. `Budget.can_page_comments()` defaults to 2; a 3k-comment note would need hundreds of pages.
- `.show-more` starts as `展开 N 条回复`; one DOM click loads about 5 replies and changes it to `展开更多回复`; it disappears when all replies are loaded. `.reply .count` is the thread's total.
Do:
1. Run `scripts/comment_probe.js`; record roots, total, rendered replies and `show_more`.
2. Read the loaded window. Expand at most one thread by intent, or scroll one extra page; never loop either.
3. Record depth (`roots_loaded/total`, `replies_loaded/reply_count`) and stop.
4. If extraction fails, record "评论区不完整" and move on.

The comment API (`.../v2/comment/page`) requires request signing; an unsigned fetch returned HTTP 406. Do not call it directly. Do not treat the hidden `.reds-alert` template as a page notice; check visibility first.

Clicking a card opens a **modal** over the search page. The URL changes to `/explore/<id>`, but search nodes stay in the DOM. Do not conclude "wrong page" from leftover search nodes.

## S10 — user control

ego reports that the user owns the task space (`ownership === "agentDelegatedToUser"`, or a `stopForUserControl`-style error in older builds).

Do: wait. After the user confirms, `takeOverTaskSpace(spaceId)`, adopt the active tab, re-probe. Do not `finish()` while handing off.

## S12 — referer risk

Pre-action check, not a page state. Before `goto` to a deep search/note URL, prefer in-page navigation: home → search box → card → back. Direct deep links are acceptable only for a single recovery step, never in a loop.

## S13A / S13B / S14 — publish

S13A (form, not ready) vs S13B (ready) is decided by `publish_ready(dom)`:
- `probe_version >= 1` and `page_url` is the publish page (facts must come from the standard probe)
- title non-empty and not the placeholder
- body non-empty (len ≥2) and not the placeholder
- ≥1 image with a real `src` / natural width
- no upload in progress
- the exact "发布" submit button is enabled and visible (not the "发布笔记" nav entry)
- no error text

Without `dom` facts, `classify` always returns S13A. This is deliberate: a URL plus "上传图文" is not readiness. Never hand-write a `dom` dict to force a pass; that is the main bypass.

Confirmation must be an exact publish phrase (确认发布 / 发布吧 / 发吧), after the preview, bound to the preview fingerprint. Bare "确认" is too generic for a publish and is rejected. Negations and questions are rejected.

Do:
1. Fill title/body, upload at least one image, wait for thumbnails.
2. Take a screenshot and show the preview.
3. Require an explicit user confirmation (`write_publish_receipt` runs the gate and writes `/tmp/publish_gate.json`).
4. The click script recomputes the live title/body token, verifies the receipt (≤10 min), then clicks the **snapshot ref** of 发布 once. Missing/expired/changed content aborts.
5. Wait for `published=true` or a note-manager entry with the same title.
6. If neither: check 笔记管理 for duplicates before any retry (`may_retry_publish`).

Publish quirks:
- `#search-input` is zero-sized; the visible search box is `#search-input-ai`.
- The "上传图文" tab may be covered by a span; DOM click the leaf text.
- A DOM click on 发布 may hit a hidden duplicate and do nothing; use `page.click("@ref")`.
- A "图片可以编辑啦" dialog can reappear; dismiss with 我知道了.

S14: URL contains `published=true`; form resets; 笔记管理 shows "审核中" or "已发布". Never click publish twice.

## S15 — draft box

On a `creator.../publish` URL, the draft panel only wins when `dom.draft_panel_visible` is true; otherwise the publish branch runs first. On other URLs, require the draft tabs plus `草稿箱`.

Collect `dom.draft_panel_visible` with the probe in operations §8 before classifying; a publish page with a hidden draft panel must not be read as S15.

- Draft tabs: `图文笔记(N)`, `视频笔记(N)`, `长文笔记(N)`, `播客笔记(N)`.
- Draft card shows "暂无笔记标题" + save time + 编辑 / 删除.

Do:
1. List every draft (type, title, save time) and ask the user which one to delete.
2. Click the card-level ref, not the first text node named "删除".
3. Confirm in the dialog ("草稿删除后不可找回" → 删除).
4. Verify the counter is 0 and the panel says "暂无草稿".

## Signals that are not reliable

- `document.body.innerText` alone on search pages (footer only).
- URL alone for note pages (modal keeps search URL nodes in DOM).
- `text=` click for expand links and tab labels.
- DOM click for primary buttons (may hit hidden duplicates).
- Bare substrings: `/login` in body text, `已删除` in comments, `请稍后再试` from a failed image load.
