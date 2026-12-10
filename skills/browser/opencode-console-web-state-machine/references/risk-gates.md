# Risk gates and rules

## Gate classes

| Class | Actions | Requirement |
|---|---|---|
| Money | buy credits, auto-recharge rule, subscription cancel/resume/upgrade, budgets, payment method changes | exact amount/plan phrase + live preview + receipt ≤ 10 min |
| Credential | create/rotate/delete API key, change key permissions/expiry | exact name phrase + one-time-secret handling |
| Privacy | training switches, allowed regions | explicit instruction; show current and target state |
| Availability | enable/disable models, web search, MCP/Slack | explicit instruction naming the model/integration |
| Read-only | activity, go, billing view, keys view, logs, audit | none; probe freely |

When in doubt, treat the action as the higher-risk class. For a money/security change without a dedicated `confirm_*`, use `confirm_phrase`: show the exact phrase and values, and require the user to echo the phrase verbatim.

Multiple workspaces: never assume the first. Write the target org id to `/tmp/oc_org.txt` and re-probe; an `ORG_AMBIGUOUS` finding means stop.

## Confirmation contract

1. Open the real dialog and read its live values. Do not paraphrase amounts from memory.
2. Show the user: action, amount/plan/key name, fee/total, method, and what changes.
3. Require an exact phrase that contains the action and the value. The gate is an allowlist: extra words, politeness, or a question are rejected. If the user writes anything else, show the expected line and ask them to repeat it:
   - `充值 50` / `top up 50`
   - `创建 key ci-deploy #4f2a1c` / `create key ci-deploy #4f2a1c`
   - `取消 Go Plus 订阅` / `cancel Go Plus subscription`
4. Reject: bare `确认`, `好的`, `可以`; any negation/deferral (`不`, `先不要`, `别`, `等等`, `算了`, `再想想`, `暂停`); any question mark. Match values as whole tokens: amount `5` must not match `50`, key name `ci` must not match `ci-prod`.
5. Answer must arrive within 10 minutes of the preview, and the receipt timestamp must equal the preview timestamp. Otherwise show the dialog again.
6. Click the final button **once**. Never double-click to "make sure".
7. Verify the result through the API (balance/ledger, key list, `cancelAtPeriodEnd`) before reporting success.

## Receipt binding

`oc_state.py` exposes `credits_total`, `credits_token`, `key_token`, `write_receipt`, `confirm_money`, `confirm_key_create`, `confirm_cancel_subscription`.

Receipt example (`/tmp/oc_credits_receipt.json`):

```json
{"action":"credits","values":{"amount":50,"method":"payment_method_...","total":52.61,"token":"<sha256(amount|method)[:12]>"},
 "user_text":"充值 50","preview_ts":1796710800000}
```

Rules:

- `write_receipt(..., preview_seen=True)` only after the screenshot/dialog was actually shown.
- The click script recomputes the token from the live dialog values and re-runs `confirm_*`; mismatch, missing or stale receipt ⇒ no click.
- Token inputs: credits = `f"{amount:.2f}|{method}"`; key = name + permissions + expiry days (0 = Never) + stripped/sorted IPs; cancel = `f"{product}|{termEndsAt}"`.
- Never edit a receipt by hand to make a gate pass.

## Credential handling

- The full key (`oc_sk_...`) is shown once, immediately after creation.
- Write it directly to a `0600` file at the path the user chose. Probe and receipt files are written `0600`; never loosen them. Do not print it, echo it, put it in a chat message, a log line, a screenshot, or a shell history.
- Prefer the consumer's own secret store; if the user asks to put it in an env file, create the file with `0600` and confirm the path.
- Never copy cookies/session tokens out of ego-browser; the browser is the credential holder.
- Never type a password, OTP, or payment credential. Use `task.handOff()`.

## Handoff triggers

- Login/signup, SSO, 2FA.
- CAPTCHA or human verification.
- Payment approval (WeChat Pay, 3-D Secure, Alipay, UPI, Link).
- Workspace switcher when the target workspace is not visible.
- Any dialog whose wording differs materially from `references/operations.md`.
- A failed or overdue payment (`payment-attempts`, drawer `overdue`): never retry the charge; the user fixes the method.

Do not retry or route around a stop.

## Retry and rate rules

- 401: no retry. Check the key or sign in again.
- 402: no retry. Funds are zero; top up or change model.
- 429 budget: no retry. An owner must change the policy; resets on the 1st at 00:00 UTC.
- 429 rate: back off at least the window implied by `limitRpm`; one probe after the backoff.
- 5xx: at most one retry, then report.
- Probe at most once per 30 seconds per workspace; page actions sequentially, one page.

## Session and data rules

- Console session expiry is reported by `/console/auth/session.expiresAt`; expiry means AUTH_REQUIRED, not a reason to try a refresh flow silently.
- Request logs can contain prompts and tool names. Read only what the question needs; never copy user content into notes or the repo.
- Do not modify the audit trail, invoices, or payment methods as a side effect of a read task.
- Credentials, cookies, and key values never enter 共享上下文仓库（agent-context）, skills, or JSONL artifacts.
