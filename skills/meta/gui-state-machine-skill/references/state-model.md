# State model

## 1. Inventory every state before writing actions

Walk the site once and list what can appear. A useful default inventory:

| Group | States to look for |
|---|---|
| Entry | home, login required, login expired, user-control handoff |
| Read | search results, empty result, load error, note detail, comments partial, unavailable |
| Write | form incomplete, form ready, submitting, published, draft box |
| Limits | soft notice, page limit, site limit, account penalty, captcha |
| Navigation | modal over list, deep-link referer risk, unexpected redirect |
| Unknown | anything not positively identified |

For each state record:

- URL pattern.
- DOM markers (container, button, tab, modal).
- Page-level notice text or toast.
- What must be true before leaving.
- What is forbidden in this state.

If a state in the table cannot be produced by `classify()`, either implement it or remove it from the table. Unreachable states are worse than missing ones because readers trust them.

## 2. Signal layers

Use the cheapest reliable layer first:

1. **URL** — path and query. Good for page class, bad for modal state: a modal can keep the list URL while showing a detail view.
2. **DOM structure** — containers, buttons, editors, captcha iframes. More stable than copy.
3. **Page-level notices** — toast, alert, banner. Collect only visible nodes from `[role="alert"]`, `[class*="toast"]`, `[class*="notice"]`.
4. **Probe booleans** — `captcha`, `note_container`, `login`, `published`, `write_form`, `cards`. Rate/account text is matched by `classify.py`, not by the probe.
5. **Session context** — `prior_state` distinguishes "never logged in" from "session expired mid-task".
6. **Timing** — only to distinguish loading from empty, never to infer intent.
7. **Pixels** — a screenshot. On visually dense pages this is the cheapest first look for layout and region; it is not a source for exact counts, IDs, or long text.

### Content is not chrome

Never scan these for platform penalties:

- note body, title, comments
- card titles in a feed
- sidebar recommendations
- chat messages
- image text

A search for "账号异常" will put that phrase in card titles. A post can discuss captchas. These are content.

Exception: a full-page ban may replace the page and leave only body text. Scan the first lines only when there is **no note container and no feed cards**, or when the URL is a note page. Probe `note_container` and count cards first.

## 3. Precedence

Document one order and implement exactly that order. A safe default:

1. captcha
2. account penalty
3. site rate limit
4. page rate limit
5. login required / expired
6. soft notice
7. published
8. write form / ready
9. note detail / comments partial / unavailable
10. search results / empty / load error
11. home
12. unknown

Penalty and login checks come before content checks: if the page is blocked, its content is irrelevant.

## 4. Confidence

Use three levels:

- **high** — structural marker or explicit platform notice.
- **medium** — one text marker, or a count threshold.
- **low** — URL only, or ambiguous copy.

Low confidence means read-only at most; no writes, no deletion, no retry loops.

## 5. Transition table

Use this shape:

| State | Signals | Confidence | Allowed next | Forbidden | Exit / verify |
|---|---|---|---|---|---|
| S_SEARCH | search URL, ≥1 unique card | high ≥6, medium 1–5 | open ≤3 cards, read first 2–3 screens | pagination, keyword churn | card opens; title matches |
| S_PAGE_LIMIT | visible "操作频繁" notice | high | stop 30 min, one probe | retry, cookie clear, IP change | probe shows normal page |

Rules:

- One primary action per row.
- Forbidden column is not optional. It prevents "helpful" recovery.
- Exit/verify must be observable.
- If two states can both match, precedence decides; document it.

## 6. Contract

The template owns the code; this file owns the concepts. See `assets/templates/classify.py` for `StateResult`, `classify()`, `publish_ready()`, `check_publish_gate()`, `write_receipt()`, `verify_receipt()`, `Budget`, and `CaptchaLog`.

`classify()` must be pure: snapshot text, URL, probe dict in; state out. No browser calls, no sleeps.

Probe contract (raw facts; classification patterns live in `classify.py`):

```js
{
  probe_version, url, page_url, cards, card_links, home, login_labels, write_form,
  note_container, captcha, image_ids, images, notice, upload_text,
  title, body, publish_enabled, publish_visible, button_text, errors
}
```

`notice` is the raw visible toast/alert text. The probe must not decide whether it means an account penalty or a page limit; `classify.py` owns those regexes. The classifier may also accept `prior_state`, `notice_text`, `card_count`, `captcha_count`.

## 7. Common modeling mistakes

- **URL-only state** — modals and overlays keep the list URL.
- **Text-only state** — copy changes with language and experiments.
- **Content false positives** — scanning body text for penalty words.
- **Overlapping states** — both "publish form" and "draft box" match; precedence must be explicit.
- **Unreachable states** — documented but never returned by code.
- **No unknown branch** — the classifier forces a guess.
- **Heuristic defaults that defeat the safety rule** — e.g. "long snapshot means real note", which lets a verbose ban page pass.
