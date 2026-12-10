# Operations (click flows)

All flows assume a healthy probe. If the probe says AUTH_REQUIRED or ORG_REQUIRED, stop and hand off first.

## 1. Status / balance / usage (read-only)

```bash
ego-browser nodejs < scripts/probe.js
python3 scripts/oc_state.py quota  /tmp/oc_probe.json   # left / limit per window
python3 scripts/oc_state.py report /tmp/oc_probe.json
```

Report: account, workspace, plan, three meters with reset times, credits, extra usage, auto-recharge, term end, key list, findings.

For a screenshot or a visual check, open `/console/<org>/activity` (balance card + meters) or the header billing drawer (button labelled `Go Plus NN% used` / `Billing`, also `B`).

## 2. Daily cost / per-model usage

Open `/console/<org>/activity/overview?range=mtd`. `Cost` is the list-price value of requests, not money charged.

- Header: `Cost`, `Requests`, `Tokens`, comparison vs previous period.
- Charts: Daily Cost (Cost/Tokens toggle).
- `Usage by Model` table: requests, input, cache read/write, output, cost.
- Range selector: `This month` button; also 7d/30d/custom in the menu.
- Go plan draw is separate from credits; only extra usage or non-Go paid models charge the balance.

## 3. Buy credits (money gate)

Entry points: `Settings › Billing › Add credits`, header drawer `Add credits`, or `Activity` credits card `Add credits`.

Dialog `Credits / Add credits`:

1. Amount: `$10`, `$50`, `$100`, or `Other`.
2. Payment method: shows the default (e.g. `WeChat Pay`).
3. Live summary: `Credits $NN.NN`, `Processing fee · 4.6% + $0.31`, `Total before tax`, `Invoiced to <company>`.
4. Buttons: `Cancel`, `Continue to payment`. If `billing/status.canPurchaseCredits` is false, this is invoiced billing: do not run this flow.

Procedure:

- Read the live dialog; show amount, method, fee, total before tax to the user.
- Require exact confirmation `充值 <amount>` (or `top up <amount>`), same amount, within 10 minutes.
- Write the receipt before clicking:

```python
import sys; sys.path.insert(0, "<SKILL PATH>/scripts")  # 替换为包含 SKILL.md 的目录
import oc_state as oc
total = oc.credits_total(50)
vals = {"amount": 50, "method": method_id, "total": total["total"],
        "token": oc.credits_token(50, method_id)}
oc.write_receipt("/tmp/oc_credits_receipt.json", "credits", vals, user_text,
                 preview_ts_ms=preview_ts, preview_seen=True)
```

- Validate immediately before clicking: `oc.confirm_money(user_text, 50, method_id, "/tmp/oc_credits_receipt.json", preview_ts)`.
- Click `Continue to payment` once. If a 3DS/WeChat confirmation appears, hand off to the user.
- Verify: `billing/status.availableMicroCents` rose by the credit amount (fee is extra), or the ledger has a new entry. If the page cannot confirm, stop and report — do not click again.

## 4. Create a service-account API key (credential gate)

Open `Settings › Service accounts`, click `Add`.

Step 1 dialog `Add Service Account`:

- `Name` (placeholder `CI Pipeline`).
- `Where will it run?`: `GitHub Actions`, `Custom OIDC`, or `API key`.
- Name must be filled before `API key` can be chosen.

Step 2 (after choosing `API key`):

- `Expiration`: default `90 days`, `Change` for Never/1/7/30/custom (1–365).
- `Permissions`: `Models only` (docs: Restricted to model scopes), `Read only`, `Full access` (docs: All), `Custom`.
- `Allowed IP addresses`: one IPv4/IPv6 or CIDR per line, up to 64; blank = any.
- `Cancel`, `Create`.

Procedure:

- Ask for name, expiry, permission level and IPs if not given. Default suggestion: Models only, 90 days, any IP only if the user agrees (prefer a CIDR). Check the dialog's default: it is often `All` (docs: All), so switch it explicitly.
- Show the values and the warning that the full key is shown once. Compute `code = oc.key_code(name, permission, expiry_days, ips)` and show `创建 key <name> #<code>`.
- Require that exact phrase within 10 minutes; the code binds name+permission+expiry+IPs.
- Click `Create` once. Capture the one-time secret and write it to a `0600` file chosen with the user (never print, never paste into chat, never screenshot).
- Verify the new key appears with `status=active`; then optionally test it with a models list call.

Personal keys: open `/console/account` (account menu → Account settings) → `Personal API keys` → `Add API key`. Dialog: `Workspace` (Personal), `Key name` (placeholder `Deploy script`), `Expiration` (default 90 days), `Permissions` (Models only / Read only / Full access / Custom), `Cancel`/`Create`. Same one-time-secret rule.

## 5. Rotate a key

1. Create the replacement (flow 4) and verify it works.
2. Update the consumer (environment file on the machine that uses it).
3. Only then disable/delete the old key, with a separate explicit confirmation naming the old key.
4. Never delete first: an expired key cannot be renewed.

## 6. Cancel / resume the Go subscription (money gate)

Open `/console/<org>/go` → `Manage subscription`.

Dialog `Billing / Manage subscription` shows: plan cards (`Go $10`, `Go Plus $40 · Current`, `Go Teams $20/person`), `Next payment $40.00 on <date>`, `Billing cycle`, `Payment method WeChat Pay`, `Cancel`, `Cancel subscription`.

Click `Cancel subscription` → confirmation `Cancel Go Plus?` with text: stays active until `<date>` and won't renew; email reminder 3 days before; buttons `Keep subscription`, `Continue cancellation`.

Procedure:

- Show plan, amount, next payment date, and the exact "stays active until" sentence.
- Require `取消 Go Plus 订阅` (plan-specific) within 10 minutes.
- Write and validate the cancel receipt (`oc.confirm_cancel_subscription`, token binds product + term end).
- Click `Continue cancellation` once.
- Verify `/console/api/go/status` now returns `cancelAtPeriodEnd=true` and the same `termEndsAt`.
- Resuming is a new explicit request; reopen the dialog and look for a resume/undo action. Never assume it is the same button.

## 7. Diagnose a failed request

Open `${org}/activity/logs` (filters: `Inference`, `API`, `Tools`; range `Last 7 days`).

Row fields: time, status, model, user, TTFT, tokens, cost. Click a row for error code, attempts, `limitRpm`, region.

- 401 → key status; open Service accounts, check `status`/`expiresAt`.
- 402 → `billing/status.availableMicroCents == 0`; top up or switch models.
- 429 with budget text → Controls › policies; owner must raise the budget (resets 1st UTC).
- 429 without budget → rate limit; read `limitRpm` and back off.
- 403 free-tier outside OpenCode → use the model from inside OpenCode.

## 8. Auto-recharge, budgets, resume/upgrade, payment methods

These change money behavior without a dedicated `confirm_*`. Use the generic gate:

```python
oc.confirm_phrase(user_text, phrase, receipt_path, preview_ts, action="phrase")
```

- Auto-recharge: open `Settings › Billing › Auto-recharge › Add rule`; show threshold, amount, default method and fee. Phrase: `开启自动充值 <threshold> <amount>`.
- Budgets: `Controls › Add policy`; show audience, scope, limit. Phrase: `设置预算 <audience> <amount>`.
- Resume/upgrade: `Go › Manage subscription`; show target plan and next payment. Phrase: `恢复 <plan> 订阅` or `升级 <plan>`.
- Payment method: always hand off to the user; never enter card/WeChat/Alipay details.

## 9. Other gated screens

- `Models`: per-model action toggles enable/disable. Changing enabled state affects what members can call. Gate with an explicit "启用/禁用 <model>" confirmation.
- `Controls`: reservations and policies (budgets). Money-affecting; gate every change.
- `Settings › Privacy`: training switches and regions. Privacy-affecting; gate.
- `Settings › General`: OpenCode Web Search ($0.01 per successful search, from balance) and member publishing. Gate.
- `Speed test`: runs a warm-up, five requests and an 8 MB upload. Run only on request.
- `Slack` / `MCP` / `BYOK`: integrations; never paste provider keys without explicit instruction.
