# Operations (tested 2026-12-08, 1920×1080)

## Environment

```bash
# <SKILL PATH> = 包含 SKILL.md 的项目目录
cd "<SKILL PATH>"
.venv/bin/python -c "import cv2, numpy, PIL; print(cv2.__version__)"
bin/ocr fixtures/trade_preview.png | head -c 200
```

Agent-desktop calls go through `launchctl submit` (new process, TCC granted);
`scripts/ths.py` wraps this.

## Recipes

```python
import sys; sys.path.insert(0, "scripts")
import ths_actions as A

A.state().state          # S_POSITION / S_ENTRUST / S_NOT_FOREGROUND / ...
A.ensure_foreground(activate=True)  # 不在前台先激活；look() 也会自动检查
A.open_tab("tab_hold")   # switch table tab
f = A.preview("600519", "100")   # fill code + qty; f["decision"] ask/allow/deny
# ask: show f, user replies "确认下单 <f['token']>"
st = A.submit(token=f["token"])  # auto modes: A.submit()
A.confirm_order()        # armed order dialog -> 确认
A.read_quote()           # code / name / price / change_pct
A.read_orders()          # 必须已在委托页；否则抛 RuntimeError
A.read_orders(switch=True)       # 自动切到委托再读
A.read_positions(switch=True)    # 自动切到持仓再读
A.read_account()         # 任意交易页可读；其它状态抛错
A.click_dialog("cancel")
A.cancel_pending_buy(user_text="确认撤单")  # 委托 -> 撤买 -> dialog
A.confirm_cancel()
A.refresh(jitter=2.0)    # 委托页 -> 刷新按钮（撤卖右侧）-> 重新读状态
```

## Permission modes (default `ask`)

Config: `config.json` in the skill root (`THS_CONFIG` overrides).

```bash
.venv/bin/python scripts/permissions.py show
.venv/bin/python scripts/permissions.py mode read|ask|buy|sell|yolo
.venv/bin/python scripts/permissions.py set max_order_value 3000
.venv/bin/python scripts/permissions.py set allowed_codes 159813,600977
.venv/bin/python scripts/permissions.py audit --tail 20
```

- `read`: deny all writes.
- `ask`: preview + `确认下单 <token>` (300 s TTL).
- `buy`: 买入+撤买自动；卖出+撤卖询问。
- `sell`: 卖出+撤卖自动；买入+撤买询问。
- `yolo`: all auto; explicit config only, still foreground + state/dialog guards.
- Auto modes enforce limits; `ask` only warns. `0` disables a limit.

```python
A.preview("600977", "100", price="15.50", action="sell")
A.cancel_pending_sell(user_text="确认撤卖")
A.begin("orders", background=True)  # 任务开始：恢复 + 切到委托，不抢焦点
A.park()                  # 任务结束：最小化，还回原前台应用，清理临时截图
A.begin("trade")          # 写任务：恢复 + 激活 + 确保交易页
A.unpark()                # 只恢复窗口，不切页
```
```

## Background (AX, 2026-12-09)

```bash
bin/thsclick trust                          # Accessibility granted?
bin/thsclick axinfo 14197 1303 408          # app-scoped element at screen point
bin/thsclick axpress 14197 1303 408         # perform AXPress
bin/thsclick axset  14197 373 180 159813    # set AXValue (experimental)
```

```python
A.state(background=True)                    # window capture, no focus
A.refresh(background=True)                  # AXPress refresh, no focus
A.open_tab("tab_hold", background=True)     # AXPress tab, no focus
A.read_orders(background=True)              # window capture + OCR
A.read_account(background=True)
```

- Helper: `bin/ThsClick.app` (`com.jinyang.thsclick`, ad-hoc signed) + wrapper
  `bin/thsclick`. Requires Accessibility permission. Rebuilding changes the
  signature, so remove/re-add it in System Settings and toggle on again.
- `CGEventPostToPid` is delivered but ignored when the window is not key;
  AXPress works. Verified: refresh `press=0`; 持仓/委托 switch with Safari
  frontmost; `front` stays Safari.
- AXPress is only used for refresh and tab switching; order writes remain
  foreground + preview/confirmation.

## Template set

`logo`, `trade_icon`, `star_icon`, `confirm_btn`, `reset_btn`, `dlg_cancel`,
`dlg_ok`, `tab_hold`, `tab_entrust`, `tab_deal`, `tab_funds`, `cancel_buy`.

Extract new ones from a screenshot; keep them tight and background-stable.

## Coordinates (offset from logo center)

Sidebar: 自选 -9,52 · 个股 -9,110 · 行情 -9,168 · 全球 -9,226 · 期货 -9,284 ·
交易 -9,320 · 选股 -9,378 · 发现 -9,436 · 决策 -9,494.
Form: 代码 338,85 · 价格 338,129 · 数量 338,191 · 重填 252,236 · 确定买入 337,237.
Tabs: 持仓 276,289 · 委托 332,289 · 成交 393,289 · 资金明细 481,289.

## Verification pattern

1. `shot()` → anchor.
2. click / type.
3. `state()` → expected state?
4. For write actions: OCR dialog or target table before and after.

## Monitor (2026-12-09)

```bash
.venv/bin/python scripts/monitor.py --duration forever --exit-on-change
.venv/bin/python scripts/monitor.py --duration 30m --min-interval 20 --max-interval 60
.venv/bin/python scripts/monitor.py --once      # one refresh + snapshot
.venv/bin/python scripts/monitor.py --status    # lock + latest event
```

- Refresh icon: `assets/templates/refresh_btn.png`, screen point ~(1303, 408) at 1920×969.
- Change signature: `(code, operation, status, qty, price, fill_price)`; key `code@time`.
- Status values: 已报 / 未成交 / 部成 / 部分成交 / 已成交 / 已撤 / 已撤单 / 废单.
- `--exit-on-change` exits 10 after writing the event; use it as a harness background job.
- Focus: screenshots are whole-screen, so 同花顺 must be frontmost. `skip` (default) waits; `auto` activates after `--idle-seconds`.
- Stop: `touch monitor/stop` or SIGTERM. Single instance via `monitor.lock`.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```


## Geometry guard (2026-12-08)

```python
import layout
lay = layout.ensure()
lay.bounds, lay.scale, lay.error_px   # (1920,969), 1.0, 0.0
```

- Canonical bounds: 1920×969. `resize-window` is attempted once; this app
  ignores it, so the size is accepted as a scaled profile instead.
- Calibration: logo coarse 0.6–1.4, then 0.005 refinement minimizing the
  trade-icon residual; > 4 px raises `LayoutMismatch`.
- Profiles are written to `profiles.json`.
- Screenshots with `scale_factor=2` are downscaled to points before matching.


## Fast path (2026-12-08)

```python
A.fill_fast("600977", "100")   # one batch: click, keys, click, keys
A.read_orders()                # structured rows
A.read_positions()
```

- `layout.ensure()` re-verifies the cached anchors with a local ROI match
  (~0.4 s); it recalibrates only when the window moves or the scale changes.
- `ths.batch([...])` runs typed args in one process:
  `{"command":"mouse-click","args":{"xy":"373,180"}}`,
  `{"command":"press","args":{"combo":"6","app":"同花顺"}}`,
  `{"command":"wait","args":{"ms":120}}`. Global `--headed` belongs to the
  batch call, not to each entry.
- Measured: state 1.5 s, fill 5.2 s, read_orders 1.5 s.
