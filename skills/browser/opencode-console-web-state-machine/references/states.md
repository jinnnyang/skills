# State table

`classify()` in `scripts/oc_state.py` is the single source of truth. Severity order: critical > warn > info.

Detection input is the probe (`scripts/probe.js`): API statuses/bodies, page URL/title, optional recent request logs. No DOM scraping is required for the list below. DOM signals are given for manual confirmation.

## Auth and workspace

| State | API signal | DOM signal | Action |
|---|---|---|---|
| AUTH_OK | session 200 with user | avatar menu shows email | proceed |
| AUTH_REQUIRED | session 401 `{"_tag":"SessionQueryFailed","message":"Not authenticated"}` (also orgs 401), or 403 | `/console` shows marketing page with Sign in / Get started | `handOff()`; never type credentials |
| AUTH_EXPIRING | `expiresAt` ≤ 7 days | — | warn, finish read-only work |
| AUTH_UNKNOWN | session 5xx | — | re-probe once; do not assume the session is invalid |
| AUTH_EXPIRED | `expiresAt` in the past | login page | hand off; expired sessions are not refreshable here |
| ORG_REQUIRED | orgs empty, or org current 400 `org_required` | workspace picker | hand off; pick/create workspace |
| ORG_FORBIDDEN | org current 403 | access denied | hand off |
| ORG_NOT_FOUND | org current 404 or bad URL id | empty/error shell | open `/console/api/orgs`, pick a real org |
| ORG_AMBIGUOUS | `orgs` has 2+ entries and no explicit id | workspace switcher | write `/tmp/oc_org.txt`, re-probe |
| PROBE_STALE | `checkedAt` older than 5 min | — | re-run the probe before answering |

Plan coverage (docs): Go and Go Plus cover the subscriber and the workspace's keys; other members pay from balance/free models. Go Teams gives each member a limit and excludes service accounts.

Confidence: AUTH_REQUIRED/ORG_REQUIRED observed; FORBIDDEN/NOT_FOUND inferred from HTTP semantics.

## Go plan and meters

Meters come from `go.status.access.meters.{fiveHour,week,month}` with `limitMicroCents` / `usedMicroCents`.

| State | Signal | Action |
|---|---|---|
| GO_ACTIVE | all meters < 80% | report; no action |
| GO_LIMIT_WARN | any meter ≥ 80% | report the window, percent, reset time |
| GO_LIMIT_REACHED | any meter ≥ 100% | stop paid requests in that window; wait for reset, switch to free models, or enable extra usage (needs credits + toggle) |
| GO_NONE | `hasGoSubscription=false` | report; open subscribe only on request (a go/status 404 with `hasGoSubscription=true` is GO_UNKNOWN) |
| GO_UNKNOWN | org present but go/status missing | snapshot the Go page before concluding |
| CANCEL_PENDING | `cancelAtPeriodEnd=true` | report `termEndsAt`; resume only on request |
| RENEWAL_SOON | `termEndsAt` ≤ 3 days | report date; never change payment method unprompted |

Window semantics (docs): the 5-hour window starts on first use and allows 20% of the monthly allowance per window; the weekly window allows 50% of the month and resets Monday 00:00 UTC; the monthly window resets on the subscription date (03:35 UTC in the observed account). The UI may show a slightly different whole-number percent than the exact meter; prefer the meter for arithmetic.

## Balance and billing

| State | Signal | Action |
|---|---|---|
| CREDITS_ZERO | `availableMicroCents` ≤ 0 | paid non-Go requests fail 402; Go requests still use plan limits |
| CREDITS_LOW | available < $5 | report |
| EXTRA_USAGE_OFF | `useBalance=false` **and** credits > 0 | credits will not cover Go overage; report only |
| AUTORECHARGE_OFF | `autoRecharge.enabled=false` | financial control; report only |
| AUTORECHARGE_FAILED | `autoRecharge.failureReason` set | stays off until reset; hand off to fix the method |
| BILLING_INVOICED | `canPurchaseCredits=false` (invoiced billing) | do not run add-credits; hand off |
| PAYMENT_FAILED | a payment attempt has `status` failed/requires_action/canceled | stop; hand off to fix the method; never retry the charge |
| BILLING_OVERDUE | drawer `overdue=true` | stop paid requests; hand off |
| Billing drawer | header `Billing` / `B` | live meters + credits + auto-recharge + usage |

`billingMode=prepaid`, `mode=pay-as-you-go` is the normal personal setup. Do not infer a failed payment from balance alone; check `billing/drawer/status` (`overdue`, `funded`) and `payment-attempts`.

## Credentials

| State | Signal | Action |
|---|---|---|
| KEY_MISSING | no key with `status=active` | create only on explicit request; full key is shown once |
| KEY_EXPIRING | active key `expiresAt` ≤ 7 days | report name/date; rotate on request |
| KEY_EXPIRED | key `status=expired` (or active with a past expiry) | normal after rotation; ignore or clean up on request |
| KEY_READONLY | every active key has `permissions=read-only/readonly/read` or scopes exactly `{models:read}` | can list models, cannot call them; create a request-scoped key on request |

Per-key facts available without revealing the secret: name, permissions, scopes, `tokenHint`, expiry, last use. Never request or display the full `oc_sk_...` value.

## Request errors (from logs or API responses)

| State | Signal | Meaning | Correct step |
|---|---|---|---|
| ERR_401 | statusCode 401 | key invalid, revoked, or expired | check key; no retry |
| ERR_403 | statusCode 403 | free-tier model outside OpenCode, missing key scope, or Go entitlement | read the message; no retry unchanged |
| ERR_402 | statusCode 402, "Insufficient account funds" | balance is zero | top up or switch to Go/free |
| ERR_429_BUDGET | 429 + "budget"/"policy" | monthly policy budget hit | owner raises budget; resets 1st UTC |
| ERR_429_RATE | 429, no budget text | RPM/limit | back off; respect `limitRpm` |
| ERR_5XX | 5xx | upstream | one retry, then report |
| ERR_UNKNOWN | other non-null `errorCode` | — | open the log entry details |

403 on a free-tier model outside OpenCode is documented: free chat models only work inside OpenCode even with a key.

## Pages

URL-derived: PAGE_ACTIVITY, PAGE_GO, PAGE_BILLING, PAGE_KEYS, PAGE_MODELS, PAGE_LOGS, PAGE_AUDIT, PAGE_CONTROLS, PAGE_SLACK, PAGE_MCP, PAGE_BYOK, PAGE_SETTINGS, PAGE_ACCOUNT, PAGE_DOCS, PAGE_UNKNOWN.

PAGE_UNKNOWN is emitted as a warning finding: snapshot the page and re-classify from visible text.

## Confidence notes

- Observed live: auth 200, org/plan, all three meters, zero balance, auto-recharge off, expired+active keys, cancel dialog, add-credits dialog, add-key form, logs, paid payment attempts.
- Docs-only: 402/429/403 bodies, budget policy failures, invoiced billing, SSO/SCIM.
- Not observed: logged-out DOM (profile is logged in), team workspace, Go Teams billing, free-only workspace. Treat these as medium confidence; snapshot before writing.
