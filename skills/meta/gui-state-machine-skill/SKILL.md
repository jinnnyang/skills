---
name: gui-state-machine-skill
description: Build skills that operate a website through GUI state transitions instead of fixed step scripts. Use when turning a site workflow (search, read, publish, delete, login, captcha, rate limits) into a reusable state machine — inventory page states, define observable signals, map allowed transitions, write action recipes, set safety invariants, and validate with real snapshots plus adversarial review.
---

# GUI State Machine Skill

Goal: produce a skill that tells an agent **where it is** on a site and **what is safe to do next**. The skill is a decision policy, not an end-to-end automation script.

## When to use

- A site workflow must be repeated: search, open results, read details, publish, delete drafts.
- The flow breaks on modals, empty states, login walls, captchas, toasts or rate limits.
- The existing skill is a linear "click A, then B" script that cannot recover.
- The site has risk control; blind retries make things worse.

## Core model

Three things, in this order:

1. **State** — an observable page condition. Examples: home, search results, note detail, publish form, publish ready, draft box, login required, captcha, page/site/account rate limit, empty result, load error, unknown.
2. **Signal** — how the state is observed. Prefer URL + DOM structure + page-level notices + probe booleans. Never infer a platform penalty from post content.
3. **Transition** — the one primary action allowed in that state, plus explicit success, failure, and unknown exits.

A skill is complete when every state has signals, an action, a forbidden-action list, and an exit condition.

## Build workflow

| # | Step | Output |
|---|---|---|
| 0 | Define scope and non-goals | Task list, "Not covered" |
| 1 | Walk the site and inventory states, including failures | State table |
| 2 | Extract observable signals for each state | `signals`, confidence |
| 3 | Map transitions and forbidden actions | `state -> action -> next` |
| 4 | Write minimal action recipes | `references/recipes.md` (or `operations.md`) |
| 5 | Set invariants: budgets, single-flight, write gates, handoff | Hard rules |
| 6 | Implement the contract as pure functions | `classify()`, `publish_ready()`, gate |
| 7 | Freeze representative snapshots | `fixtures/` (recommended; required for regression tests) |
| 8 | Run one narrow happy path, then edge states | Field notes |
| 9 | Adversarial review: reachability, false positives, bypasses | Reviewer reports |
| 10 | Deliver usage, limits, first-run scope | Final skill |

Details: `references/state-model.md`, `references/recipes.md`, `references/review.md`.

## Signal rules

- **Structure before text.** URL path and DOM containers are more stable than visible copy.
- **Platform chrome is signal; user content is not.** A post saying "账号异常怎么办" is content. A toast saying "账号异常" is a penalty.
- **Probe returns facts, classifier returns state.** The browser probe collects `url`, `cards`, `notice`, `note_container`, captcha/login/publish booleans. The Python classifier decides.
- **Ordered precedence.** Penalty and login checks run before content checks. Document the order and keep code and docs identical.
- **Unknown means stop.** Do not guess a state to keep moving.

## Screenshot policy

Default: snapshots classify, screenshots confirm. Reverse the order on visually dense pages: screenshot first to locate the page and the region that matters, then use the DOM or snapshot for exact refs, counts, and text.

### Choose the first artifact

| Page looks like | First look | Then |
|---|---|---|
| Text, form, list, detail | snapshot + probe | screenshot before a write |
| Image grid, gallery, dashboard, canvas, map, editor | viewport screenshot | probe/DOM only for the chosen target |
| Overlay or layout conflict | screenshot | DOM to find the close button or ref |
| Counts, IDs, long text | snapshot/DOM | screenshot only if visually ambiguous |

A full-page snapshot of an image grid can be hundreds of lines and still hide the layout. One viewport screenshot often answers "what page is this and which region matters" more cheaply. Use pixels for spatial decisions; use the DOM for exact identity.

| When | Required? | Why |
|---|---|---|
| Before any write (publish, delete, send) | **Mandatory** | The preview is what the user approves; DOM facts do not show layout or wrong image |
| After any write | **Mandatory** | Verify the result page, not just a URL flag |
| State is `S_UNKNOWN` or signals conflict | **Mandatory** | Text and structure disagree; a visual overlay is often the missing fact |
| User handoff (login, captcha, account check) | **Mandatory** | Show the user the exact screen you are stuck on |
| Visual evidence is the task (contract, chat, product photo, chart) | **Mandatory per target** | The information exists only as pixels; OCR/vision is the evidence |
| Action ran but state did not change | **Mandatory** | Hidden modal, disabled control, or click landed on the wrong node |
| First page of a new state class | Optional | Cheap drift check; skip once the state is familiar |
| Routine scroll, read comments, repeated same state | No | Snapshot is enough; screenshots waste context |

Rules:

- Use `page.screenshot({ path: "<state_dir>/<state>_<timestamp>.png" })`, then `attach_image(path)` to actually see it. `state_dir` is a real temp directory (`tempfile.gettempdir()` or a session directory), not a hardcoded `/tmp`.
- Scroll the target into view before capturing; viewport is enough for overlays, buttons, and dialogs.
- One screenshot per decision, not per action. Name it with the state.
- A screenshot locates and confirms; it does not replace the classifier. Record what you saw in the session log; do not add ad-hoc visual rules to the code.
- If a screenshot and the snapshot disagree, trust the screenshot for layout/overlay questions and the DOM for counts and text.
- If `attach_image` is unavailable (text-only model), use the snapshot/probe and ask the user to look at it. Do not pretend you saw it.

## Portability

A state-machine skill should survive a new site, browser tool, machine, project, and model.

| Dimension | Keep it portable by | Check |
|---|---|---|
| Site | selectors only in `probe.js`; text/URL patterns only in `classify.py`'s `SITE CONFIG`; no regex in two places | a new site edits those two blocks, nothing else |
| Browser tool | policy in `SKILL.md`, adapter calls in the probe/recipes; document the contract | swapping ego-browser for Playwright changes only the adapter |
| Machine / OS | `Path`, `tempfile`, no absolute home paths, no POSIX-only shell in recipes | runs on macOS, Linux, Windows |
| Project | relative references; the skill directory is movable; worked example is optional | copy the directory and reload works |
| Model | explicit tables, deterministic classifier, no implicit vision | a text-only model still stops safely |
| Language | markers and confirmation phrases in config, UTF-8 | a new locale edits config, not logic |

Rules:

- Each layer has one config block: selectors in `probe.js`, text/URL patterns in `classify.py`. Do not copy a regex into both. Below the config, only state logic.
- No home-directory or system temp paths in code; take a `state_dir` argument or use `tempfile`.
- Site copy, confirmation words, and notice patterns are config; the logic below them must not contain them.
- Do not assume a browser API outside the adapter; record the contract.
- Optional capabilities degrade explicitly (for example, no `attach_image` → use snapshot and ask the user).
- A moved skill must not depend on the author's machine or the original project.

Details: `references/portability.md`.

## Transition rules

- One primary action per state. No "try three things" loops.
- Every action has a **verify** step and an explicit unknown branch.
- Read actions may retry once with new evidence. Write actions never retry while outcome is unknown.
- Writes need a gate: preview, explicit confirmation, content fingerprint, and a cross-process receipt.
- Use a session budget (time, searches, note opens, expands, writes/day). Stop on exhaustion.
- Single-flight: one page, one action at a time (use `SingleFlight` or an equivalent lock file). Parallel tabs cause cross-page state.

## Contract

Keep browser-free logic in a small Python module:

```python
classify(snapshot, url, *, dom=None, prior_state=None, notice_text="",
         card_count=None, captcha_count=None) -> StateResult
publish_ready(dom) -> (bool, missing)
publish_confirmed(user_text, preview_shown, *, preview_ts, confirm_ts,
                  shown_token, expected_token) -> bool
check_publish_gate(dom, user_text, preview_shown, *, preview_ts, confirm_ts,
                   shown_token, expected_token) -> None   # raises
write_receipt(path, dom, user_text, preview_shown, *, preview_ts, confirm_ts,
              shown_token, expected_token) -> dict
verify_receipt(path, *, token, page_url, max_age=600) -> bool   # consumes
Budget(path=...), CaptchaLog(...), SingleFlight(...), StateStore(...)
```

`StateResult` carries `.state`, `.confidence`, `.signals`, `.action`. `verify_receipt` returns `True` or raises; there is no `False` branch.

Probe schema (JSON from `probe.js`):

```text
probe_version, url, page_url, cards, card_links, home, login_labels, write_form,
note_container, captcha, image_ids, images, notice, upload_text,
title, body, publish_enabled, publish_visible, button_text, errors
```

Rules:

- No browser imports in the classifier.
- Precedence is code, not prose.
- Every bug found gets a regression test.
- Gate functions raise; they do not return "probably fine".

## Deliverables

A generated site skill usually looks like this:

```
<site>-state-machine/
├── SKILL.md                 # routing, state table, hard rules
├── references/
│   ├── states.md            # signals, order, edge cases
│   ├── operations.md        # tested recipes
│   └── risk-control.md      # why the rules exist (optional)
├── scripts/
│   ├── <name>_state.py      # classifier + gate + budgets
│   └── test_<name>_state.py # required
└── fixtures/                # real snapshots (recommended)
```

This template itself ships `references/state-model.md`, `references/recipes.md`, `references/review.md`, `references/portability.md`, and `assets/templates/` including a smoke test. A generated skill must add its own site tests.

## Hard rules

- Do not ship a linear script and call it a state machine.
- Do not claim a selector or API without a real run; record date and error text.
- Do not scan note bodies, card titles, comments, or sidebars for rate-limit signals. Exception: a full-page ban with no note container and no feed cards may be read from the first lines.
- Do not retry a write when the result is unknown.
- Do not automate login, captcha, or account recovery; hand off and wait.
- Do not add fixed "human-timing" sleeps. Randomize dwell; use fixed waits only for render conditions.
- Do not let a reviewer rewrite the whole skill. Each round verifies the previous findings.
- Keep a corrections log when an API claim changes.

## Output format

When delivering, report:

1. State table with signals and allowed actions.
2. Action recipes with verify steps.
3. Invariants and budgets.
4. Test list and last result.
5. Known limitations and states intentionally not covered.

## Worked example

The optional `xhs-session-state-machine` example (same skills root, if installed) is a full instance of this pattern: ordered page states, a visible-notice probe, `note_container` to separate content from a full-page ban, a cross-process publish receipt, and 11 regression tests. Read it as an example, not as a template to copy verbatim.

## References

- `references/state-model.md` — state inventory, signal layers, precedence, contract
- `references/recipes.md` — action recipe shape, read/write patterns, budgets, handoff
- `references/review.md` — dual review protocol, checklists, exit criteria
- `references/portability.md` — site, tool, machine, project, model, and language portability
- `assets/templates/state-table.md` — blank table
- `assets/templates/classify.py` — classifier skeleton
- `assets/templates/probe.js` — browser probe skeleton
