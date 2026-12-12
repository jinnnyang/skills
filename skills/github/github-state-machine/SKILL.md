---
name: github-state-machine
description: Operate GitHub as a state machine. Probe the session (auth, scopes, sudo, rate limit, permission), classify the current page or API response, then choose the one safe next action. Use when automating GitHub issues, pull requests, reviews, merges, releases, Actions, Projects, Discussions, wikis, notifications, repository settings, or when a GitHub call returns 401/403/404/429 and you need to decide whether to refresh a scope, hand off for sudo, back off, or stop.
---

# GitHub State Machine

Goal: know **where you are** before acting, then take one safe action and verify it. GitHub has three orthogonal state layers: **session** (who/what can act), **page** (which resource is open), and **result** (what the last call returned). `classify()` combines them; never click or POST from memory.

`<SKILL_DIR>` means this skill's directory. Method: this is the GitHub instance of `gui-state-machine-skill`; the API/CLI is the primary adapter, and the browser is the fallback. Prefer `gh`/`git`/REST/GraphQL; use `ego-browser` only for UI-only pages and first-time authorization.

## Scope

- **In scope:** auth and scopes, repos, issues, PRs and reviews, releases, Actions, Projects V2, Discussions, wiki, notifications, search, profile, repository settings.
- **Out of scope for unattended runs:** login, CAPTCHA, 2FA, password/passkey, sudo re-auth, billing/payment, PAT/OAuth App/GitHub App creation. Hand off.
- **Bot identity:** use one bot account (here `mistfolio`), never the human account's session. `jinnnyang` is the human owner; `mistfolio` has write, not admin, on jinnnyang repos.

## Core principles

1. **Probe first, act second.** Call `probe` (API/auth) or `probe_page` (browser) and classify before any write.
2. **API-first.** `git` + `gh` + REST/GraphQL before browser. The browser is a fallback, not the default.
3. **Single-flight.** One page, one action, one write at a time. No parallel writes to the same resource.
4. **One bot identity.** Do not mix human and bot sessions, cookies, tokens, or billing.
5. **Probe is read-only.** A probe never posts, closes, merges, deletes, or buys.
6. **Stop on suspicion.** 401/403/404-with-scope/429/sudo/2FA/CAPTCHA/unknown: stop, hand off, or back off. Do not loop.
7. **Gate writes.** Destructive or high-impact actions need explicit confirmation and a read-back. See `references/actions.md` §6.
8. **No scraping.** Never call GitHub's internal `_graphql` or scrape HTML. Official API only.
9. **Budget every run.** Default 20 pages/requests per batch; stop when the budget is spent instead of retrying.
10. **One owner per signal layer.** Selectors and DOM facts live in `scripts/probe_page.js`; URL/text patterns live in `scripts/classify.py`'s SITE CONFIG. Never duplicate a regex in both.
11. **Unknown means stop.** `P_UNKNOWN` / `R_UNKNOWN` performs no write and no retry. A screenshot is evidence, not permission to proceed.
12. **Screenshots confirm; the probe classifies.** Take a screenshot before and after a UI write, on handoff, and on an unknown/contradictory state. Do not screenshot every loop.

## Decision contract

```text
observe -> classify -> act -> verify -> (re-probe or stop)
```

`scripts/classify.py` is the single source of truth. It returns:

```python
Decision(
    session="A_OK" | "A_SCOPE_MISSING" | "A_SUDO_REQUIRED" | ...,
    page="P_REPO" | "P_ISSUE_FORM" | "P_PULL" | ...,
    result="R_READY" | "R_SUCCESS" | "R_NOT_FOUND" | ...,
    action="...",
    forbidden=[...],
    handoff=False,
    retry_after=None,
)
```

Precedence: session errors first (auth, sudo, 2FA, captcha, scope, permission, rate limit, network), then page, then result.

## State table (summary)

Full signals and forbidden actions: `references/states.md`.

### Session states

| State | Signal | Action |
|---|---|---|
| A_OK | `gh auth status` OK; no blocking page | Continue |
| A_NO_AUTH | `/login`; `gh auth status` fails | `handOff()`, stop |
| A_SCOPE_MISSING | `gh` stderr “needs the ... scope”; 404 with scope hint | `gh auth refresh -s ...`, then re-probe |
| A_SUDO_REQUIRED | `/sessions/sudo`, “Confirm access” | `handOff()`, stop |
| A_2FA_REQUIRED | 2FA/passkey prompt | `handOff()`, stop |
| A_CAPTCHA | Challenge page/iframe | `handOff()`, stop |
| A_RATE_LIMITED | 429, `Retry-After`, secondary limit | Back off; no immediate retry |
| A_PERMISSION_DENIED | 403, “Must have admin rights” | Stop; report role/scope |
| A_NETWORK_ERROR | timeout, dial, proxy failure | Check proxy, retry once |
| A_UNKNOWN | anything else | Probe again once, then stop |

### Page states

| State | Signal | Allowed action |
|---|---|---|
| P_REPO | `/{owner}/{repo}` | Read/act on repo |
| P_ISSUE_LIST | `/{owner}/{repo}/issues` | List/filter |
| P_ISSUE | `/{owner}/{repo}/issues/{n}` | Comment/close/edit |
| P_ISSUE_FORM | `.../issues/new` | Fill and create |
| P_PULL_LIST | `.../pulls` | List/filter |
| P_PULL | `.../pull/{n}` | Review/merge/comment |
| P_PR_COMPARE | `.../compare/{base}...{head}` | Create PR |
| P_ACTIONS | `.../actions` | Runs/logs/rerun |
| P_PROJECTS | `.../projects` | GraphQL/REST |
| P_DISCUSSIONS | `.../discussions` | GraphQL |
| P_WIKI | `.../wiki` | git |
| P_RELEASES | `.../releases` | Create/edit |
| P_SETTINGS | `.../settings` | Admin-only; check role |
| P_NOTIFICATIONS | `/notifications` | Read/mark |
| P_SEARCH | `/search` | Search API |
| P_NEW_REPO | `/new` | Create repo |
| P_PROFILE | `/{user}`, `/settings/profile` | Profile API/UI |
| P_NOT_FOUND | 404, no scope hint | Check feature/visibility |
| P_EMPTY | 0 results / empty list | Report, stop |
| P_UNKNOWN | anything else | Snapshot, stop |

### Result states

| State | Signal | Action |
|---|---|---|
| R_READY | Form inputs present; no validation error | Submit only if confirmed |
| R_SUCCESS | 2xx and expected resource | Read back once, stop |
| R_EMPTY | 2xx with empty list; `.blankslate` with “No results” | Report empty, stop |
| R_ERROR | `.blankslate` load error (“error while loading”) | Reload once, then stop |
| R_NOT_FOUND | 404 no scope hint | Check feature/visibility |
| R_CONFLICT | 409/422 | Read error, fix input, do not blind retry |
| R_VALIDATION_ERROR | 422 with field errors | Report fields |
| R_UNKNOWN | anything else | Snapshot, stop |

## Workflow

1. **Resolve intent.** Read the user request; pick the smallest API/CLI path. Only fall back to browser for UI-only.
2. **Probe.** Run `python3 scripts/probe.py --repo OWNER/REPO` for API/auth facts. For a browser fallback, write the URL to `<tmp>/github_state_machine/url.txt`, run `ego-browser nodejs < scripts/probe_page.js`, and merge its `page` object into the API probe. Save the JSON.
3. **Classify.** `python3 scripts/classify.py probe.json` (or import `classify`). Do not start acting if `handoff=True` or `session != A_OK`.
4. **Act.** Use the recipe for the page/operation in `references/actions.md`. One action per step.
5. **Verify.** GET the resource or re-probe. If the result is not `R_SUCCESS`, stop and report.
6. **Repeat or stop.** Re-probe between resource-changing steps. Budget the run.

## Browser fallback

- `scripts/probe_page.js` returns raw DOM facts: `url`, `title`, `text`, `headings`, `buttons`, `inputs`, `links`, `captcha`, `blankslate`, `blankslate_text`, `results_count`, `http_status`. It does not decide login/sudo/2FA/CAPTCHA; `classify.py` does.
- Single URL: `<tmp>/github_state_machine/url.txt`. Batch: `<tmp>/github_state_machine/urls.json` (JSON array). The probe writes `page_probe.json` or `page_probes.json` in the same directory.
- Page selection: `page_label.txt` if present, else the last managed page. Use `await task.newPage()` if a page is unresponsive; do not keep probing a stuck page.
- If the page URL is `chrome-error://` (for example `ERR_CONNECTION_TIMED_OUT`), classify returns `A_NETWORK_ERROR`. Fix the browser's proxy first. On macOS, ego lite follows the system proxy; enable Wi-Fi HTTP/HTTPS to `desktop-f10boo7:7897` when direct `github.com:443` fails. Do not reload the same URL in a loop.
- Merge the page object into the API probe before classifying. A UI write still needs the write gate and a screenshot; the browser is not a bypass.

## Auth and scopes

```bash
gh auth status
gh api /rate_limit --jq '.resources | {core,search,graphql}'
```

A 404 is often a missing scope. `gh` prints the fix:

```text
This API operation needs the "user" scope. To request it, run:
gh auth refresh -h github.com -s user
```

`gh auth refresh` is a device flow and exchanges the code at `github.com`, not `api.github.com`. If `github.com:443` is blocked while API calls work, run it with the same proxy as git:

```bash
HTTPS_PROXY=http://proxy:port gh auth refresh -h github.com -s project
```

Automate the device flow with ego-browser:

1. Open `https://github.com/login/device`.
2. Click `Continue as <bot account>`.
3. Fill `input[name="user-code-0..3"]` and `user-code-5..8`, click `input[name="commit"]`.
4. On the authorize page, the button is disabled until the page is focused/visible and the button is in the viewport: `page.cdp("Page.bringToFront")`, scroll into view, `window.focus()`, wait ~1s, then click.
5. If `Confirm access` appears, `handOff()` and stop. Do not ask for or store the password in chat.

Full scope/role matrix: `references/permissions.md`.

## Write gates

Require explicit confirmation for: delete/transfer repo, change visibility, remove collaborators, delete secrets/environments, force push, delete tags/releases, billing, org membership, mass edits. After a write, GET it back once. Never automate billing, 2FA setup, password changes, or security-log/session changes.

For a UI fallback write, show a screenshot of the filled form before clicking, bind the confirmation to the visible title/body/values, and read the result page after. A stale preview is not consent.

## Screenshot policy

- Default verification is an API read-back; screenshots are for UI fallback and visual states.
- Mandatory: before a UI write (merge, delete, settings change), after the write, on `P_UNKNOWN`/`R_UNKNOWN`, on a signal conflict, and on handoff (login, 2FA, CAPTCHA, sudo).
- Use `attach_image(path)` to actually see the screenshot. Store it under `<tmp>/github_state_machine/` or a session directory; fixed `last_*` names or timestamp + retention; clean up when the task ends.
- A screenshot locates and confirms layout; the DOM/probe still owns counts, IDs, and text.
- No vision: use the snapshot/probe and ask the user to look. Do not claim to have seen an image.

## Delivery report

When finishing a state-machine task, report:

1. Capability notes: API/CLI/browser, read/write, background/foreground.
2. The states observed and the one action taken in each.
3. Action recipes and the verify step used.
4. Invariants/budgets honored.
5. Test list and last result (`scripts/test_classify.py`, `scripts/test_fixtures.py`).
6. Known limitations and states intentionally not covered.

## Review

Before shipping a change, run the two-reviewer checklist in `references/review.md`: structure/integration and domain/safety. Fix one batch, rerun tests, and verify only the previous findings.

## References

- `references/states.md` — full state table, precedence, edge cases.
- `references/actions.md` — per-operation recipes (API/CLI/browser) and verification.
- `references/permissions.md` — scope/role matrix, 404/403 diagnosis.
- `references/web-pages.md` — page map and selectors.
- `references/review.md` — structure/safety review checklist and exit criteria.
- `references/field-notes.md` — dated live evidence, error text, and known limits.
