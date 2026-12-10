---
name: xhs-session-state-machine
description: Operate Xiaohongshu (xiaohongshu.com) with ego-browser as a state machine. Detect the current page state (login, home, search results, note detail, rate limit, captcha, publish form, draft box) from a snapshot and choose the next safe action. Use when searching notes, reading comments, publishing or deleting drafts on Xiaohongshu, and especially when avoiding risk control or recovering from login, verification and rate-limit states.
---

# XHS Session State Machine

Goal: finish a Xiaohongshu task without triggering risk control, and stop cleanly when the page is not in a safe state.

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## Core principles

1. **Real browser, no spoofing.** ego-browser is already a real Chromium with the user's profile. Do not override UA, inject JS, or fake fingerprints.
2. **Single-flight.** One page (`p1`), one browser action at a time. Never run parallel ego-browser calls on the same page.
3. **Human rhythm.** Random scroll distance and randomized dwell; do not add fixed "human-timing" sleeps. Fixed waits are only for render conditions (`waitForSelector`, `waitForURL`).
4. **Budgeted session.** Count searches, notes, comment pages, expansion clicks and minutes; stop when the budget is spent instead of retrying.
5. **Stop on suspicion.** Captcha, login wall, hard rate-limit text, or user takeover: hand off and stop. Never retry the same URL immediately.
6. **Gate every write.** Publish, delete, follow, like, comment: explicit user confirmation each time. Publish additionally requires a preview and a single-click rule.

## State table

`classify()` is the single source of truth. States marked *manual* are not returned by `classify`; handle them in the wrapper.

| State | Typical signal | Action |
|---|---|---|
| S0_LOGIN_REQUIRED | "登录" button / login modal | `task.handOff()`, ask user to log in |
| S1_HOME_OK | `/explore`, anchor "我", cards | Warm up 20–60s, 1–2 scrolls |
| S2_SEARCH_OK | `/search_result`, ≥1 unique card | Read 2–3 screens, pick ≤3 |
| S3_SEARCH_EMPTY | 0 cards **and** "暂无搜索结果" | Change keyword/sort once |
| S4_RATE_LIMITED | Site-wide "访问频繁/访问频次异常" | Stop ≥6h; no cookie/IP/account changes |
| S4_ACCOUNT_PENALTY | "账号异常/账号受限/身份异常" | Stop all automation ≥7 days; manual review |
| S4_PAGE_LIMIT | Single-page "操作频繁" | Stop 30 min; one probe; no cookie/IP changes |
| S4_SOFT_NOTICE | "请稍后再试/网络开小差" | Wait 30–60s, one re-probe only |
| S5_CAPTCHA | captcha DOM/iframe/text | Hand off; 2nd/24h stops the day, 3rd = L3 |
| S6_LOGIN_EXPIRED | Login marker after a working state | `task.handOff()`, user logs in |
| S7_NOTE_OK | `/explore/<id>`, comments loaded | Full-page snapshot, ≤1 expand |
| S8_NOTE_UNAVAILABLE | "当前笔记暂时无法浏览" etc. | Check token, record, skip |
| S9_COMMENTS_PARTIAL | Comment count > rendered roots, or a collapsed reply thread | Read the loaded window; page ≤1 more by intent, expand ≤1 thread |
| S10_USER_CONTROL* | ego says user owns the space | Wait; takeOverTaskSpace + adopt |
| S11_WARMUP_NEEDED* | Session phase, not a page | Dwell and scroll before search |
| S12_REFERER_RISK* | About to `goto` a deep URL | Prefer search → card → back |
| S13A_PUBLISH_FORM | Publish page, assertions not met | Fill title/body/image, verify preview |
| S13B_PUBLISH_READY | All publish assertions pass | Preview + explicit confirm, one click |
| S14_PUBLISHED | `published=true` | Verify in note manager; never re-click |
| S15_DRAFT_BOX | Draft tabs "图文笔记(N)" | Delete only on user instruction |
| S20_LOAD_ERROR | 0 cards, no empty marker | Re-probe once, then stop; do not switch keyword |
| S_UNKNOWN | Anything else | Full-page snapshot, inspect |

## Publish gate

`classify` returns **S13B only when explicit DOM facts pass**; without them it returns S13A. The `dom` dict must come from the standard probe (`probe_version >= 1`, `page_url`), not be hand-written to force a pass.

```python
from xhs_state import write_publish_receipt, preview_token, may_retry_publish
write_publish_receipt("/tmp/publish_gate.json", dom, user_text, preview_shown,
                      preview_ts=preview_ts, confirm_ts=confirm_ts,
                      shown_token=preview_token(dom["title"], dom["body"]),
                      expected_token=preview_token(dom["title"], dom["body"]))
retry = may_retry_publish(published, note_manager_checked, note_manager_has_title)
```

`preview_shown` is True only after the screenshot was actually shown to the user; never hard-code it. Timestamps and both tokens are required: an opt-in check is not a gate. `write_publish_receipt` runs the gate and writes a receipt; the click script must recompute the live title/body token and verify the receipt (≤10 min old). Missing, expired, or changed → no click.

Rules:
- Required facts: probe_version, publish URL, title (not the placeholder), body (not the placeholder, len ≥2), ≥1 non-empty image, no upload in progress, the submit button with exact text "发布" enabled and visible, no errors.
- Show a screenshot and require **exact** confirmation: one of 确认发布 / 发布吧 / 发吧; the preview must be ≤30 minutes old. A bare "确认" is too generic for a publish and is rejected. Negations and questions ("先不要确认发布", "确认一下…先别发") must be rejected. Bind the confirmation to the preview content fingerprint and require it after the screenshot.
- Click publish **once** (snapshot ref, not DOM click). Then wait for `published=true` or a note-manager entry with the same title.
- If neither appears: open 笔记管理, explicitly confirm it loaded (`note_manager_checked=True`), and check for duplicates. Unknown means no retry.
- Frequency: ≤1 note/day and no same-topic repost within 8h. `PublishLog` records this; it is an operator rule, not enforced by `classify`.

## Session budget (defaults)

| Item | Default |
|---|---|
| Searches per session | 2 |
| Notes opened per session | 3 |
| Comment expansion clicks | 2 per session, ≥20s apart (≈5 replies per click) |
| Comment pages | 2 per session (10 roots per page; auto-load at scroll bottom) |
| Gap between searches | 60–120s random |
| Gap between notes | 20–60s random |
| Session length | ≤15 min |
| Same keyword per 24h | ≤2 (`KeywordLedger`) |
| Publish frequency | ≤1/day, same topic ≥8h (`PublishLog`) |

`Budget` enforces searches, notes, expansions, time and the sampled gaps. `KeywordLedger` covers 24h keyword dedupe and `PublishLog` covers publish frequency. Navigation count and scroll count remain operator rules.

When the budget is exhausted: stop, write down what is missing, and wait for a new session.

## Session lifecycle

```js
// First script of a task: keep the numeric space id
const task = await taskSpace("xhs research");
console.log(task.spaceId);

// Later scripts: reuse it; do not create a new space
const task = await taskSpace(7);
const page = task.page("p1");

// Done with the task
await task.finish({ keep: ["p1"] });
```

- Every `ego-browser nodejs` call is a new process: re-fetch `task` and `page` in each script.
- On login/captcha: `await task.handOff()`, end the round, explain what the user should do. Do not `finish()`.
- After the user confirms: `const task = await takeOverTaskSpace(7);` then adopt the active tab:

```js
const task = await takeOverTaskSpace(7);
const tab = (await task.tabs()).find(t => t.active) ?? (await task.tabs())[0];
const page = tab.label ? task.page(tab.label) : await task.adopt(tab.page);
```

## Hard rules

- Never automate login, SMS, slider or point-select captcha.
- Never click "发布" without a preview and explicit user confirmation.
- Never retry a rate-limited or captcha page; that turns a warning into a block.
- Never clear cookies, change IP/proxy, switch device or account to "recover" from a limit.
- Never open more than one note at a time; return to the search page before the next.
- Comment mining: run `scripts/comment_probe.js`; it extracts the loaded threads and writes `/tmp/xhs_comments.json` (0600). Do not parse the snapshot for comments.
- Comments live in `.note-scroller`, not the page body. Reaching its bottom auto-loads ~10 more root comments (one comment page). Count each load against the budget; deep pagination (3159 comments = 315 pages) is never a goal.
- Reply threads are collapsed behind `.show-more` (`展开 N 条回复`). One click loads about 5 replies; the text becomes `展开更多回复` until the thread ends. Record `reply .count` as the total and keep the loaded subset.
- Never fetch `edith.xiaohongshu.com/api/sns/web/v2/comment/page` directly. It needs request signing; an unsigned fetch returned HTTP 406 in testing. The DOM already holds the same data.
- AI summary panels ("点点") are generated summaries: grade D until the cited originals are checked.
- Wrap `task.handOff()` in try/catch. If it throws, keep the space, write `spaceId` to `session.md`, and stop; never continue the flow.
- Rate/account/captcha text comes from page-level notices (`notice_text` / `dom.notice_text`). Never scan a note body or comments: a post saying "账号异常怎么办" is content, not a platform penalty. The one exception is a page with no note container **and no feed cards** (a full-page ban, or a note URL), where the first 40 lines are scanned; probe `note_container` to tell the two apart. A feed with cards is never scanned.
- Unknown means no: no retry, no draft deletion, no write action unless the state is positively confirmed.

## Quick recipes

Details and edge cases: `references/operations.md`.

```js
// Probe (pass the result to classify as `dom`)
const d = await page.evaluate(() => {
  const notices = [...document.querySelectorAll('[role="alert"],[class*="toast"],[class*="notice"]')]
    .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
    .map(e => (e.innerText || '').trim()).filter(Boolean).join(' | ');
  return {
    url: location.href, title: document.title,
    cards: new Set([...document.querySelectorAll('a[href*="/search_result/"], a[href*="/explore/"]')]
      .map(a => (a.href.match(/\/(?:search_result|explore)\/([0-9a-f]{16,32})/) || [])[1]).filter(Boolean)).size,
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

Do not replace this with `document.body.innerText` checks: a search for "账号异常" would match a card title.

```js
// Search: visible box is #search-input-ai; check a non-zero box before filling
const box = await page.evaluate(() => {
  const el = document.querySelector('#search-input-ai') || document.querySelector('input[placeholder*="搜索"]');
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return r.width > 0 && r.height > 0 ? el.id || 'fallback' : null;
});
```

```js
// Note: full_page snapshot (default snapshot is viewport-only)
const snap = await page.snapshot({ scope: "full_page" });
```

```js
// Expand one reply thread: one click loads about 5 replies.
const clicked = await page.evaluate(() => {
  const el = [...document.querySelectorAll('.parent-comment .show-more')]
    .find(e => /^展开( \d+ 条回复|更多回复)$/.test((e.textContent || '').trim()));
  if (!el) return false;
  el.click();
  return true;
});
```

Comment probe (read-only; writes `/tmp/xhs_comments.json`, mode 0600):

```js
// Put the ego space name or numeric id in /tmp/xhs_space.txt (or set XHS_SPACE).
// cd "<SKILL PATH>" && ego-browser nodejs < scripts/comment_probe.js
```

```python
import json
from xhs_state import comment_stats, comment_digest, comment_reply_digest
data = json.load(open("/tmp/xhs_comments.json"))
print(comment_stats(data))
for c in comment_digest(data, top=10):
    print(c["likes"], c["author"], c["content"][:80], c["replies"])
for c in comment_reply_digest(data, top=5):
    print("reply", c["likes"], c["author"], c["content"][:80])
```

## Output

Write results to a file in the working directory, not just chat:

- `notes.jsonl`: one row per note — `note_id, url, title, author, likes, comment_count, excerpts, evidence_grade, commercial_tag, date, state, skip_reason`.
- `comments.jsonl`: one row per loaded comment — `note_id, comment_id, parent_id, depth, author, content, likes, date, location, images` (use `comment_rows`).
- `session.md`: `spaceId`, keywords searched, notes opened, expansions, elapsed time, budget used, blocked states, captcha/publish log paths.
- Logs: `keywords.jsonl`, `captchas.jsonl`, `publishes.jsonl` (paths are operator-chosen).
- Record S8 as "unavailable (token/visibility unknown)" unless the page explicitly says deleted.

## Evidence grading

Two axes, always both:

- Source: **A** first-hand (official notice, original post, reproducible test) / **B** verifiable second-hand (specific, dated, with details) / **C** single unverified UGC / **D** anonymous, repost, AI summary.
- Commercial: **ⓐ** no commercial interest / **ⓑ** suspected soft ad / **ⓒ** declared sponsorship.
- Add date and sample size `n`. Same text+image across accounts = repost, downgrade.

## Helper

```python
import sys
sys.path.insert(0, "<SKILL PATH>/scripts")  # 替换为包含 SKILL.md 的目录
from xhs_state import (classify, Budget, KeywordLedger, CaptchaLog, PublishLog,
                       publish_ready, publish_confirmed, preview_token,
                       check_publish_gate, write_publish_receipt,
                       verify_publish_receipt, may_retry_publish)
cap_n = CaptchaLog("/tmp/xhs_captcha.jsonl").record()   # only when a captcha is seen
r = classify(snapshot, url, dom=dom, prior_state=prior, captcha_count=cap_n)
print(r.state, r.signals, r.action)
```

`classify` returns a `StateResult` (`.state/.confidence/.signals/.action`, `.as_dict()`).

## Not covered (state explicitly)

Rejected/appealed notes, product/shopping notes, video and live notes, notifications and DMs, profile feed browsing (opening a note from a profile URL is supported), search filters and pagination, multi-account switching, creator analytics, and full comment crawls beyond two pages. Treat them as `S_UNKNOWN` and ask before proceeding.

## References

- `references/states.md` — full detection signals, ordering and edge cases
- `references/operations.md` — tested ego-browser recipes (search, note, publish, draft, handOff)
- `references/risk-control.md` — why these rules exist (three write-ups + field tests)
