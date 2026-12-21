# State model

## 1. Inventory every state before writing actions

Walk the site or app once and list what can appear. A useful default inventory:

| Group | States to look for |
|---|---|
| Input | missing, malformed, short link unresolved, list file unparsable |
| Entry | home, login required, login expired, user-control handoff |
| Read | search results, empty result, load error, note detail, comments partial, unavailable |
| Write | form incomplete, form ready, submitting, published, draft box |
| Limits | soft notice, page limit, site limit, account penalty, captcha |
| Navigation | modal over list, deep-link referer risk, unexpected redirect |
| Environment | offline, network changed, DNS/proxy failure, slow request, browser-reported error |
| Unknown | anything not positively identified |

Native apps add:

| Group | States to look for |
|---|---|
| Process | not running, starting, no window, multiple windows |
| Permission | accessibility denied, screen recording denied, helper not trusted |
| Window | minimized, hidden, occluded, wrong page or tab |
| Blocking | modal, system dialog, warning, confirmation |
| External | closed, rate limited, server refusal |

**Hidden surfaces.** Inventory expand/collapse controls together with the visible list: disclosure chevrons/triangles, `+`/`-` expanders, horizontal `...` overflow, vertical `⋮` kebab, gear/menu buttons, and "More" labels. Open a control only when opening it is read-only—no add, purchase, toggle, save, or navigation into a write form. Leave controls with an unknown or mutating effect unopened and mark them `[unverified]`. Add each revealed surface (menu, filter panel, sub-page) to the state table with its own open signal, separate from the closed state, because it usually keeps the same URL or window. Do not conclude a screen has no such entry until the affordance has been opened and recorded.

For each state record:

- URL pattern, or window/page identity for a native app.
- DOM markers, or accessibility roles / OCR fields / template names.
- Page-level notice text or toast.
- What must be true before leaving.
- What is forbidden in this state.

If a state in the table cannot be produced by `classify()`, either implement it or remove it from the table. Unreachable states are worse than missing ones because readers trust them.

## 1b. Record states (a second table)

Page states say where you are; record states say how complete the fetched item is. A skill that stores items needs both.

| State | Meaning | Signal | Allowed next | Forbidden |
|---|---|---|---|---|
| R_NEW | listed, not fetched | item in the list snapshot; no local record | fetch detail | store as complete; skip without a manifest row |
| R_PARTIAL | fetched but incomplete | truncation marker; DOM holds more text; missing asset/field | backfill, or keep with provenance | mark complete; delete the original |
| R_COMPLETE | body matches the rendered page; required assets present | length/field check against the page; assets exist | store and index | refetch loop; overwrite without a diff |
| R_UNAVAILABLE | deleted, private, or region-blocked | detail 404, empty detail object, explicit notice | record it; do not retry | retry loop; invent an id |
| R_DOWNLOADED | media fetched and verified | non-zero size and magic bytes | index | re-download; index without a size check |

Rules:

- `R_COMPLETE` is never inferred from HTTP 200. Compare with the rendered page or the documented interface cap.
- Every stored record carries `provenance` (`api` / `page_dom` / `manual`) and the fetch time.
- Record states live in the manifest and `data/schema.md`, not in `classify()`; they describe data, not a page.

Recipe outcome labels map to these states:

| Recipe outcome | Record state |
|---|---|
| added | R_NEW |
| downloaded | R_DOWNLOADED |
| present / kept | R_COMPLETE |
| partial | R_PARTIAL |
| failed | R_UNAVAILABLE |


## 2. Signal layers

Use the cheapest reliable layer first:

1. **URL** — path and query. Good for page class, bad for modal state: a modal can keep the list URL while showing a detail view.
2. **DOM structure** — containers, buttons, editors, captcha iframes. More stable than copy.
3. **Page-level notices** — toast, alert, banner. Collect only visible nodes from `[role="alert"]`, `[class*="toast"]`, `[class*="notice"]`.
4. **Probe booleans** — `captcha`, `note_container`, `login`, `published`, `write_form`, `cards`. Rate/account text is matched by `classify.py`, not by the probe.
5. **Session context** — `prior_state` distinguishes "never logged in" from "session expired mid-task".
6. **Timing** — only to distinguish loading from empty, never to infer intent.
7. **Pixels** — a screenshot. On visually dense pages this is the cheapest first look for layout and region; it is not a source for exact counts, IDs, or long text.

### Native signal layers

1. **API/CLI result** — prefer it; the GUI is the fallback.
2. **Accessibility tree** — roles, labels, values. Scope queries to the target process, not screen position.
3. **Embedded DOM** — only if the app embeds a browser.
4. **Window pixels** — OCR text with confidence, template scores. An empty AX tree makes this the primary layer.
5. **Coordinates** — last resort; writes need a gate and the foreground.

An empty accessibility tree is a fact, not a failure. Record it and fall back. A fuzzy OCR read is evidence, not a state; a missing template is unknown, not "button absent".

### Content is not chrome

Never scan these for platform penalties:

- note body, title, comments
- card titles in a feed
- sidebar recommendations
- chat messages
- image text

A search for "账号异常" will put that phrase in card titles. A post can discuss captchas. These are content.

Exception: a full-page ban may replace the page and leave only body text. Scan the first lines only when there is **no note container and no feed cards**. Probe `note_container` and count cards first.

## 3. Precedence

Document one order and implement exactly that order. A safe default:

0. environment / transport — offline, `ERR_NETWORK_CHANGED`, DNS or proxy failure, a request with no HTTP status and no page notice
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

A failure with no platform evidence is transport until proven otherwise; the check order is in `references/recipes.md` (Transport check). Only an explicit 403/429 or a visible limit notice is a limit state.

For native apps, put process and blocking dialogs first: app not running/no window → permission denied → login/locked → modal/warning → external refusal → content. A modal blocks the window behind it.

## 4. Confidence

Use three levels:

- **high** — structural marker or explicit platform notice.
- **medium** — one text marker, or a count threshold.
- **low** — URL only, ambiguous copy, or coordinates/template only.

Low confidence means read-only at most; no writes, no deletion, no retry loops. For native apps: a structural AX marker is high; one OCR field is medium; a template score or coordinate guess is low.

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

The web template owns the code; this file owns the concepts. For native, the adapter owns the mechanics; the state model is the same. See `assets/templates/classify.py` for the web example.

`classify()` must be pure: snapshot text, URL, probe dict in; state out. No browser calls, no sleeps. A native adapter returns an `Observation` (window, AX, OCR/template, notices, focus) and the same classifier decides.

The probe schema lives in `references/portability.md` §1. `notice` is the raw visible toast/alert text. The probe must not decide whether it means an account penalty or a page limit; `classify.py` owns those regexes. The classifier may also accept `prior_state`, `notice_text`, `card_count`, `captcha_count`.

## 7. Common modeling mistakes

- **URL-only state** — modals and overlays keep the list URL.
- **Text-only state** — copy changes with language and experiments.
- **Content false positives** — scanning body text for penalty words.
- **Overlapping states** — both "publish form" and "draft box" match; precedence must be explicit.
- **Unreachable states** — documented but never returned by code.
- **No unknown branch** — the classifier forces a guess.
- **Heuristic defaults that defeat the safety rule** — e.g. "long snapshot means real note", which lets a verbose ban page pass.
- **Assuming a DOM or AX tree exists** — a native app may expose neither; record the fallback.
- **OCR failure as a state** — a fuzzy read is evidence, not a page condition.
- **Row index as identity** — rows move; select by stable ID.
- **Closed dialog as success** — read the target list or result state.
- **Screenshots that accumulate** — fixed names or retention, clean on park.
- **Timeout treated as a limit** — socket, DNS, and proxy failures are transport; check the environment before any penalty.
- **Truncated body stored as complete** — a 200 with a short body is `R_PARTIAL`; compare with the rendered page.
- **Whole collection re-downloaded** — diff by stable ID and keep snapshots before mutating.
- **Unmarked environment** — a behavior claim without OS/tool is a hypothesis, not a fact.
