# Review protocol for the GitHub state machine

Two bounded reviews. Findings go to a file, not into the skill. One fix batch per round.

## Reviewer A — structure and integration

- Every state in `references/states.md` is reachable by `classify()`, or marked "not implemented".
- Precedence in `classify.py` matches `references/states.md`.
- `SKILL.md` and references do not contradict each other.
- Every script path exists; snippets use real `gh`/API signatures.
- Selectors live only in `scripts/probe_page.js`; URL/text patterns live only in `scripts/classify.py`'s SITE CONFIG. No regex appears in both.
- No absolute home paths in code; temp files use `os.tmpdir()`/`tempfile`.
- Screenshot timing is stated: before/after UI writes, on unknown/contradiction, and on handoff; not in routine loops.
- No-vision fallback is stated.
- Tests cover each state and each known bug; `scripts/test_classify.py` and `scripts/test_fixtures.py` pass.
- Frontmatter name matches the directory; description is non-empty.

## Reviewer B — domain and safety

- Can any write happen without an explicit gate? Try to construct a bypass.
- Can user content (issue title, comment, README) trigger a penalty/auth state? Platform chrome only.
- Are login, CAPTCHA, 2FA, sudo, and rate-limit transitions safe, or do they encourage retries?
- Is `P_UNKNOWN`/`R_UNKNOWN` fail-closed for writes and retries?
- Are budget and single-flight rules real, or only prose?
- Does the recovery table distinguish session (auth/scope), page (feature/visibility), and result (validation/conflict) levels?
- Is the bot identity separated from the human account and its billing/2FA?
- Are destructive actions gated with a read-back?
- Are 404-with-scope and 404-feature-disabled distinguished?
- Are Projects/Discussions/Wiki limitations documented (scope, GraphQL-only, git-only)?

## Round protocol

1. Reviewer reads the skill and runs both test scripts.
2. Findings are severity-ranked: blocker, major, minor; each has file:line and a concrete fix.
3. Author fixes one batch, runs tests, maps each finding to a change.
4. Next round verifies only the previous findings; new scope is a separate round.
5. Do not let a reviewer rewrite the skill.

## Exit criteria

- 0 blockers.
- 0 majors affecting a write or recovery path.
- Both test scripts pass.
- No known bypass of the write gate.
- Unknown state performs no write and no retry.
- Remaining minors are fixed or documented as limitations.

## Test matrix (minimum)

| Area | Cases |
|---|---|
| Session | auth OK, no auth, scope hint, sudo, 2FA, CAPTCHA, 403 admin, 429, network error |
| Pages | repo, issue list/detail/form, pull list/detail/compare, actions, projects, discussions, wiki, releases, settings, notifications, search, new repo, profile, account settings, device flow, dashboard |
| Results | success, empty, not found, disabled, conflict, validation, unknown |
| Edge cases | 404 with scope vs feature disabled; wiki 404 with welcome page; Projects scope; write collaborator vs admin; content text does not trigger a penalty |
