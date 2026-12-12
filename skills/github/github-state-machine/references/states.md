# GitHub states

`classify()` in `scripts/classify.py` is the single source of truth. This file explains the table; if the two disagree, fix the code first.

## Precedence

1. Browser navigation failure (`chrome-error://`) → `A_NETWORK_ERROR`
2. `A_SUDO_REQUIRED` — `/sessions/sudo`
3. `A_2FA_REQUIRED` — `/sessions/two-factor` or OTP input
4. `A_CAPTCHA` — captcha container/iframe
5. `A_NO_AUTH` — no token, login page, or login form
6. `A_SCOPE_MISSING` — `gh` scope hint
7. `A_PERMISSION_DENIED` — 403 admin/role error
8. `A_RATE_LIMITED` — 429 / `Retry-After`
9. `A_NETWORK_ERROR` — API timeout/dial/proxy
10. `A_OK`
11. Page state from URL/DOM
12. `P_NOT_FOUND` / `P_EMPTY`
13. `P_UNKNOWN`

This order matches `classify_session()`. The browser-error check is before auth because the page never loaded; the API network check is after rate limit.

Platform chrome is signal; user content is not. A user writing “admin rights” in an issue is content. A toast saying “Must have admin rights” is chrome.

## Session states

| State | Structural signal | Allowed action | Forbidden |
|---|---|---|---|
| A_OK | `gh auth status` OK, or token via `GH_TOKEN`; no blocking page | Continue to page/action | — |
| A_NO_AUTH | `gh auth status` fails; URL `/login`; login/password inputs | `handOff()`, stop | Typing credentials, guessing tokens |
| A_SCOPE_MISSING | `gh` stderr `needs the "<scope>" scope`; REST 404 with `gh` hint | `gh auth refresh -s <scope>` (device flow) | Retrying the same call; adding all scopes blindly |
| A_SUDO_REQUIRED | `/sessions/sudo`; password/passkey input | `handOff()`, stop | Automating password/2FA |
| A_2FA_REQUIRED | `/sessions/two-factor`; `otp`/`one-time-code` input | `handOff()`, stop | Guessing codes |
| A_CAPTCHA | Captcha container/iframe (`page.captcha`) | `handOff()`, stop | Retrying, switching accounts/IP |
| A_RATE_LIMITED | 429; `Retry-After`; `X-RateLimit-Remaining: 0`; “secondary rate limit” | Back off, honor `Retry-After`, retry once after reset | Tight retry loop, multiple tokens |
| A_PERMISSION_DENIED | 403; “Must have admin rights”; “Resource not accessible by integration” | Stop, report role/scope | Retrying, using a human token |
| A_NETWORK_ERROR | timeout, `dial tcp ... operation timed out`, DNS, proxy, `chrome-error://` | Check proxy, retry once | Infinite retry |
| A_UNKNOWN | anything else | Re-probe once, then stop | Guessing |

## Page states

| State | URL/structure | Allowed action | Forbidden |
|---|---|---|---|
| P_REPO | `/{owner}/{repo}`; repo nav; “Add file”/“Code” | Read repo; choose sub-page | Treating a 404 as a repo |
| P_DASHBOARD | `/dashboard` | Read-only; use API for data | Acting from the feed |
| P_GLOBAL_ISSUES | `/issues` | Use `gh issue list`/search | Scraping |
| P_GLOBAL_PULLS | `/pulls` | Use `gh pr list`/search | Scraping |
| P_ACCOUNT_SETTINGS | `/settings/*` | API for profile/emails/keys; hand off for security/billing | Automating password/2FA/billing |
| P_DEVICE_FLOW | `/login/device` | Follow the device-flow recipe; hand off at sudo | Guessing credentials |
| P_SUDO | `/sessions/sudo` | Hand off; stop | Any write or scope change |
| P_ISSUE_LIST | `/{owner}/{repo}/issues`; “New issue” | List/filter; open one | Scraping virtualized lists |
| P_ISSUE | `/{owner}/{repo}/issues/{n}`; “Add a comment”, “Close issue” | Comment/close/edit | Editing without reading current state |
| P_ISSUE_FORM | `.../issues/new`; title/body inputs | Fill; create | Submitting empty/duplicate |
| P_PULL_LIST | `.../pulls`; “New pull request” | List/filter; open one | — |
| P_PULL | `.../pull/{n}`; “Conversation”, review buttons | Review/comment/merge | Merge before checks/approval |
| P_PR_COMPARE | `.../compare/{base}...{head}`; “Create pull request” | Create PR | Creating a PR with no commits |
| P_ACTIONS | `.../actions`; workflow list/runs | List/run/rerun/cancel | Rerunning a failing run blindly |
| P_PROJECTS | `.../projects`; “Projects” | GraphQL/REST | Assuming classic Projects |
| P_DISCUSSIONS | `.../discussions`; 404 if disabled | GraphQL | Treating 404 as permission |
| P_WIKI | `.../wiki`; “Wiki” | git clone `.wiki.git` | Assuming `.wiki.git` exists |
| P_RELEASES | `.../releases`; “Draft a new release” | Create/edit/upload | Deleting releases without confirmation |
| P_SETTINGS | `.../settings`; “Settings: owner/repo” | Read; admin actions | Write collaborator trying admin actions |
| P_NOTIFICATIONS | `/notifications`; inbox | List/mark read/done | Bulk-marking without a filter |
| P_SEARCH | `/search`; results | Search API | Scraping result pages at scale |
| P_NEW_REPO | `/new`; “Create a new repository” | Create repo | Creating in the wrong owner |
| P_PROFILE | `/{user}`, `/settings/profile` | Profile API/UI | Editing the human profile |
| P_NOT_FOUND | 404 page, no scope hint | Check feature/visibility | Retrying the same URL |
| P_EMPTY | `.blankslate` / explicit `page.empty` | Report, stop | Repeating the same query |
| P_UNKNOWN | anything else | Snapshot, stop | Guessing |

## Result states

| State | Signal | Action |
|---|---|---|
| R_READY | Form inputs present; no validation error | Submit only after confirmation |
| R_SUCCESS | 2xx; expected resource in response | Read back once, stop |
| R_EMPTY | 2xx with empty list; `.blankslate` with “No results” | Report empty, stop |
| R_ERROR | `.blankslate` load error (“error while loading”) | Reload once, then stop |
| R_NOT_FOUND | 404, no scope hint | Check feature/visibility |
| R_DISABLED | 403 “disabled” (Dependabot, security feature) | Enable via settings or stop |
| R_CONFLICT | 409/422 | Read error, fix input; no blind retry |
| R_VALIDATION_ERROR | 422 with field errors | Report fields |
| R_UNKNOWN | anything else | Snapshot, stop |

## Composite decisions

| Session | Page | Result | Decision |
|---|---|---|---|
| A_OK | P_ISSUE_FORM | R_READY | Create issue via API after confirmation |
| A_OK | P_PULL | R_READY | Review/merge via API after checks |
| A_SCOPE_MISSING | any | any | Refresh scope, re-probe; do not act |
| A_SUDO_REQUIRED | any | any | Handoff; stop |
| A_PERMISSION_DENIED | P_SETTINGS | any | Stop; admin required |
| A_RATE_LIMITED | any | any | Backoff; no write |
| A_OK | P_WIKI | R_NOT_FOUND | Wiki git repo missing; create first page via UI |
| A_OK | P_DISCUSSIONS | R_NOT_FOUND | Discussions disabled; enable via settings (admin) |
| A_OK | P_NOT_FOUND | R_NOT_FOUND | Feature absent or no visibility; do not retry |

## Edge cases

- **404 vs scope.** 404 with a `gh` scope hint = `A_SCOPE_MISSING`. 404 without = `P_NOT_FOUND` (feature off/visibility). 403 with “admin” = `A_PERMISSION_DENIED`.
- **Wiki.** The web page can show a welcome placeholder while `.wiki.git` returns 404. That is `R_NOT_FOUND`; create the first page in the UI, then clone.
- **Discussions.** Disabled repos return a 404 page; GraphQL `hasDiscussionsEnabled=false`. Do not treat as auth failure.
- **Projects V2.** `read:project` is required even for reads; 404/`INSUFFICIENT_SCOPES` = `A_SCOPE_MISSING`.
- **Workflow files.** Pushing `.github/workflows/*` without `workflow` scope fails at git push, not at the API probe. Check scopes before a workflow edit.
- **Write collaborator.** `/settings` shows “You don't have access to repository options”; that is `A_PERMISSION_DENIED` for admin actions, not a bug.
- **Sudo.** Any scope change, collaborator change, visibility change, or transfer can trigger `/sessions/sudo`. Hand off.
- **Network/proxy.** `api.github.com` may work while `github.com` times out. `gh auth refresh` uses `github.com`; set `HTTPS_PROXY` if needed.
