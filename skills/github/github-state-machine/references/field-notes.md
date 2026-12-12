# Field notes

Evidence for selectors, states, and limits. Add a dated line whenever a claim changes.

## 2026-12-11

- `python3 scripts/probe.py --repo jinnnyang/prime-agent` → `A_OK`, `P_REPO`, `R_SUCCESS`; account `mistfolio`; scopes `gist`, `read:org`, `repo`; core remaining 4999.
- `ego-browser nodejs < scripts/probe_page.js` for `https://github.com/jinnnyang/prime-agent/issues/new` → `chrome-error://chromewebdata/`, `ERR_CONNECTION_TIMED_OUT`. The API works while `github.com:443` is blocked; classify returns `A_NETWORK_ERROR`. Resolved later the same day by enabling the system proxy; see below.
- Local issue-form fixture (`file://.../gh_probe_fixture.html`) → 2 inputs, `captcha=false`, `blankslate=false`; merged with an API probe and a GitHub URL, classify returns `P_ISSUE_FORM`, `R_READY`.
- `content is not chrome`: an issue body containing “Confirm access” and “captcha” classifies as `A_OK`, `P_ISSUE`, not sudo/captcha.
- Earlier live writes: gist create → patch → delete (204); label create → delete (204); no residue.
- `gh auth refresh -s project` failed at token exchange: `dial tcp 20.205.243.166:443: connect: operation timed out`; retry with `HTTPS_PROXY` if needed. This is the device-flow path, not an API failure.

## Limits observed

- `ego-browser` may not inherit `HTTPS_PROXY`; configure its profile or system proxy.
- The browser has no HTTP status in the probe; use page title/URL plus the API probe's `http.status`.


## 2026-12-11 live smoke (system proxy on)

- Direct `https://github.com` failed; `-x http://desktop-f10boo7:7897` returned 200 in ~0.9s. `api.github.com` worked either way.
- Enabled the macOS Wi-Fi HTTP/HTTPS proxy (`networksetup -setwebproxystate/​setsecurewebproxystate Wi-Fi on`; server already `desktop-f10boo7:7897`). ego lite picked it up without a restart; browser navigation then worked.
- Read-only page smoke: repo, issue list/detail/form, pull list/detail (merged), Actions, Projects, Wiki (welcome page), Releases, Settings, Notifications, search (0 results), new repo, profile, account settings, device flow, dashboard. All classified `A_OK`; page states matched `references/states.md`.
- Empty states: search `0 results` → `R_EMPTY`; issue list `No results matched` → `R_EMPTY`. Hidden “Uh oh! There was an error while loading” React widgets are ignored by visibility filtering.
- Settings as write collaborator: “You don't have access to repository options” → `P_SETTINGS`, `handoff=True`.
- UI form smoke: opened `/issues/new`, filled title/body with keyboard, screenshot saved, did **not** submit. `page.fill` can fail with “element is not connected” on React inputs; `click` + `keyboard.type` worked.
- Projects API: `gh project list --owner jinnnyang` fails with `missing required scopes [read:project]`; read needs `read:project`, writes need `project`.
- Actions read: `gh api repos/.../actions/workflows` works with the current `repo` scope.
