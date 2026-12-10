# Tested ego-browser recipes

Verified against ego-lite v2.2.1 (CLI 0.6.4.31), site state 2026-12-08. Re-verify selectors after site updates.

## 0. Session lifecycle

```js
// First script: keep the numeric space id
const task = await taskSpace("xhs research");
console.log(task.spaceId);

// Later scripts: reuse the id (do not create a second space)
const task = await taskSpace(7);
const page = task.page("p1");
```

Each `ego-browser nodejs` call is a new process. Re-fetch `task`/`page` every script. Write the numeric `spaceId` into `session.md` so a later or recovered session can reuse it. End a finished task with `await task.finish({ keep: ["p1"] })`; do not finish while handing off.

Hand off with a fallback:

```js
try {
  await task.handOff();
  console.log("handed off");
} catch (e) {
  console.log("handOff failed:", e.message, "spaceId:", task.spaceId);
}
// stop here: do not continue the flow
```

## 1. Probe state

```js
const d = await page.evaluate(() => {
  const ids = new Set([...document.querySelectorAll('a[href*="/search_result/"], a[href*="/explore/"]')]
    .map(a => (a.href.match(/\/(?:search_result|explore)\/([0-9a-f]{16,32})/) || [])[1])
    .filter(Boolean));
  const notices = [...document.querySelectorAll('[role="alert"],[class*="toast"],[class*="notice"]')]
    .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
    .map(e => (e.innerText || '').trim()).filter(Boolean).join(' | ');
  return {
    url: location.href, title: document.title, cards: ids.size,
    loginBtn: [...document.querySelectorAll('button,div,span,a')].some(e => (e.innerText||'').trim() === '登录'),
    me: [...document.querySelectorAll('a,span,div')].some(e => (e.innerText||'').trim() === '我'),
    captcha: !!document.querySelector('#captcha, iframe[src*="captcha"]'),
    note_container: !!document.querySelector('#noteContainer, .note-content, [class*="note-content"], [class*="note-detail"]'),
    notice: notices,
    account_penalty: /账号异常|账号受限|身份异常/.test(notices),
    rate: /操作频繁/.test(notices),
    rate_scope: /访问频繁|访问频次异常|请求过于频繁/.test(notices) ? 'site'
              : (/操作频繁/.test(notices) ? 'page' : ''),
    soft: /请稍后再试|网络开小差/.test(notices)
  };
});
```

Booleans come from toast/notice nodes only, never from `document.body.innerText`: a note that says "账号异常怎么办" must not stop the session. `note_container` is what separates a real note from a full-page ban whose only text is "访问频繁". Pass the whole probe to `classify`:

```python
r = classify(snap, d["url"], dom=d, captcha_count=cap_count)
```
where `cap_count` comes from `CaptchaLog` (see §9).

## 2. Warm-up

Waits in this section are deliberate dwell (human rhythm), not render waits.

```js
for (let i = 0; i < 2; i++) {
  const dy = 250 + Math.floor(Math.random() * 350);
  await page.mouse.wheel(0, dy);
  await page.waitForTimeout(600 + Math.floor(Math.random() * 900));
}
await page.waitForTimeout(1500);
```

## 3. Search

The visible box is `#search-input-ai`; `#search-input` is zero-sized. Check a non-zero bounding box before filling, and keep a fallback.

```js
const target = await page.evaluate(() => {
  const cands = [document.querySelector('#search-input-ai'), document.querySelector('input[placeholder*="搜索"]')];
  for (const el of cands) {
    if (!el) continue;
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return el.id ? '#' + el.id : 'input[placeholder*="搜索"]';
  }
  return null;
});
if (!target) throw new Error('search box not found; do not deep-link, hand off instead');

await page.click(target);
await page.waitForTimeout(300);   // dwell after focus
await page.fill(target, keyword);
await page.waitForTimeout(600);
await page.press(target, 'Enter');
await page.waitForSelector('a[href*="/search_result/"], a[href*="/explore/"]', { timeout: 15000 }).catch(() => {});
```

If the search box cannot be found, hand off or stop. Do not fall back to a direct `?keyword=` deep link in a loop.

## 4. Read results from a snapshot

The snapshot is the reliable view; `innerText` may show only the footer.

```js
const snap = await page.snapshot();
console.log(snap);
```

Python parsing:

```python
import sys
sys.path.insert(0, "<SKILL PATH>/scripts")  # 替换为包含 SKILL.md 的目录
from xhs_state import extract_note_links
notes = extract_note_links(snap)   # dedupes by note id, supports /search_result/ and /explore/
```

Click a card by its snapshot ref: `await page.click("@61")`.

## 5. Open a note and return

```js
await page.click("@<ref>");
await page.waitForSelector('.note-content, [class*="note-content"], [class*="comment"]',
  { timeout: 15000 }).catch(() => {});
const snap = await page.snapshot({ scope: "full_page" });   // default is viewport-only
```

If the snapshot ends with `[more content below the viewport: ...]`, scroll and snapshot again before concluding content is missing.

Return without a direct deep-link jump:

```js
// Prefer the modal close button (find its ref in the snapshot).
// Fallback: history.back() inside try/catch.
try {
  await page.evaluate(() => history.back());
} catch (e) {
  console.log("history.back failed:", e.message);
}
await page.waitForSelector('a[href*="/search_result/"], a[href*="/explore/"]',
  { timeout: 15000 }).catch(() => {});
const url = await page.url();
```

`page.goBack()` does not exist in ego-lite v2.2.1. Use the modal close button or `history.back()` in try/catch, then verify the URL; a blind retry may go back twice.

## 6. Read comments (verified 2026-12-08)

Comment structure on a note detail page:

- `.note-scroller` is the scroll container; the window does not scroll the comments.
- `.comments-container > .total` holds `共 N 条评论`.
- `.parent-comment` is one root thread: root `.comment-item`, optional `.reply-container`, `.show-more`.
- `.comment-item-sub` inside `.reply-container` is a rendered reply.
- Root fields: `.author .name`, `.content .note-text`, `.info .date span:first-child`,
  `.info .date .location`, `.interactions .like .count`, `.reply .count`.
- `id="comment-<id>"` carries the comment id; `.author .name[data-user-id]` the author id.
- Image comments have `.content img` and often empty `.note-text`.
- `@点点` AI summaries appear as ordinary comments; they are grade D until checked.

Extraction (preferred):

```bash
# Put the space name or numeric id in /tmp/xhs_space.txt.
cd "<SKILL PATH>"
ego-browser nodejs < scripts/comment_probe.js
```

The script does not scroll or click. It writes `/tmp/xhs_comments.json` (0600) with
`noteId`, `commentTotal`, `commentRoots`, `renderedItems`, `scroll`, `loading`,
`hasMoreReplies`, `hiddenAlertVisible`, and `threads[]` (root + rendered replies + `show_more`).

Python:

```python
from xhs_state import comment_stats, comment_digest, comment_reply_digest, comment_rows
print(comment_stats(data)); print(comment_digest(data, top=10)); print(comment_reply_digest(data, top=5))
```

Pagination (verified):

- The first screen renders 10 root threads (plus up to 2 preview replies each).
- Scrolling `.note-scroller` to its bottom auto-loads the next 10 roots; there is no
  "查看更多评论" button and no comment sort control on the web version.
- Each load is one comment-page request. `Budget.can_page_comments()` defaults to 2 pages
  per session. A 3,149-comment note would need ~315 pages; never attempt that.

```js
const box = await page.evaluate(() => {
  const sc = document.querySelector('.note-scroller');
  const r = sc.getBoundingClientRect();
  return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
});
await page.mouse.move(box.x, box.y);
await page.mouse.wheel(0, 900);          // repeat until bottom, human-paced
await page.waitForTimeout(2500);
// verify: .parent-comment count increased, and .note-scroller.scrollHeight grew
```

Reply expansion (verified):

- `.show-more` text is `展开 N 条回复`, then `展开更多回复` after the first click,
  and disappears when all replies are loaded.
- One click loads about 5 replies. A 359-reply thread needs ~72 clicks; do not exhaust it.
- `.reply .count` is the total reply count; keep `reply_count` and a note that the subset is partial.

```js
await page.evaluate(() => {
  const el = [...document.querySelectorAll('.parent-comment .show-more')]
    .find(e => /^展开( \d+ 条回复|更多回复)$/.test((e.textContent || '').trim()));
  if (el) el.click();
});
```

Do not call the comment API directly:

- `GET https://edith.xiaohongshu.com/api/sns/web/v2/comment/page?note_id=...` exists in
  `performance` entries, but an unsigned fetch returned **HTTP 406**. It needs request
  signing. Use the DOM; the same comments are already rendered.

Edge cases:

- Hidden `.reds-alert` ("我要申诉" / "我知道了") is always in the DOM with
  `display:none`. Check `getBoundingClientRect()` before treating it as a notice.
- Image-only comments have no text; record `[图片评论]` and the image count, not an empty string.
- `点赞` state is not read here. Do not click like/reply; those are writes with their own gate.

## 7. Publish a note (gated, two scripts)

**Script A — prepare and verify (no click).**

```js
await page.goto("https://creator.xiaohongshu.com/publish/publish", { timeout: 45000 });
await page.waitForSelector("#search-input, textarea, input[type=file]", { timeout: 15000 });
await page.evaluate(() => {
  const el = [...document.querySelectorAll('*')].find(
    e => e.childElementCount === 0 && (e.textContent||'').trim() === '上传图文');
  if (el) el.click();
});
await page.waitForSelector("input.upload-input", { state: "attached", timeout: 10000 });
await page.evaluate(() => {
  const b = [...document.querySelectorAll('button')].find(e => (e.textContent||'').trim() === '我知道了');
  if (b) b.click();
});

await page.setInputFiles("input.upload-input", "/tmp/card.png");
await page.waitForSelector('[class*="img-container"] img, .img-item img', { timeout: 20000 });

await page.fill("@<title-ref>", title);
await page.fill("@<body-ref>", body);
await page.waitForFunction(() => {
  const t = document.querySelector('input[placeholder="填写标题会有更多赞哦"]');
  return t && t.value.trim().length > 0;
}, undefined, { timeout: 5000 });

const dom = await page.evaluate(() => {
  const titleEl = document.querySelector('input[placeholder="填写标题会有更多赞哦"]');
  const editors = [...document.querySelectorAll('[contenteditable="true"]')]
    .filter(e => !e.closest('input') && (e.innerText || '').trim().length > 0);
  const imgs = [...document.querySelectorAll('[class*="img-container"] img, .img-item img')]
    .filter(i => i.src && i.naturalWidth > 0);
  const btns = [...document.querySelectorAll('button')].filter(b => (b.textContent||'').trim() === '发布');
  const btn = btns[btns.length - 1];
  const r = btn?.getBoundingClientRect();
  return {
    probe_version: 1,
    page_url: location.href,
    title: (titleEl?.value || '').trim(),
    body: (editors[editors.length - 1]?.innerText || '').trim(),
    images: imgs.length,
    uploading: /上传中|处理中/.test(document.body.innerText || ''),
    publish_enabled: !!btn && !btn.disabled
      && btn.getAttribute('aria-disabled') !== 'true'
      && !/disabled/.test(btn.className || '')
      && getComputedStyle(btn).pointerEvents !== 'none',
    publish_visible: !!r && r.width > 0 && r.height > 0,
    button_text: (btn?.textContent || '').trim(),
    errors: [...document.querySelectorAll('[class*="error"], [class*="warn"]')]
      .map(e => (e.innerText || '').trim()).filter(Boolean)
  };
});
console.log(JSON.stringify(dom));
await page.screenshot({ path: "/tmp/publish_preview.png" });
```

**Gate (Python) + receipt.** Run after the user's exact confirmation. This writes a cross-process receipt that Script B verifies against the live form.

```python
import os, time
from xhs_state import write_publish_receipt, preview_token
preview_ts = os.path.getmtime("/tmp/publish_preview.png")   # screenshot mtime
confirm_ts = time.time()                                    # when the confirmation arrived
tok = preview_token(dom["title"], dom["body"])
write_publish_receipt("/tmp/publish_gate.json", dom, user_text, preview_shown,
                      preview_ts=preview_ts, confirm_ts=confirm_ts,
                      shown_token=tok, expected_token=tok)
```

**Script B — verify the receipt in the same process, then click once.**

```js
const fs = require('fs');
const crypto = require('crypto');
const cur = await page.evaluate(() => ({
  title: (document.querySelector('input[placeholder="填写标题会有更多赞哦"]')?.value || '').trim(),
  body: ([...document.querySelectorAll('[contenteditable="true"]')]
    .filter(e => !e.closest('input') && (e.innerText || '').trim()).pop()?.innerText || '').trim()
}));
const receipt = JSON.parse(fs.readFileSync('/tmp/publish_gate.json', 'utf8'));
const token = crypto.createHash('sha256').update(cur.title + "\n" + cur.body).digest('hex').slice(0, 12);
if (Date.now() / 1000 - receipt.ts > 600) throw new Error('publish receipt expired');
const curUrl = await page.url();
if (receipt.page_url && receipt.page_url !== curUrl) throw new Error('receipt is for a different page');
if (token !== receipt.token) throw new Error('content changed after the gate');
await page.click("@<publish-ref>");
await page.waitForURL(/published=true/, { timeout: 20000 }).catch(() => {});
const url = await page.url();
```

Missing receipt, expired receipt, or changed title/body all abort before the click. There is no "skip the gate" path.

Success: URL contains `published=true`. If not, open 笔记管理, explicitly confirm it loaded, and check for a duplicate before any retry. Unknown means no retry.

Publish quirks:
- `#search-input` is zero-sized; the visible search box is `#search-input-ai`.
- The "上传图文" tab may be covered by a span; DOM click the leaf text.
- A DOM click on 发布 may hit a hidden duplicate and do nothing; use `page.click("@ref")`.
- A "图片可以编辑啦" dialog can reappear; dismiss with 我知道了.
- Never hand-write the `dom` dict; it must come from the probe above (`probe_version=1`).

## 8. Delete a draft (targeted)

Collect the panel flag before classifying, so a publish page with a hidden draft panel is not misread:

```js
const draftPanel = await page.evaluate(() => [...document.querySelectorAll('[class*="draft"]')]
  .some(e => {
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && /草稿箱/.test(e.innerText || '');
  }));
// classify(..., dom={draft_panel_visible: draftPanel})
```

1. Open 草稿箱 and the correct type tab (`图文笔记(N)` etc.).
2. Snapshot the list and show the user each draft: type, title ("暂无笔记标题" if empty), save time.
3. After the user names the target, click that card's ref, then its 删除 control.
4. Confirm "草稿删除后不可找回" → 删除.
5. Verify `草稿箱(0)` / "暂无草稿".

Do not click the first leaf text "删除" on the page; multi-draft lists make that ambiguous.

## 9. Recovery

| Situation | Action |
|---|---|
| Login required / expired | `await task.handOff()`; after user confirms, `takeOverTaskSpace(spaceId)`, adopt active tab |
| Captcha | `await task.handOff()`; user solves; `n = CaptchaLog(...).record()`; pass `captcha_count=n`; n≥2 stop today, n≥3 stop ≥7 days |
| Page rate limit (`操作频繁`) | Stop 30 min; one read-only probe |
| Site rate limit (`访问频繁/访问频次异常`) | Stop ≥6h; no cookie/IP/account changes |
| Account penalty (`账号异常/账号受限`) | Stop all automation ≥7 days; manual review |
| Soft notice | Wait 30–60s; one re-probe |
| Empty search (S3) | Change keyword/sort once |
| 0 cards without empty marker (S20) | Re-probe once; do not switch keyword |

## 10. API quirks (ego-lite v2.2.x)

| Assertion | Verified | Evidence |
|---|---|---|
| `page.locator()` missing | 2026-12-07 | `TypeError: page.locator is not a function` |
| `page.goBack()` missing | 2026-12-07 | `TypeError: page.goBack is not a function`; an earlier revision wrongly listed it as available — this row is the correction |
| `snapshot()` is viewport-only | 2026-12-07 | `[more content below the viewport]` until `{scope:"full_page"}` |
| DOM click hits hidden duplicates | 2026-12-07 | 发布 did nothing; `page.click("@ref")` worked |
| `page.press(selector, chord)` | 2026-12-07 | single-arg form throws |

- `page.locator()` does **not** exist. Use `click/fill/press/waitForSelector` with selectors, or snapshot refs (`@12`).
- `page.press(selector, chord)`, not `press(chord)`.
- Buttons: prefer `page.click("@ref")`; DOM click can hit hidden duplicates.
- Text nodes (expand links, tab labels): DOM click on the leaf element.
- `page.snapshot()` is viewport-only; use `{ scope: "full_page" }` for long pages.
- `page.fill` works on contenteditable and textareas; `page.keyboard.type` is available for human-like typing.
