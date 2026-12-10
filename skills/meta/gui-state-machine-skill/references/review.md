# Review protocol

Two independent reviewers, bounded scope, written findings, one fix batch per round.

## Reviewer A — structure and integration

Checks:

- Every documented state is reachable, or marked "not implemented".
- State precedence in code matches `states.md`.
- No contradictory instructions between `SKILL.md` and references.
- Every script path exists; every snippet uses real API signatures.
- Assertions are not optional when they are described as gates.
- Tests cover each state and each known bug. (This template ships a smoke test; every generated skill must add site-specific tests.)
- Frontmatter, name, and directory are valid.
- Screenshot timing is specified: mandatory before/after writes, on unknown/contradiction, and on handoff; not in routine loops.
- The skill says which artifact comes first: screenshot for visually dense pages, snapshot/probe for text, forms, counts, and IDs.
- Site facts have one owner per layer: selectors in `probe.js`, text/URL patterns in `classify.py`; no regex in both. References are relative; no absolute home paths; the browser adapter is documented separately from policy.
- The no-vision fallback is stated: use snapshot/probe and ask the user to look.

## Reviewer B — domain and safety

Checks:

- Can any write happen without an explicit gate? Try to construct a bypass.
- Can content (post body, card title, comment) trigger a penalty state?
- Are login, captcha, and rate-limit recoveries safe, or do they encourage retries?
- Are budget and single-flight rules real, or only prose?
- Is "unknown" fail-closed for writes?
- Does the recovery table distinguish page/site/account levels?
- Is evidence grading honest (first-hand vs second-hand vs AI summary)?

## Round protocol

1. Reviewer reads the skill and runs tests.
2. Reviewer writes findings to a file, not into the skill.
3. Findings are severity-ranked: blocker, major, minor. Each has file:line and a concrete fix.
4. Author fixes one batch, runs tests, replies with item -> change mapping.
5. Next round verifies **only the previous findings**. New scope goes to a separate round.
6. Repeat until exit criteria.

Do not let a reviewer rewrite the skill. Review is a gate, not a collaboration on prose.

## Exit criteria

- 0 blockers.
- 0 majors that affect a write or recovery path.
- All tests pass.
- No known bypass of the write gate.
- Unknown state performs no write and no retry.
- Remaining minors are fixed or explicitly documented as limitations.

"Reviewer says it looks good" is not a criterion.

## Test matrix

At minimum:

| Area | Cases |
|---|---|
| States | one fixture per state, including unknown |
| False positives | penalty words in note body, card title, comment, sidebar |
| Empty vs load error | explicit empty marker vs blank page |
| Login | `/login` URL, host-only login page, mid-session expiry |
| URL forms | canonical and alternate note/search URLs |
| Publish gate | not ready, uploading, disabled button, empty title/body, no image, swapped image with same text |
| Confirmation | exact, negated, question, generic "确认" |
| Receipt | missing, expired, changed content, different page, already used |
| Retry | published / not found / manager not checked |
| Budget | search limit, session time, write/day |
| Captcha | 1st, 2nd, 3rd in 24h |
| Probe schema | missing required key, `errors` key missing, wrong key names |
| Portability | moved directory, new site config, no absolute paths, no duplicate regex |

## Common findings

- Gate function prints a boolean but the click script does not read it.
- Timestamps and tokens are optional, so "verify" is opt-in.
- A generic confirmation word passes an unrelated answer.
- Risk regex scans the whole snapshot, so a post about captchas stops the session.
- A state is documented but unreachable.
- A selector matches hidden duplicates.
- A Node script uses `window`, `document`, or `location` at top level; those do not exist outside `page.evaluate`.
- The click script uses a stale receipt or does not verify the live form.
- The recovery table omits page vs site vs account levels.

## Deliverable review

Before delivery, read the skill as a new operator:

- Can they tell where they are?
- Can they tell what not to do?
- Can they recover without guessing?
- Can they verify a write?
- Do they know which states are out of scope?
