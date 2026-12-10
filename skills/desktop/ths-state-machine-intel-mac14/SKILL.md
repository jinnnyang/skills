---
name: ths-state-machine-intel-mac14
description: "Operate the 同花顺 macOS desktop app as a state machine (intel-mac14: Intel Mac, macOS 14). Use when reading quotes, positions, orders, or preparing/placing buy/sell orders through the app. Signals come from template matching plus Vision OCR; unknown states stop."
---

# 同花顺 macOS state machine（intel-mac14）

Platform: Intel Mac (x86_64), macOS 14+, 同花顺 5.4.0 desktop. The OCR helper is an
x86_64 binary; Apple Silicon needs Rosetta or a rebuild. Other platforms are not supported.

Main window has no accessibility tree. We locate invariant UI crops with
`cv2.matchTemplate` and express clicks as offsets from the app logo. Screenshots
are read only for content extraction and pre-order verification.

## States

| State | Signals (in order) | Allowed action |
|---|---|---|
| `S_NOT_FOREGROUND` | 同花顺 is not the frontmost app | activate it; capture/clicks are whole-screen |
| `S_LOGIN` | login window AX, or OCR `密码登录`/`短信登录` | hand off to user |
| `S_POSITION` | 持仓 tab patch dark; OCR 持仓 table | fill form, read positions |
| `S_ENTRUST` | 委托 tab patch dark | read orders; 撤买 → `S_CONFIRM_CANCEL` |
| `S_DEAL` | 成交 tab patch dark | read fills |
| `S_FUNDS` | 资金明细 tab patch dark | read cash flow |
| `S_CONFIRM_BUY` | `dlg_ok`+`dlg_cancel` match; OCR 买入委托 / 委托价格+买入数量 | 取消 or 确认 (gated) |
| `S_CONFIRM_CANCEL` | dialog buttons; OCR 撤单/撤销 | 取消 or 确认 |
| `S_WARNING` | `warn_ok` template (wide 确认) | read message, click 确认, stop; never retry |
| `S_LAYOUT_MISMATCH` | logo/trade anchors disagree > 4 px after scaling | stop; never click |
| `S_DIALOG` | dialog buttons but text unreadable | stop; screenshot to user |
| `S_UNKNOWN` | no anchor, no tab, no known text | stop |

Precedence: foreground > dialog > selected tab > text fallback. The trade form
is visible on every tab, so `确定买入` alone is not a page signal. `look()` calls
`ensure_foreground()` first; when the app is behind another window, `state()`
returns `S_NOT_FOREGROUND` instead of a misleading logo score.

## Transitions

```
S_POSITION --click 代码,type--> S_POSITION (quote opens, form filled)
S_POSITION --click 数量,type--> S_POSITION (参考金额 shown)
S_POSITION --click 确定买入--> S_CONFIRM_BUY
S_CONFIRM_BUY --取消--> S_POSITION
S_CONFIRM_BUY --确认--> S_POSITION (order recorded; verify in 委托)
S_ENTRUST --撤买--> S_CONFIRM_CANCEL
S_CONFIRM_CANCEL --确认--> S_ENTRUST (row disappears after refresh)
S_POSITION --确定卖出 with no holdings--> S_WARNING
S_WARNING --确认--> S_POSITION (no order was placed)
```

Every write is followed by a new screenshot and `classify()`; a state that does
not change is treated as a failed action, not retried blindly.

## Geometry and resolution

Every action starts with `layout.ensure()`:

1. Read window bounds. Canonical is `1920x969`; if different, try
   `resize-window` once, then accept the new size as a scaled profile.
2. Read the screenshot `scale_factor`; for Retina (2×) downscale the image to
   logical points before matching, so mouse points and image pixels agree.
3. Calibrate the logo over scales 0.6–1.4, then refine by minimizing the
   second-anchor residual (trade icon) over ±0.05 at 0.005 steps.
4. Residual > 4 px means reflow, not uniform scaling → `S_LAYOUT_MISMATCH`.
5. Successful layouts are recorded in `profiles.json`; a new resolution is
   read-only until a preview has been shown once.

Measured: synthetic 0.8× → scale 0.80, residual 0.7 px; 1.25× → 1.25,
1.3 px; non-uniform 0.9/1.1 → rejected. Programmatic resize of this app is
ignored (window stayed 1920×969), so real deformation only comes from display
resolution changes.

## Performance

One calibration is reused while a cheap ROI check passes; a full recalibration
happens only when the window moves or the scale changes.

| Action | Before | Now |
|---|---|---|
| `state()` | ~3.5 s | ~1.5 s |
| fill code+quantity | ~12.6 s | ~5.2 s |
| `read_orders()` | ~5.0 s | ~1.5 s |
| fast re-check | — | ~0.4 s |

Typing goes through one `agent-desktop batch` process (click + keys), so six
digits cost ~1.6 s instead of ~6 s. `read_form` reuses the caller's calibrated
layout and only takes a fresh screenshot.

## Invariants

1. One action at a time; no parallel tabs or windows.
2. Preview before every order: code, name, price, quantity, amount, account mode.
3. Confirmation phrase is exactly `确认下单` plus the preview token; TTL 300 s.
4. Real account: always require explicit user confirmation. Simulation account
   (`模拟练习`) may run without it only inside tests.
5. Never automate login, captcha, password, or bank transfer. Hand off.
6. Budget: 3 orders per session; stop on `S_DIALOG`, `S_WARNING`, or `S_UNKNOWN`.
7. A warning dialog is terminal for that attempt: dismiss, report, do not retry.
8. Never click when the layout is uncalibrated; `S_LAYOUT_MISMATCH` is a hard stop.
9. Never act while `S_NOT_FOREGROUND`; bring 同花顺 to the front first.
10. Never retry a write whose result is unknown.
11. Background AXPress is only for refresh and tab switches; never for
    `确定买入` or dialog `确认`.
12. Default permission is `ask`; `read` denies all writes. `yolo` is explicit
    config only and never bypasses layout, state, or dialog guards.
13. Start a task with `A.begin(page)` and end it with `A.park()`; never
    minimize while monitoring or with an armed confirmation dialog.

## Background (AX)

`bin/ThsClick.app` (bundle id `com.jinyang.thsclick`, ad-hoc signed) exposes
`trust`, `axinfo`, `axpress`, `axset`, `postclick`. It needs Accessibility
permission; rebuilding changes the signature and requires re-authorization.

- `read_orders(background=True)` / `read_positions(background=True)` /
  `read_account(background=True)` / `read_quote(background=True)` use
  `screenshot --window-id`, crop the shadow, and work while another app is
  frontmost.
- `refresh(background=True)` and `open_tab(key, background=True)` query the
  app-scoped AX element at the control's screen point and perform `AXPress`.
  Verified: refresh returns `press=0`; 持仓/委托 tab switches work with Safari
  frontmost.
- `CGEventPostToPid` is delivered but ignored when the window is not key.
  Use AXPress, not postToPid.
- AXPress is restricted to refresh and tab switches. Order writes still go
  through the foreground preview + confirmation gate.

## Permission modes (default `ask`)

Config: `config.json` in the skill root (`THS_CONFIG` overrides).
CLI: `scripts/permissions.py`.

| mode | buy | sell | cancel buy | cancel sell |
|---|---|---|---|---|
| `read` | deny | deny | deny | deny |
| `ask` | confirm | confirm | confirm | confirm |
| `buy` | auto | confirm | auto | confirm |
| `sell` | confirm | auto | confirm | auto |
| `yolo` | auto | auto | auto | auto |

- Default `ask`: preview + `确认下单 <token>`, 300 s TTL.
- `buy`/`sell`/`yolo` auto-submit but still require foreground, state
  confirmation, and the order-dialog check. `yolo` is explicit config only.
- Limits: 5000 per order, 20000 daily buy, 10 orders/day, 3% price deviation,
  trading hours. `0` disables a limit; empty `allowed_codes` means all.
  Deviation = `|limit / quote - 1| * 100`; quote OCR failure only warns.
- `ask` shows limit violations as warnings; auto modes deny on violation.
- Audit: `audit/decisions.jsonl`.

```python
f = A.preview("600519", "100")        # f["decision"] = ask/allow/deny
# ask: show f, user replies 确认下单 <f["token"]>
st = A.submit(token=f["token"])       # auto modes: A.submit()
A.confirm_order()
f = A.preview("600977", "100", price="15.50", action="sell")
A.cancel_pending_buy(user_text="确认撤单")
A.confirm_cancel()
```

## Task lifecycle

- Start with `A.begin(page)`: unparks/activates THS and switches to
  `orders`, `positions`, `deals`, `funds`, `trade`, `quote`, or `account`.
- `begin(background=True)` restores the window without stealing focus;
  `begin(background=False)` activates it and remembers the previous app.
- End with `A.park()`: minimizes the window, restores the previous app, and
  removes transient screenshots (`fixtures/last_*`, `_test_*`,
  `/tmp/ths_layout.png`); original fixtures stay.
- Do not park while `scripts/monitor.py` runs: window capture and AXPress need
  a visible window. `park()` refuses in that case, or when an order/cancel
  dialog is armed.
- Use the `AXMinimized` attribute; the `miniaturized` AppleScript property is
  not writable on this app.

```python
A.begin("orders", background=True)   # read task, no focus steal
rows = A.read_orders(background=True)
A.park()

A.begin("trade")                     # write task, foreground
f = A.preview("159813", "100", price="0.570")
...
A.park()
```

## Recipes

- **Activate**: `open -a 同花顺`; click the window; verify anchor (logo) matches ≥ 0.9.
- **Fill + preview**: `fill_fast()` sends click+keys in one batch;
  click `code` offset, type code, click `qty`, type quantity;
  crop the form at `(cx+215, cy+35, cx+410, cy+265)`, upscale 2×, OCR, show form.
- **Submit**: `submit(token=...)`; verify `S_CONFIRM_BUY`; only then
  `confirm_order()`.
- **Cancel pending**: click `tab_entrust`; verify `S_ENTRUST`; click `cancel_buy`
  or `cancel_sell`; verify `S_CONFIRM_CANCEL`; `confirm_cancel()`.
- **Read quote**: crop `(cx+385, cy-12, cx+880, cy+32)`, upscale 2×, OCR,
  parse code/name/price/change%.
- **Read positions**: `read_positions(switch=True)` switches to 持仓, crops the
  table, OCRs, and parses rows. Without `switch=True` a wrong tab raises.
- **Read orders**: `read_orders(switch=True)` returns code/name/operation/status/
  date/time/qty/price/fill_price per row. Columns come from the header row;
  `已报`/`部成`/`已撤单` are recognized and the 撤销数量/合同编号 shift is handled.
  `background=True` reads via window capture without focusing the app.
- **Read account**: `read_account()` returns 总资产/总市值/总盈亏/当日盈亏/
  资金余额/可取/可用 from the left summary panel.
- **Refresh**: `refresh(jitter=2.0)` clicks the toolbar icon right of 撤卖;
  only valid on `S_ENTRUST`. `background=True` uses AXPress and does not need
  the app in front.
- **Monitor**: `scripts/monitor.py` polls 委托 with a human-like interval and
  exits on a row change; see README.

## Tests

`./.venv/bin/python -m unittest discover -s tests -v` — 55 tests: page states,
both dialogs, form fields, gate modes/limits/token/expiry, column parsing,
tab guards, foreground guard, AX helper, window crop, monitor diff/cadence.
Last run: 2026-12-09, OK.
