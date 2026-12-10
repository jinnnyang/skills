# Portability

A state-machine skill has six portability surfaces. Each surface has one owner; do not copy the same fact into two.

## 1. Site

Two config blocks, two jobs:

| File | Owns | Must not contain |
|---|---|---|
| `probe.js` | selectors, DOM containers, button state, image srcs, raw `notice` text | notice regexes, confirmation words, URL routing |
| `classify.py` `SITE CONFIG` | notice/text regexes, URL patterns, submit label, confirmation phrases, placeholders, policy numbers | DOM selectors, browser calls |

A new site edits both blocks. A regex must not exist in both. Text classification belongs to `classify.py`; the probe returns raw facts.

State names describe a condition, not a site: `S_DETAIL`, `S_WRITE_READY`, `S_PAGE_LIMIT`. Do not number them; numbers drift across revisions.

## Probe schema

`probe.js` prints one JSON object. Base keys (always required):

```text
probe_version, url, page_url, cards, card_links, home, login_labels,
write_form, note_container, captcha, image_ids, images, notice,
upload_text, title, body, publish_enabled, publish_visible,
button_text, errors
```

Publish keys (required when `write_form` is true): `page_url`, `title`, `body`, `image_ids`, `images`, `upload_text`, `publish_enabled`, `publish_visible`, `button_text`, `errors`.

`validate_probe(dom, require_publish=...)` checks the sets. `classify()` calls it when `probe_version == 1`; `publish_ready()` calls it with `require_publish=True`. A missing key is a fail-closed error, not a default.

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

## 3. Machine and OS

- Requires Python >= 3.10 for the template syntax.
- Node >= 18 with top-level `await` for the probe.
- Use `pathlib.Path`, not string concatenation.
- Use `tempfile.gettempdir()` or a caller-supplied `state_dir`; `/tmp` does not exist on Windows.
- Pass `encoding="utf-8"` on every text read/write.
- Avoid POSIX-only commands in recipes; if unavoidable, mark the platform.
- Do not ship `__pycache__` or `.pyc` with the skill.

## 4. Project

- Reference files relative to the skill directory: `references/...`, `assets/...`.
- Do not reference the author's absolute home path. If a worked example lives elsewhere, mark it optional.
- The directory name must match the frontmatter `name`; moving the directory without renaming is safe.
- A moved skill should load after reloading skills or starting a new session. In Prime, `/reload`; in another host, use its reload mechanism.
- Optional assets must not be required at runtime.

## 5. Model

- Put decisions in tables and code, not in prose the model must remember.
- Keep `classify()` deterministic; the model chooses actions, not states.
- Persist `prior_state`, budgets, and captcha counts; do not rely on model memory across processes.
- State the screenshot fallback for text-only models.
- Avoid relying on long context: reference files are loaded on demand.
- A weaker model should still fail closed on `S_UNKNOWN` and writes.

## 6. Language and locale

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
7. Run `python3 assets/templates/test_classify.py` for the template, then the generated skill's tests; add fixtures for the new states.
8. Re-run one read-only path and one handoff path before any write.
9. Delete `__pycache__` and any machine-specific artifacts.
10. Record Python/Node versions and the date each selector/API was verified.

## Anti-patterns

- Selectors copied into three files.
- Notice regexes in both the probe and the classifier.
- Absolute paths in code or docs.
- A classifier that imports a browser library.
- A screenshot rule that only works on a vision model.
- State numbers that differ between docs and code.
- A worked example that is required for the skill to load.
- A classifier that depends on one tool's snapshot text format without saying so.
- Unreplaced placeholder strings such as `ACCOUNT_MARKER`.
