# Native GUI: how to think

This is a thinking guide, not an adapter or a script. The web references use
DOM, URL, and `probe.js` as examples; a native app needs the same policy with
different evidence. Use this file to ask the right questions, then write the
app skill. `page` below means the target window or tab.

## 0. Capability ladders

Use the highest rank that covers the need; go down only when it is missing.

### Observation ladder

| Rank | Observation | Use when |
|---|---|---|
| 1 | API, CLI, or file result | it covers the read |
| 2 | Accessibility tree (AX/UIA/AT-SPI) | roles, labels, or values are available |
| 3 | Embedded DOM or CDP | the app embeds a browser |
| 4 | Window pixels (screenshot + OCR/template) | no structure, or layout matters |
| 5 | Coordinates | last resort; not a primary observation source |

### Action ladder

| Rank | Action | Use when |
|---|---|---|
| 1 | API or CLI command | it covers the write |
| 2 | Accessibility press/set | the control is exposed and the press works |
| 3 | Background event to the target process | proven on this app, not assumed |
| 4 | Foreground click/type | the write needs focus |
| 5 | Coordinate click | last resort; gate and human |

Record four facts before designing actions:

- Can it be read while another app is frontmost?
- Can it navigate or refresh in the background?
- Can it click a write control in the background?
- Does a click require the window to be visible or unminimized?

If an API covers the task, do not build a GUI state machine. If only
coordinates work, writes need a gate and a human.

## 1. State inventory

Native apps have states the web does not:

| Group | Ask |
|---|---|
| Process | not running, starting, no window, multiple windows |
| Permission | accessibility denied, screen recording denied, helper not trusted |
| Window | minimized, hidden, occluded, wrong page or tab |
| Session | login, locked, expired, account switch |
| Blocking | modal, system dialog, warning, confirmation |
| Content load | loading, empty, stale, error (record completeness: `state-model.md` §1b) |
| Write | form incomplete, ready, submitting, accepted, rejected |
| External | closed, rate limited, server refusal |
| Unknown | anything not positively identified |

For each state: what is observable, what is allowed, what is forbidden, and
what must be true before leaving. Unknown means stop.

## 2. Signal thinking

The signal rules in `SKILL.md` apply. Native-only additions:

- Does a position lookup return the target process or the frontmost app? Scope
  accessibility queries to the target process.
- An empty accessibility tree is a fact, not a failure. Record it and fall back.
- A missing template is unknown, not "button absent".
- Check permission, login, and blocking dialogs before page content.
- `frontmost`, `minimized`, and `visible` are signals, not just metadata.

Prefer the highest observation layer that gives a stable signal for the state
you need. Do not use coordinates to classify a page.

## 3. Action thinking

| Action | Background? | Verify by |
|---|---|---|
| read window or accessibility tree | usually | value or text present |
| switch tab or refresh | often; test on this app | selected tab or content changed |
| press a write button | often not; test on this app | dialog or result list |
| type text or click coordinates | no | field value or target state |

- Reads may run in the background; writes need the foreground unless proven
  otherwise.
- Navigation is not a write. One primary action per state.
- After a write, read the target state by stable ID. A closed dialog is not
  success.
- External refusal is a state (`S_REJECTED`), not a retry.
- If the app shows a modal, the main window is blocked; classify the modal
  first.
- In the case study, window capture worked while another app was frontmost;
  coordinate clicks did not. Test both on each app.

## 4. Lifecycle thinking

- Start with `begin(page)`: restore or activate the app, switch to the page,
  and remember the previous frontmost app.
- Background mode restores the window without stealing focus.
- End with `park()`: minimize, restore the previous app, and clean transient
  screenshots.
- Do not minimize while a monitor runs or a confirmation is armed.
- A monitor needs a single-flight lock; two processes must not drive one window.
- Use a platform attribute that is writable to minimize; check writability
  before relying on it.

## 5. Permission thinking

- Accessibility and screen capture are separate grants.
- Check trust at task start; do not assume a previous run's grant.
- On macOS, a signed helper can hold the grant. Rebuilding it changes the
  signature and invalidates the grant; document the re-grant step.
- If permission is missing, hand off. Do not loop or guess.
- Test with another app frontmost; that is the real background condition.

## 6. Safety thinking

- **Stable identity.** Select rows by contract, order, or record ID, not by row
  index. A cancel or delete acts on the selected row; no selection means no
  action.
- **Write gate.** Preview, exact confirmation, fingerprint, TTL, and audit.
  Re-read the form or target by stable ID immediately before the click; the
  preview is not a receipt for a later state.
- **Risk modes.** Read / ask / write; add stronger modes only if needed.
- **Hard limits.** Value, count, price deviation, allowed targets, time window.
- **Time window.** The button may be enabled while the server refuses. Treat
  the refusal as a state.
- **Screenshots.** Fixed "last" names or retention plus cleanup; redact real
  account data; never commit it.
- **Logs.** Decision, mode, target, amount, and result; enough to explain a
  write.

## 7. Native review questions

- Is the capability ladder recorded, with API considered first?
- Is the accessibility scope correct (target process, not screen position)?
- Is the empty-tree fallback documented?
- Does window capture work when the app is not frontmost? Do clicks? Was it
  tested on this app?
- Are permissions checked at start, and is the re-grant step documented?
- Are reads background-safe and writes foreground-gated?
- Is selection by stable ID, with post-write read-back?
- Are external refusal and time-window rejection states?
- Is the begin/park lifecycle defined? Is there a monitor lock?
- Are screenshots retained, cleaned, and redacted?
- Are there native tests: fake observations, OCR stubs, and one live read-only
  smoke?

## 8. Case notes (example, not a recipe)

A macOS trading client had an empty accessibility tree. The working model was:
window screenshot plus OCR for fields, template matching for chrome, foreground
writes with a preview and confirmation gate, stable contract ID for order rows,
post-confirm read-back, and a begin/park lifecycle. Background reads worked;
coordinate clicks did not; posting events to the process was ignored; a closed
confirmation dialog did not mean the broker accepted. These are examples of
the questions above, not steps to copy.
