---
name: gui-state-machine-skill
description: Build skills that operate a website or a native desktop app through GUI state transitions instead of fixed step scripts. Use when turning a workflow (search, read, publish, delete, login, captcha, rate limits, dialogs, permissions) into a reusable state machine — inventory page/window states, define observable signals, map allowed transitions, write action recipes, set safety invariants, and validate with real snapshots plus adversarial review.
---

# GUI State Machine Skill

Goal: produce a skill that tells an agent **where it is** on a page or in a native app and **what is safe to do next**. The skill is a decision policy, not an end-to-end automation script.

## When to use

- A site or desktop workflow must be repeated: search, open results, read details, publish, delete drafts, read a window, submit a form.
- The flow breaks on modals, empty states, login walls, captchas, toasts, permission prompts or rate limits.
- The existing skill is a linear "click A, then B" script that cannot recover.
- The site or app has risk control; blind retries make things worse.

## When not to use

- An API, CLI, or file interface covers the task; use it instead of the GUI.
- The task is one-off; a small script is enough.
- The write is high-risk and there is no preview, confirmation, audit, or limit.

## Core model

Three things, in this order:

1. **State** — an observable page or window condition. Examples: home, search results, detail, form, ready, login, captcha, rate limit, app not running, permission denied, minimized, modal, warning, rejected, unknown.
2. **Signal** — how the state is observed. Prefer API/AX/DOM structure, then page notices, then window pixels (OCR/template). Never infer a platform penalty from user content.
3. **Transition** — the one primary action allowed in that state, plus explicit success, failure, and unknown exits.

A skill is complete when every state has signals, an action, a forbidden-action list, and an exit condition.

## Minimum viable state machine

For a small web flow: `S_ENTRY`, `S_SEARCH`, `S_UNKNOWN`.
For a native app: `S_NOT_RUNNING`, `S_PERMISSION`, `S_MINIMIZED`, `S_MODAL`,
`S_UNKNOWN`.

One primary action, one verify step, one stop rule. Add a state only when a
real failure needs it. Do not build the full table before the first read-only
walk.

## Build workflow

| # | Step | Output |
|---|---|---|
| 0 | Define scope, non-goals, and the capability ladder | Task list, "Not covered", capability matrix, record schema if the skill stores data |
| 1 | Walk the site/app and inventory states, including failures | State table |
| 2 | Extract observable signals for each state | `signals`, confidence |
| 3 | Map transitions and forbidden actions | `state -> action -> next` |
| 4 | Write minimal action recipes | `references/recipes.md` (this template) or `operations.md` (generated skill) |
| 5 | Set invariants: budgets, single-flight, write gates, handoff | Hard rules |
| 6 | Implement the contract as pure functions | `observe()`, `classify()`, `verify()`, gate |
| 7 | Freeze representative snapshots | `fixtures/` (recommended; required for regression tests) |
| 8 | Run one narrow happy path, then edge states | Field notes |
| 9 | Adversarial review: reachability, false positives, bypasses | Reviewer reports |
| 10 | Run again on unchanged input | Diff report: zero downloads and zero record writes; field findings folded into `known-issues.md` |
| 11 | Deliver usage, limits, first-run scope | Final skill |

Step 0 is not optional for native apps: decide whether the app exposes an API,
an accessibility tree, a DOM, window pixels, or only coordinates. The answer
changes the observation and action layers; the policy stays the same.

Details: `references/state-model.md`, `references/recipes.md`, `references/review.md`, `references/native-gui.md`.

## Signal rules

- **Structure before text.** URL path, DOM containers, and accessibility roles are more stable than visible copy.
- **Native apps may have no structure.** An empty AX tree is a fact; record it and use window pixels (OCR/template) as the next layer. Do not assume a DOM.
- **Platform chrome is signal; user content is not.** A post saying "账号异常怎么办" is content. A toast saying "账号异常" is a penalty.
- **Probe returns facts, classifier returns state.** The browser probe collects `url`, `cards`, `notice`, `note_container`, captcha/login/publish booleans. The Python classifier decides. A native observer collects window, AX, OCR/template facts; the same classifier decides.
- **Ordered precedence.** Permission, penalty, login, and blocking-dialog checks run before content checks. Document the order and keep code and docs identical.
- **Unknown means stop.** Do not guess a state to keep moving.
- **No evidence, no penalty.** A timeout, offline error, or `ERR_NETWORK_CHANGED` is transport until a platform notice or an explicit 403/429 proves otherwise. Check connectivity before arming a cooldown.
- **Pixels are evidence, not a shortcut.** OCR confidence and template scores are not states; a fuzzy read is not success.
- **Expand/collapse affordances hide states.** A screen is not fully inventoried until its overflow and collapsible controls have been opened read-only. Record the closed and expanded forms as separate states. The control list and rules are in `references/state-model.md` §1 (Hidden surfaces).

## Screenshot policy

Default: snapshots classify, screenshots confirm. Reverse the order on visually dense pages: screenshot first to locate the page and the region that matters, then use the DOM or snapshot for exact refs, counts, and text. For a native app with no DOM or accessibility tree, the default reverses again: window pixels are the primary observation, and the accessibility tree is used only for exact labels when available.

### Choose the first artifact

| Page looks like | First look | Then |
|---|---|---|
| Text, form, list, detail | snapshot + probe | screenshot before a write |
| Image grid, gallery, dashboard, canvas, map, editor | viewport screenshot | probe/DOM only for the chosen target |
| Native app, custom-drawn | window screenshot + OCR/template | AX probe for exact labels; screenshot before write |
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

- Use a real state directory (`tempfile.gettempdir()` or a session directory), not a hardcoded `/tmp`. Name screenshots by state; use fixed "last" names or timestamps with retention. Call `attach_image(path)` to actually see them.
- Clean transient screenshots when the task ends, or keep the last N. Never let a per-tick capture accumulate.
- Scroll the target into view before capturing; viewport is enough for overlays, buttons, and dialogs.
- One screenshot per decision, not per action. Name it with the state.
- A screenshot locates and confirms; it does not replace the classifier. Record what you saw in the session log; do not add ad-hoc visual rules to the code.
- If a screenshot and the snapshot disagree, trust the screenshot for layout/overlay questions and the DOM for counts and text.
- If `attach_image` is unavailable (text-only model), use the snapshot/probe and ask the user to look at it. Do not pretend you saw it.
- Native or account screenshots can contain personal data. Redact them or use synthetic fixtures before committing.

### Native windows

- Capture the window, not the full screen; crop the shadow and normalize the Retina scale before comparing coordinates.
- In the case study, window capture worked while another app was frontmost; coordinate clicks did not. Test both on each app; do not assume a read capability implies a write capability.
- When there is no DOM or AX tree, screenshot + OCR/template is the primary observation, not a confirmation.
- Store screenshots in a real state directory; use fixed "last" names or timestamped names with retention. Clean transient files when the task ends.
- Redact or avoid real account data, balances, positions, and order IDs in committed fixtures.

## Portability

A state-machine skill should survive a new site, browser tool, native app, machine, project, and model.

| Dimension | Keep it portable by | Check |
|---|---|---|
| Site | selectors only in the generated skill's probe; text/URL patterns only in its classifier config; no regex in two places | a new site edits those two blocks, nothing else |
| Browser tool | policy in `SKILL.md`, adapter calls in the probe/recipes; document the contract | swapping ego-browser for Playwright changes only the adapter |
| Native app | OS adapter: AX/UIA/AT-SPI, window capture, OCR/template, permissions; policy stays in the classifier | a new app edits the adapter and signals, not the state policy |
| Machine / OS | `Path`, `tempfile`, no absolute home paths, no POSIX-only shell in recipes | runs on macOS, Linux, Windows |
| Project | relative references; the skill directory is movable; worked example is optional | copy the directory and reload works |
| Model | explicit tables, deterministic classifier, no implicit vision | a text-only model still stops safely |
| Language | markers and confirmation phrases in config, UTF-8 | a new locale edits config, not logic |

For native desktop specifics, see `references/native-gui.md`. It is a thinking guide, not an adapter.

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
- **Batch stable read-only paths, verify at checkpoints.** Once a read-only path has been verified end to end, its steps may run as one bounded batch: a fixed sequence of stable targets, small randomized dwell between steps, counted against the session budget. Verify at each named state checkpoint, and stop the batch at the first unexpected signal, missing target, or new dialog, then re-observe. Writes, gates, and any step with a conditional branch stay single-step. Batching never replaces render-condition waits.
- Web writes need a gate: preview, explicit confirmation, content fingerprint, and a cross-process receipt.
- Use a session budget (time, searches, note opens, expands, writes/day). Stop on exhaustion.
- Single-flight: one page, one action at a time (use `SingleFlight` or an equivalent lock file). Parallel tabs cause cross-page state.
- Native writes need the foreground unless background clicking is proven; navigation is not a write.
- Native gate: preview + exact confirmation + fingerprint; re-read the form by stable ID immediately before the click.
- Select by stable ID (contract/order/record), not row index; re-read the target after selection and after the write.
- Treat external refusal (server/broker) and time-window rejection as states, not retries.

## Contract

The contract is a thinking tool. A web or native adapter implements the same
policy; the exact API is an implementation detail.

```text
observe() -> Observation      # URL/DOM, window/AX, OCR/template, notices, focus
classify(observation) -> StateResult
act(action) -> None
verify(before, after) -> bool
begin(page) / park()          # lifecycle, focus, cleanup
```

`StateResult` carries `.state`, `.confidence`, `.signals`, and an allowed action
suggestion. The classifier suggests; the model chooses one action from the
allowed set.

Rules:

- Keep the classifier pure: observation in, state out; no browser/OS calls, no sleeps.
- Precedence is code, not prose.
- Every bug found gets a regression test.
- Gates raise; pure verifiers return bool. A gate must stop a write; a verifier
  reports a read-back result.

The web adapter's concrete signatures and probe schema live in
`references/portability.md` §1-2. The native capability questions live in
`references/native-gui.md`.

## Deliverables

A generated site or app skill usually looks like this:

```
<site>-state-machine/
├── SKILL.md                 # routing, state table, hard rules
├── references/
│   ├── state-model.md       # signals, order, edge cases
│   ├── operations.md        # tested recipes
│   ├── known-issues.md      # observed friction, with symptom and workaround
│   ├── native-gui.md        # native apps: thinking guide (optional)
│   └── risk-control.md      # why the rules exist (optional)
├── scripts/
│   ├── <name>_state.py      # classifier + gate + budgets
│   └── test_<name>_state.py # required
├── data/
│   ├── schema.md            # record fields, provenance, diff key, idempotency
│   └── _snapshots/          # list snapshots for the incremental diff
├── assets/
│   └── input-template.md    # accepted inputs and the resolver
└── fixtures/                # real snapshots (recommended)
```

A skill that stores items ships `data/schema.md` and a snapshot diff; without them every run re-downloads the collection and rewrites the report.

Seed `references/known-issues.md` with four headings even if empty: interface limits (caps, truncation markers), transport (hangs, network changes), environment (OS/tool-specific behavior), and corrections to earlier claims.

This template itself ships `references/state-model.md`, `references/recipes.md`, `references/review.md`, `references/portability.md`, `references/native-gui.md`, and optional files under `assets/templates/`. A generated skill must add its own site or app tests.

For a native app, use the same tree with `references/native-gui.md` and a platform adapter. Do not ship a browser probe. The adapter is implementation; the state table and gates are the skill.

## Hard rules

- Do not ship a linear script and call it a state machine.
- Do not claim a selector, API, or behavior without a real run; record date, OS + browser/tool version, and the error text.
- Do not describe behavior for an environment you did not run. Write `[verified: 2026-12-14, macOS 14, ego-lite]` or mark it `[unverified]`; never present another OS's path or dialog as observed.
- Do not store a truncated or partial record as complete. If the body is shorter than the rendered page, it is `R_PARTIAL` with a provenance field.
- Do not re-download or rewrite an unchanged collection; an unchanged input produces zero downloads and zero record writes (snapshot files are expected).
- Do not scan note bodies, card titles, comments, or sidebars for rate-limit signals. Exception: a full-page ban with no note container and no feed cards may be read from the first lines.
- Do not retry a write when the result is unknown.
- Do not automate login, captcha, or account recovery; hand off and wait.
- Do not assume a DOM or accessibility tree exists; probe the capability ladder first.
- Do not click a write in the background unless you have proven it works; otherwise foreground + gate.
- Do not select a row by index; select by stable ID and re-read.
- Do not treat a closed dialog as success; read the target state.
- Do not let screenshots accumulate; fixed names or retention, clean on park.
- Do not commit real account screenshots; redact or use synthetic fixtures.
- Do not add fixed "human-timing" sleeps on a site with risk control; randomize dwell. Use fixed waits only for render conditions.
- Do not let a reviewer rewrite the whole skill. Each round verifies the previous findings.
- Keep a corrections log when an API claim changes.

## Boundary with production skills

This skill defines how to build a state machine; it is not a runtime, a parent module, or a source of production code. The production skills are the truth about a specific site or app.

1. **One-way dependency.** This skill may read production skills as examples. A production skill must not import, source, symlink, or subprocess-call anything under this skill's `assets/` or `references/`.
2. **The output is documentation.** This skill produces `SKILL.md`, references, and empty templates. The generated skill owns its `scripts/` and adapter code; that code is written for the target, not copied from a template.
3. **Templates are non-normative.** Every file under `assets/templates/` is an optional example. When a generated skill differs, the generated skill wins and records why in its own known-issues; do not edit the template to match.
4. **No version coupling.** Do not pin production file names, function signatures, or state names here. Describe patterns ("the probe returns facts"), not `some_skill.py:42`.
5. **Truth ownership.** Behavior truth lives in the production skill (it ran). Checklist truth lives here (`references/review.md`). If they conflict, fix the production skill first, then adjust the checklist; never weaken a check to fit one implementation.
6. **Load independence.** Delete `assets/templates/` entirely and `SKILL.md` plus `references/` must still make sense. Use this as an acceptance check.

## Output format

When delivering, report:

1. Accepted input forms, the resolver, and its failure states.
2. Capability notes: API/AX/DOM/pixels/coordinates, and background vs foreground.
3. Data fidelity: whether the interface truncates, the exact marker, and how completeness is recorded.
4. State table with signals and allowed actions.
5. Action recipes with verify steps.
6. Invariants and budgets.
7. Test list and last result.
8. Known limitations and states intentionally not covered.

## Worked example

See `references/implementations.md` for three production examples and what each demonstrates. Keep the example index there; do not duplicate it here.

## References

- `references/state-model.md` — state inventory, signal layers, precedence, contract
- `references/recipes.md` — action recipe shape, read/write patterns, budgets, handoff
- `references/review.md` — dual review protocol, checklists, exit criteria
- `references/portability.md` — site, browser/native adapter, machine, project, model, and language portability
- `references/native-gui.md` — native desktop thinking: capability ladder, signals, actions, lifecycle, permissions, safety
- `references/implementations.md` — production examples: what each demonstrates, what not to copy
- `assets/templates/capability-matrix.md` — capability questions before states, including data fidelity
- `assets/templates/state-table.md` — blank state table, with transport rows
- `assets/templates/schema.md` — record fields, provenance, completeness, diff key
- `assets/templates/input-template.md` — accepted inputs, resolver, failure states
- `assets/templates/known-issues.md` — seeded issue log (interface limits, transport, environment, corrections)
- `assets/templates/classify.py` — optional classifier shape (not runnable)
- `assets/templates/probe.js` — optional probe shape (not runnable)
