# Action recipes

A recipe is not a full script. It is the smallest sequence that moves one state to a verified next state, plus what to do when verification fails.

`page.*` below is shorthand for the browser adapter; see `references/portability.md` for the contract. It is not a claim that every tool has this exact API.

## Recipe shape

```text
Precondition: state + required facts
Action: one primary action
Wait: render condition, not a fixed human sleep
Verify: observable evidence of success
On failure: stop / one re-probe / hand off
Verified: [verified: YYYY-MM-DD, OS, tool] — or [unverified]
```

Every recipe ends with one of: `ok`, `retry once with new evidence`, `stop`, `hand off`.

## Input forms (one owner)

Accepted forms and their failure states live in `assets/templates/input-template.md`; this section owns only the rules.

Rules:

- Resolve before probing. A failed resolve is a state, not an exception to swallow.
- Never bulk-open links to resolve a list; one page, one action.
- Every column here is a field in `data/schema.md` when the skill stores records; a read-only skill keeps this table as the owner and says so.

Start from `assets/templates/input-template.md`.

## Read actions

### Transport check (any action)

1. If the request failed with no HTTP status, the page reports a load error, or the browser reports offline, classify `S_TRANSPORT` before any limit state.
2. Check `navigator.onLine`, reload once, and confirm whether the machine changed network, VPN, or DNS.
3. Retry once after connectivity is restored. Do not arm a cooldown from a timeout.



### Search

1. Confirm a visible search box (`#id` or placeholder selector with non-zero box).
2. Click, fill, press Enter.
3. Wait for result cards or an explicit empty marker.
4. Snapshot and count unique note ids.
5. If cards = 0 and no empty marker: re-probe once. Do not switch keywords on a blank page.

### Open a result

1. Click the card's snapshot ref.
2. Wait for note content or comments.
3. Snapshot `full_page`; the default snapshot is viewport-only.
4. If the snapshot says content is below the viewport, scroll and snapshot again before concluding it is missing.

### Read comments

1. Snapshot full page.
2. Expand one reply thread per note, using a DOM click on the exact leaf text.
3. Verify the expand text disappeared and a reply appeared.
4. Record partial if it did not.
5. "Load more comments" is pagination, not expansion. Off by default.

### Read a record completely

1. Fetch the detail record; do not stop at HTTP 200.
2. Run `check_record(body, page_text=..., cap=..., marker=...)`: a body shorter than the rendered text by more than a small normalisation margin, at the documented cap, or containing the truncation marker is `R_PARTIAL`. Never store the truncated string as the body.
3. Backfill from the page DOM in the same tab; keep the API title if filenames depend on it.
4. Store `provenance` (`api` / `page_dom` / `manual`), the fetch time, and the marker you saw.
5. An empty body plus an explicit "not available" notice is `R_UNAVAILABLE`; do not confuse it with partial.

## Collections and incremental runs

A skill that keeps a local list is run more than once. Give it a snapshot, a diff, and an outcome code per item. Never re-download or re-report the whole collection because the run is new.

1. Load the previous snapshot; if none, every item is `added` (first run).
2. Copy it to `<data>/_snapshots/<YYYYmmdd-HHmmss>.prev.json` (keep the last N).
3. Fetch a fresh list to `<data>/_snapshots/<YYYYmmdd-HHmmss>.json` with stable IDs only.
4. Diff by stable ID. Never by title, position, or order.
5. Process `added`, plus `kept` items explicitly requested by the user.
6. Report counts per outcome, using the mapping in `state-model.md` §1b: added / downloaded / present / partial / failed.
7. Items that disappeared: mark them in `MANIFEST.csv`. Do not delete local artifacts — removal is a write and needs a gate.
8. Re-running against an unchanged collection must perform zero downloads and zero record writes; snapshot files are expected. If records change, the diff or the store is wrong.

## Write actions

### Publish gate

1. Fill title, body, image; wait for thumbnails.
2. Collect a probe with `probe_version`, URL, title, body, `image_ids` (src or hash, not just a count), `upload_text`, button state, button text, errors.
3. `publish_ready(dom)` returns ready only if every assertion passes.
4. Screenshot, show it, wait for an exact confirmation phrase in a new message. Accept only the site's explicit phrases (for example 确认发布 / 发布吧 / 发吧); reject bare "确认", negations, questions.
5. `write_receipt()` runs `check_publish_gate()` and writes a receipt: content token (title + body + image ids), timestamp, page URL.
6. Click script recomputes the live token, calls `verify_receipt()` (missing/expired/changed/wrong page/used → refuse), then clicks once.
7. Verify `published=true` or a manager entry. If unknown: open the manager. Entry found → success. No entry → stop and ask the user; never click again.

### Delete a draft

1. List every draft: type, title, save time.
2. User names the target.
3. Click the card-level ref, not the first text node named "删除".
4. Confirm the irreversible dialog.
5. Verify the counter returns to zero.

## Native thinking

This is a checklist, not a recipe. For a native app:

- **Observation**: which layer is reliable? API, AX, embedded DOM, window pixels, coordinates. Record what can be read or clicked in the background.
- **State**: add process, permission, window, blocking dialog, external refusal, unknown.
- **Action**: reads may be background; writes need the foreground unless proven. Navigation is not a write.
- **Verify**: read the target list by stable ID; a closed dialog is not success.
- **Lifecycle**: `begin(page)` → task → `park()`; restore the previous app; hold a monitor lock.
- **Permission**: check trust at start; rebuilding a signed helper invalidates the grant.
- **Safety**: preview, confirmation, fingerprint, TTL, audit; external refusal and time window are states.
- **Artifacts**: screenshots are evidence; fixed names or retention; redact account data.

For the full question set, see `references/native-gui.md`.

## Invariants

- **Single-flight**: one page, one action. Parallel tabs cross state.
- **One write per confirmation**: no replay of an old confirmation; receipt expires.
- **Unknown means no**: no retry, no delete, no publish.
- **Budgets**: session minutes, searches, notes, expands, writes/day. Stop when exhausted.
- **Handoff**: login, captcha, account recovery. Hand off, end the round, take over after the user confirms.
- **Random dwell (web with risk control)**: randomize scroll distance and pauses; fixed waits only for render conditions.
- **Native writes**: foreground unless background clicking is proven; stable ID, not row index.
- **Artifact retention**: fixed names or last-N; clean transient screenshots on park.
- **Corrections log**: when an API claim changes, keep the old claim and the correction.
- **Idempotent re-run**: an unchanged input produces no downloads and no record writes; snapshot files are expected.
- **Snapshot before mutate**: back up the previous list snapshot before overwriting it; a diff you cannot re-derive is not a diff.
- **Stable item ID**: the diff key is an ID from the source, never a title.

## Recovery table

Values below are examples from the web case; set per site. Native rows are
separate and do not inherit the web cooldowns.

| State | Action |
|---|---|
| Transport / offline / network changed | pause, check connectivity (`navigator.onLine`, one reload), retry once; do not arm a cooldown |
| Slow request, page still loading | wait once, then re-probe; do not classify as a limit |
| Login required / expired | hand off; after user confirms, take over and re-probe |
| Captcha | hand off; user solves; `n = CaptchaLog(...).record()`; 2nd in a day stops the day, 3rd stops ≥7 days |
| Page limit | stop 30 min; one read-only probe |
| Site limit | stop ≥6h; one probe after cooldown; no cookie/IP/account changes |
| Account penalty | stop ≥7 days; manual review |
| Soft notice | wait 30–60s; one re-probe |
| Empty result | change keyword or sort once |
| Blank page, no empty marker | re-probe once; do not switch keyword |
| Permission denied | hand off; re-grant; re-check at task start |
| App not running / no window | launch once, wait for a window, then classify |
| Blocking modal or warning | classify the dialog first; read it; close only if safe |
| External refusal | record it, close the dialog, stop; no retry |
| Outside time window | stop; do not click a disabled-by-server action |
| Unknown | full-page/window screenshot, ask, or stop |

## Screenshots

Four artifacts, four jobs:

| Artifact | Gives you | Use for |
|---|---|---|
| `page.snapshot({scope:"full_page"})` | structure and text | classification, card counts, comment text |
| `page.screenshot({path})` + `attach_image(path)` | pixels | overlays, layout, images, previews, visual evidence |
| `page.evaluate(probe)` | booleans and facts | captcha, containers, button state, notices |
| window screenshot + OCR/template | pixels + text | native apps with no DOM/AX tree |

### Dense pages: screenshot first

When the page is mostly images, cards, charts, a canvas, a map, or a dashboard:

1. Take one viewport screenshot and attach it.
2. Locate the page and the region or item that matters. Classification still comes from signals, not from the screenshot alone.
3. Only then run the probe or read the snapshot for that target's exact ref, text, or selector.
4. Do not enumerate every node or OCR every element first; that is slower and noisier than one image.

Use screenshot-first for spatial questions ("which card is selected", "is an overlay blocking the button", "is the image actually visible"). Use snapshot/probe-first for exact counts, IDs, and long text.

Stop and capture at decision boundaries:

1. **Write preview.** Before publish/delete/send: screenshot the form or dialog, show it, wait for exact confirmation.
2. **Write result.** After the action: screenshot the success page or manager entry; do not trust a URL flag alone.
3. **Unknown or contradiction.** Snapshot says one thing, DOM another, or no state matches: screenshot, then decide.
4. **Handoff.** Login, captcha, account check: screenshot and show the user; do not describe it from DOM alone.
5. **Visual evidence.** Contract, chat record, product photo, chart: screenshot the exact region and attach it.
6. **No transition.** An action ran but the state did not change: screenshot to find the hidden modal or wrong target.

Do not capture routine scrolling, every comment expand, or the same state repeatedly. One screenshot per decision.

Naming: `<state_dir>/<site>_<state>_<YYYYmmdd-HHMM>.png`, where `state_dir` is a real temp or session directory. Keep the state name in the filename so the session log is readable.

```js
// replace <state_dir> with tempfile.gettempdir() or the session directory
await page.screenshot({ path: "<state_dir>/site_publish_preview_20261208-1140.png" });
```

```python
attach_image("<state_dir>/site_publish_preview_20261208-1140.png")
```

If a screenshot and a snapshot disagree: pixels win for layout, overlays, and whether an image is actually visible; DOM wins for counts and exact text.

## Browser probe

In the generated skill, create one probe as the single owner of selectors. It returns facts, not decisions. The probe schema belongs in that skill; `assets/templates/probe.js` is only an optional shape example.

Then `classify(snapshot, d.url, dom=d)`. Do not keep a second copy of the selectors in recipes; edit the generated skill's probe instead.

## API verification

Every selector/API claim gets:

- date verified, OS, and browser/tool version
- exact call
- error text or observed behavior
- correction row if the claim later changes
- `[unverified]` if it was never run

Do not mix "tested" and "assumed" in the same list.
