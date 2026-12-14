# Portability

A state-machine skill has seven portability surfaces: site, browser tool, native adapter, machine/OS, project, model, and language. Each surface has one owner; do not copy the same fact into two.

## 1. Site

Two config blocks, two jobs:

| File | Owns | Must not contain |
|---|---|---|
| `probe.js` | selectors, DOM containers, button state, image srcs, raw `notice` text | notice regexes, confirmation words, URL routing |
| `classify.py` `SITE CONFIG` | notice/text regexes, URL patterns, submit label, confirmation phrases, placeholders, policy numbers | DOM selectors, browser calls |

A new site edits both blocks. A regex must not exist in both. Text classification belongs to `classify.py`; the probe returns raw facts.

State names describe a condition, not a site: `S_DETAIL`, `S_WRITE_READY`, `S_PAGE_LIMIT`. Do not number them; numbers drift across revisions.

## Probe schema

The probe prints one JSON object. This is an example shape, not a required 23-key interface: define the schema in your generated skill, in one place. A practical minimum:

```text
probe_version, url, page_url, online, load_error,
cards, card_links, home, login_labels,
write_form, note_container, captcha, image_ids, images, notice,
upload_text, title, body, publish_enabled, publish_visible,
button_text, errors
```

Publish keys (required when `write_form` is true): `page_url`, `title`, `body`, `image_ids`, `images`, `upload_text`, `publish_enabled`, `publish_visible`, `button_text`, `errors`.

`online` is `navigator.onLine`; `load_error` is the browser-reported navigation error code (`ERR_NETWORK_CHANGED`, `ERR_NAME_NOT_RESOLVED`, ...), set by the adapter. Both feed the transport branch. The generated skill validates its own schema; a missing key is a fail-closed error, not a default.

## 2. Browser tool

The policy is tool-independent. The adapter provides:

| Capability | Contract |
|---|---|
| `snapshot(scope)` | text tree with refs; state whether newline means one node |
| `screenshot(path)` | viewport or scrolled target |
| `evaluate(fn)` | run a function in the page; return JSON-serializable facts |
| `click(selector_or_ref)` | click one visible target |
| `fill(selector, text)` | replace an input/editor value |
| `press(selector, chord)` | key press on a target |
| `scroll(dx, dy)` | scroll the page |
| `wait_for(condition, timeout)` | render condition, not fixed human timing |
| `url()` | current URL |
| `attach_image(path)` | load a screenshot into model context, if supported |
| `handoff()` | return control to the user |

Recipes use `page.*` as shorthand for this adapter. If the tool changes, reimplement the adapter and keep the classifier. Do not put tool-specific calls in `classify()`.

Snapshot format is part of the contract: refs, line semantics, and whether hidden nodes appear. If the format changes, either normalize it in the adapter or mark the affected regexes as tool-specific.

### Example signatures (optional)

Use these only as a shape. The generated skill owns its own names and signatures.

```python
classify(snapshot, url, *, dom=None, prior_state=None, notice_text="",
         card_count=None, captcha_count=None, slow=False,
         input_error=False) -> StateResult
check_record(body, *, page_text=None, cap=None, marker="") -> (R_*, evidence)
validate_probe(dom, require_publish=False) -> None
publish_ready(dom) -> (bool, missing)
publish_confirmed(user_text, preview_shown, *, preview_ts, confirm_ts,
                  shown_token, expected_token) -> bool
check_publish_gate(dom, user_text, preview_shown, *, preview_ts, confirm_ts,
                   shown_token, expected_token) -> None   # raises
write_receipt(path, dom, user_text, preview_shown, *, preview_ts, confirm_ts,
              shown_token, expected_token) -> dict
verify_receipt(path, *, token, page_url, max_age=600) -> bool   # gate: True or raise
Budget(path=...), CaptchaLog(...), SingleFlight(...), StateStore(...)
```

`publish_ready` is a pure verifier. `verify_receipt` is a gate: it returns
`True` or raises; there is no `False` branch.

## 3. Native app

The policy is also tool-independent. A native adapter provides whichever rows the capability ladder supports:

| Capability | Contract |
|---|---|
| `window()` | app, pid, window id, bounds, scale, minimized, frontmost |
| `screenshot(window, path)` | window pixels; shadow cropped; scale recorded |
| `ax_tree(pid)` | roles, labels, values; an empty tree is allowed |
| `ocr(region)` | text, boxes, confidence |
| `template(name)` | match score |
| `press(...)` / `click(...)` | action; state whether background is supported |
| `begin(page)` / `park()` | lifecycle; restore the previous app |
| `trusted()` | permission check |

The capability ladder decides which rows exist. The policy (states, precedence, gates) stays in the classifier. See `references/native-gui.md` for the thinking.

## 4. Machine and OS

- Python >= 3.10 for the `X | Y` type unions used by the web template.
- Node >= 18 with top-level `await` for the probe.
- Use `pathlib.Path`, not string concatenation.
- Use `tempfile.gettempdir()` or a caller-supplied `state_dir`; `/tmp` does not exist on Windows.
- Pass `encoding="utf-8"` on every text read/write.
- Avoid POSIX-only commands in recipes; if unavoidable, mark the platform.
- Every recipe and behavior claim that depends on OS, shell, or browser version carries a `[verified: 2026-12-14, macOS 14, ego-lite]` marker. An unmarked claim is a hypothesis.
- macOS: accessibility and screen capture are separate TCC grants; rebuilding a signed helper invalidates its grant. Minimize with a writable attribute such as `AXMinimized`; check writability first.
- Windows: UI Automation and UIAccess; elevation boundaries matter. Linux: AT-SPI; Wayland may block global input.
- Do not assume a background click works; test it and record the result.
- Do not ship `__pycache__` or `.pyc` with the skill.

## 5. Project

- Reference files relative to the skill directory: `references/...`, `assets/...`.
- Do not reference the author's absolute home path. If a worked example lives elsewhere, mark it optional.
- The directory name must match the frontmatter `name`; moving the directory without renaming is safe.
- A moved skill should load after reloading skills or starting a new session. In Prime, `/reload`; in another host, use its reload mechanism.
- Optional assets must not be required at runtime.

## 6. Model

- Put decisions in tables and code, not in prose the model must remember.
- Keep `classify()` deterministic; the model chooses actions, not states.
- Persist `prior_state`, budgets, and captcha counts; do not rely on model memory across processes.
- State the screenshot fallback for text-only models.
- Avoid relying on long context: reference files are loaded on demand.
- A weaker model should still fail closed on `S_UNKNOWN` and writes.

## 7. Language and locale

- Normalize with `unicodedata.normalize("NFKC", text).casefold()`, then strip whitespace/punctuation. Do not use an ASCII-only whitelist.
- Exact confirmation phrases already exclude negations and questions; no substring negation regex is needed.
- Keep UI copy patterns and confirmation words in config.
- Provide English and local-language markers when the site serves both.
- Keep files UTF-8; no locale-dependent parsing.

## Moving checklist

1. Copy the directory; keep `SKILL.md`, `references/`, and `assets/` together.
2. Confirm the directory name matches the frontmatter `name`.
3. Reload skills; check for load warnings.
4. Replace the `probe.js` selectors and the `classify.py` text/URL patterns.
5. Grep for the old site's domains, selectors, confirmation words, and notice text.
6. Compare probe keys with `publish_ready()` and `validate_probe()`; no missing or extra required keys.
7. Run the generated skill's tests; add fixtures for the new states. Do not treat a template as a test target.
8. Re-run one read-only path and one handoff path before any write.
9. Delete `__pycache__` and any machine-specific artifacts.
10. Record Python/Node versions and the date each selector/API was verified.
11. For native: replace steps 4-6 with the capability matrix and adapter checks; record permission state and whether window capture/click works with another app frontmost.

## Anti-patterns

- Selectors copied into three files.
- Notice regexes in both the probe and the classifier.
- Absolute paths in code or docs.
- A classifier that imports a browser library.
- A screenshot rule that only works on a vision model.
- State numbers that differ between docs and code.
- A worked example that is required for the skill to load.
- A classifier that depends on one tool's snapshot text format without saying so.
- A coordinate-only write without a gate or foreground requirement.
- An assumed AX tree; an empty tree is a valid fact.
- Committing real account screenshots or unredacted fixtures.
- Unreplaced placeholder strings such as `ACCOUNT_MARKER`.
