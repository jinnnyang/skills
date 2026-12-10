# States and signals

## Signal sources

1. **Anchor** — `assets/templates/logo.png` (46×46). `cv2.matchTemplate`,
   `TM_CCOEFF_NORMED`. Score ≥ 0.9 across all captured pages (0.9991–0.9993).
2. **Selected tab** — sample the tab's background patch at `(x-25..x-18,
   y-9..y-3)` relative to each tab's click point. Selected is ~130–185 gray;
   unselected is ~250 white. Lowest patch wins if < 200.
3. **Dialog** — both `dlg_ok.png` and `dlg_cancel.png` match ≥ 0.9. Buttons are
   identical across buy and cancel dialogs; only OCR text separates them.
4. **OCR** — Vision framework (`bin/ocr`, built from `scripts/ocr.swift`).
   Full screenshot for page text; 2× crops for form, dialog, quote.

## Precedence

1. Dialog present → `S_CONFIRM_BUY`, `S_CONFIRM_CANCEL`, or `S_DIALOG`.
2. Selected tab → `S_POSITION`, `S_ENTRUST`, `S_DEAL`, `S_FUNDS`.
3. Text fallback (fixtures/tests) → known page keywords.
4. Otherwise `S_UNKNOWN`.

Rationale: the trade form is visible on every tab, so `确定买入` is present in
all trading-page states. It cannot be the page signal.

## Dialog text crop

Buttons give a stable box: `(min_x-110, min_y-230, max_x+50, max_y+12)`,
upscaled 2×. The full screenshot OCR missed the cancel dialog text; the crop
reads `撤单委托 | 您确定要撤销这1笔委托？`.

## OCR noise seen on 2026-12-08

| Expected | OCR | Handling |
|---|---|---|
| 贵州茅台 | 贵州矛台 / 贵州第台 | name only used for display |
| 撤单委托 | 撒单 / 撤单 | accept 撤单, 撤销, 撒单, 撤消 |
| 100 | 10a | trailing letter → 0; cross-check amount/price |
| 买入委托 | 买入委托 | exact on dialog crop |

## Edge cases

- Market closed: submitted orders stay `未成交`; cancellation works and the row
  disappears after refresh.
- Search box typing: long strings sent at once get dropped; send one key per
  call with 0.3–0.4 s spacing.
- Window moved: anchor offset map follows the logo; absolute tab patch points
  are derived from the same anchor.
- Login window is the only AX-accessible window; do not treat it as main UI.
