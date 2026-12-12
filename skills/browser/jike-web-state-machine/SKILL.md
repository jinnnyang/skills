---
name: jike-web-state-machine
description: Operate the Jike (即刻) web app with ego-browser as a state machine. Classify the current page (login QR, expired QR, rate limit, following feed, notifications, collection, profile, detail, unknown) from a probe, then take the one safe next action. Use when reading the Jike feed or favorites, checking notifications or joined circles, scanning a login QR relayed into a text-only chat, or publishing a post with a preview/confirmation gate.
---

# Jike Web State Machine

Jike web (web.okjike.com) has no stable public API contract; the SPA is the source of truth. This skill tells you **where you are** and **what is safe to do next**. It is a policy, not a click script.

## Capability ladder

1. In-page API with the session token (`localStorage.JK_ACCESS_TOKEN`) — best for bulk reads (collections, notifications). Endpoints and verified payloads in `references/operations.md`.
2. DOM/affordance probe via ego-browser — page identity, QR canvas, card counts.
3. Pixels — only for the QR code and for write previews.

Never automate login or captcha; hand the QR to the user (see the `qr-login-relay` skill for rendering it as text).

## Probe + classify

The probe returns facts; `scripts/jike_state.py` decides:

```python
from jike_state import classify
state = classify({
    "url": await page.url(),
    "notices": [...],            # platform toasts only, e.g. 操作过于频繁
    "has_qr_canvas": bool,
    "qr_expired": bool,
    "has_token": bool,
    "cards": int,
})
```

Precedence is fixed: rate-limit notice → login/expired → collection → notification → my topics → following → profile → detail → unknown. Unknown has no allowed action: stop and re-probe.

## States

| State | Key signals | Allowed action | Exit |
|---|---|---|---|
| `rate_limit` | platform notice 操作过于频繁 / 访问太频繁 | wait (session budget) | probe again later; do not retry the same write |
| `login_qr` | `/login` + QR canvas + "可使用即刻 App扫码" | show_qr / wait_login | URL leaves `/login` |
| `login_expired` | QR canvas + 已过期 | refresh_login (new QR, new uuid) | fresh QR shown |
| `login_wall` | `/login` without QR, or no token | refresh_login | token present |
| `following` | `/following` or `/`, compose box | read | navigate |
| `notification` | `/notification` | read | navigate |
| `collection` | `/u/<id>/collection` | read, scroll | navigate |
| `my_topics` | `/u/<id>/topic` | read | navigate |
| `profile` | `/u/<id>` | read | navigate |
| `detail` | `/post/...` | read | back |
| `unknown` | none of the above | stop | re-probe |

## Reading favorites

`/u/<id>/collection` renders inside `.mantine-ScrollArea-viewport` and virtualizes cards (`._post_160sp_5`). Scrolling `window` does nothing. For a complete list, prefer the API recipe in `references/operations.md`; for a quick look, scroll the viewport in 500 px steps and dedupe card text.

## Publishing (write gate)

Posting is irreversible enough to need a gate:

1. Compose in the UI; take a **screenshot** of the filled composer.
2. Show the user the exact text, images, and circle; get an explicit "发".
3. Fingerprint the content (hash of text + image list); re-read the composer right before clicking.
4. Click 发送 once. On timeout or unknown result, **do not retry**; re-probe for the post or ask the user.
5. Verify: the new post appears in your profile/feed; record the receipt in the session log.

Never publish from a `rate_limit` state. Never publish a test post.

## Budgets and hard rules

- One page, one action at a time (single-flight). No parallel tabs on the same account.
- Read budget per session: 20 page reads, 50 API pages. Stop at the budget.
- No fixed "human" sleeps; wait on observable conditions (URL, selector, notice).
- Do not scan post bodies for risk-control signals. Only platform notices count.
- Do not retry a write with an unknown outcome.
- Login, captcha, and account checks are handed to the user.

## References

- `references/operations.md` — verified API calls, DOM selectors, QR relay recipe
- `scripts/jike_state.py` — classifier
- `scripts/test_jike_state.py` — regression tests
- `fixtures/*.json` — real probe samples
