---
name: opencode-console-web-state-machine
description: Operate the OpenCode Console web UI (opencode.ai/console) with ego-browser as a state machine; not the OpenCode CLI or server admin. Use to check plan, Go usage meters, credit balance, API keys, invoices, and request logs, and to perform gated console actions such as buying credits, creating or rotating API keys, and cancelling or resuming a Go subscription. Detects login, workspace, limit, budget, key-expiry and payment states before acting.
---

# OpenCode Console State Machine

Goal: answer "what is our balance / usage / plan / key status" from one read-only probe, and perform money or credential actions only behind an explicit, content-bound confirmation.

This skill drives the web Console only; it does not manage the OpenCode CLI, model serving, or a local server. `<SKILL PATH>` below means the directory containing `SKILL.md`.

## Quick start

```bash
cd "<SKILL PATH>"
ego-browser nodejs < scripts/probe.js          # read-only; writes /tmp/oc_probe.json
python3 scripts/oc_state.py quota  /tmp/oc_probe.json   # remaining quota only
python3 scripts/oc_state.py report /tmp/oc_probe.json
python3 scripts/oc_state.py json   /tmp/oc_probe.json   # machine-readable
python3 scripts/test_oc_state.py               # 66 offline cases
```

The probe opens/reuses the ego space `opencode console` (page `p1` when present, else the first managed page; never adopts a user tab). With multiple workspaces, write the target id to `/tmp/oc_org.txt` first. It fetches `/console/auth/session`, `/console/api/orgs`, then the workspace endpoints with the `x-org-id` header. It never types a password and never reads cookies out of the browser. If the session is missing, hand off to the user; do not attempt a login flow yourself.

## Core principles

1. **The browser holds the credential.** Never export cookies, never echo an API key token, never paste credentials into a page field on your own.
2. **Probe before you look.** The probe is GET-only. Classify, then open the UI only when the user asked for an action.
3. **Single-flight.** One task space, one page (`p1`), one browser action at a time.
4. **Money and keys are gated.** Buying credits, cancelling/resuming a subscription, and creating/deleting keys require the exact confirmation described in `references/risk-gates.md`.
5. **Do not retry errors.** `401` needs a new key or a login; `402` needs funds; `429` needs a budget change or backoff. Repeating the request cannot fix any of them.
6. **A stale preview is no consent.** Show the dialog, then take the user's answer within 10 minutes, bound to the same amount/key/plan values.

## What the probe reports

| Fact | Source | Note |
|---|---|---|
| account, session expiry | `/console/auth/session` | 401/403 ⇒ AUTH_REQUIRED |
| workspace id, plan, role | `/console/api/orgs`, `/console/api/orgs/current` | `plan` is `go`, `go-plus`, `go-teams`, or null |
| Go meters (5h/week/month) | `/console/api/go/status` | `microCents`; 1 USD = 100,000,000 |
| term end, cancel flag | `/console/api/go/status` | `termEndsAt`, `cancelAtPeriodEnd` |
| balance, prepaid mode | `/console/api/billing/status` | `availableMicroCents` |
| extra usage | `/console/api/go/status` | `useBalance` |
| auto-recharge | `/console/api/billing/auto-recharge` | financial control; report only |
| payment attempts | `/console/api/billing/payment-attempts` | failed/overdue ⇒ stop and hand off |
| keys | `/console/api/service-accounts` | active/expired, expiry, permissions, scopes |
| recent request errors | `/console/api/request-logs` | 401/402/429/5xx reasons |

## State table (summary)

| State | Signal | Action |
|---|---|---|
| AUTH_REQUIRED | session 401/403, no body | `task.handOff()`, ask user to sign in |
| AUTH_EXPIRING | `expiresAt` ≤ 7 days | warn; finish read-only work |
| AUTH_UNKNOWN | session endpoint 5xx | re-probe once; do not assume logout |
| AUTH_EXPIRED | `expiresAt` in the past | hand off; the session cannot be refreshed here |
| ORG_REQUIRED / ORG_FORBIDDEN / ORG_NOT_FOUND | 400 `org_required`, 403, 404 | stop; pick a workspace by hand |
| ORG_AMBIGUOUS | several workspaces, none selected | write `/tmp/oc_org.txt`, re-probe; never use the first silently |
| PROBE_STALE | `checkedAt` > 5 min | re-run the probe before answering |
| GO_ACTIVE | meters < 80% | report |
| GO_LIMIT_WARN / GO_LIMIT_REACHED | any meter ≥ 80% / ≥ 100% | report window + reset; never retry |
| GO_NONE | `hasGoSubscription=false` | report; subscribe only on request |
| CANCEL_PENDING | `cancelAtPeriodEnd=true` | report end date; resume only on request |
| CREDITS_ZERO / CREDITS_LOW | available ≤ 0 / < $5 | report; 402 for paid non-Go requests |
| EXTRA_USAGE_OFF | `useBalance=false` and credits > 0 | report; toggle only on request |
| PAYMENT_FAILED / BILLING_OVERDUE | failed payment attempt / drawer `overdue` | stop; hand off to fix billing |
| KEY_MISSING / KEY_EXPIRING / KEY_EXPIRED / KEY_READONLY | no active / ≤7d / expired / read-only only | report; rotate only on request |
| ERR_401 / ERR_402 / ERR_429_* / ERR_5XX | recent request logs | diagnose; do not retry blindly |

Full table with DOM signals and confidence: `references/states.md`.

## Read recipes

```bash
# balance + meters + keys in one shot
python3 scripts/oc_state.py report /tmp/oc_probe.json
```

- "这个月花了多少" → `activity/overview?range=mtd`, or the probe's `activityGo` (daily cost/tokens/requests). The page's `Cost` is list-price value, not money charged; Go draw is plan usage, not credits.
- "为什么失败了" → probe request logs; 402 = funds, 429 = budget or rate limit, 401 = key; check `limitRpm` on 429.
- "key 还有效吗" → `service-accounts` list; the full key is shown once, so never ask for it back.
- "什么时候续费/到期" → `termEndsAt`, plus `cancelAtPeriodEnd`.

## Gated write recipes

Open the real dialog, read its live values, show them to the user, then require the exact phrase. Never click the final money/key button on a generic "确认".

- **Buy credits**: Settings › Billing › Add credits, or header billing drawer › Add credits. Show amount, method, fee (4.6% + $0.31), total before tax. Confirm `充值 50` (amount must match), then click once and verify the balance/ledger changed.
- **Create API key**: Settings › Service accounts › Add, name it, choose "API key", pick expiration/permissions/IP, show the one-time-secret warning and the code (`创建 key <name> #<code>`), confirm that exact phrase, click Create once, write the secret to a `0600` file, never print it. The code binds name+permission+expiry+IPs.
- **Cancel/resume subscription**: Go › Manage subscription › Cancel subscription. Show "stays active until `<term end>`". Confirm `取消 Go Plus 订阅`, then verify `cancelAtPeriodEnd=true`. Resuming is a separate explicit request.

Receipts and exact token binding: `references/risk-gates.md`. Click flows and dialog text: `references/operations.md`.

## Failure codes

| Code | Meaning | Correct next step |
|---|---|---|
| 401 | invalid/expired key, or session ended | check key status; sign in again; no retry |
| 403 | free-tier outside OpenCode, missing scope, or Go entitlement | read the error; do not retry unchanged |
| 402 | insufficient funds (paid models) | top up or use Go/free models |
| 429 + budget text | policy budget exceeded | stop; owner raises budget; resets on 1st UTC |
| 429 + rate text | RPM limit | back off; respect `limitRpm` |
| 5xx | upstream failure | one retry at most, then report |

## Session lifecycle

```js
const task = await taskSpace("opencode console"); // probe reuses it
// login/captcha/session expiry:
await task.handOff();
// after the user confirms: const task = await takeOverTaskSpace(<id>);
```

Finish with `task.finish({ keep: [] })` when done, unless the user asked to keep a page open.

## Files

- `references/site-map.md` — routes, DOM anchors, API shapes, docs links.
- `references/states.md` — full state table, detection, confidence.
- `references/operations.md` — click-by-click flows and dialog text.
- `references/risk-gates.md` — money/credential rules and receipt contract.
- `scripts/probe.js`, `scripts/oc_state.py`, `scripts/test_oc_state.py`.
