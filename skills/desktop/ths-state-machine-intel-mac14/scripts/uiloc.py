"""Template matching + anchor-relative coordinates for 同花顺.

The main window has no accessibility tree. We locate invariant UI crops with
cv2.matchTemplate and express every click target as an offset from the app
logo, so the map survives window moves and small size changes.
"""
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "assets" / "templates"

# offsets are (dx, dy) from the logo center, measured at 1920x1080
OFFSETS = {
    "star": (-9, 52),
    "stock": (-9, 110),
    "quote": (-9, 168),
    "global": (-9, 226),
    "futures": (-9, 284),
    "trade": (-9, 320),
    "picker": (-9, 378),
    "discover": (-9, 436),
    "decision": (-9, 494),
    "search": (915, -49),
    "tab_a": (86, -26),
    "tab_sim": (141, -26),
    "code": (338, 85),
    "price": (338, 129),
    "price_minus": (281, 129),
    "price_plus": (372, 129),
    "qty": (338, 191),
    "qty_minus": (281, 191),
    "qty_plus": (372, 191),
    "reset": (252, 236),
    "submit": (337, 237),
    "op_buy": (304, 22),
    "op_sell": (373, 22),
    "tab_hold": (276, 289),
    "tab_entrust": (332, 289),
    "tab_deal": (393, 289),
    "tab_funds": (481, 289),
}


def read_gray(path):
    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(path)
    return img


def find(img, name, threshold=0.8):
    t = read_gray(TPL / f"{name}.png")
    res = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED)
    _, score, _, loc = cv2.minMaxLoc(res)
    if score < threshold:
        return None
    h, w = t.shape
    return {"name": name, "score": float(score), "x": loc[0], "y": loc[1],
            "w": w, "h": h, "cx": loc[0] + w // 2, "cy": loc[1] + h // 2}


def find_all(img, name, threshold=0.8, min_dist=20):
    t = read_gray(TPL / f"{name}.png")
    res = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED)
    ys, xs = np.where(res >= threshold)
    hits = []
    for x, y in sorted(zip(xs.tolist(), ys.tolist()), key=lambda p: -res[p[1], p[0]]):
        if all(abs(x - h["x"]) > min_dist or abs(y - h["y"]) > min_dist for h in hits):
            h, w = t.shape
            hits.append({"name": name, "score": float(res[y, x]), "x": x, "y": y,
                         "w": w, "h": h, "cx": x + w // 2, "cy": y + h // 2})
    return hits


def anchor(img):
    return find(img, "logo", threshold=0.9)


def point(anchor_hit, key, scale=1.0):
    dx, dy = OFFSETS[key]
    return (anchor_hit["cx"] + dx * scale,
            anchor_hit["cy"] + dy * scale)


def dialog_buttons(img, scale=1.0):
    if scale == 1.0:
        return {name: find(img, name, threshold=0.85) for name in ("dlg_cancel", "dlg_ok")}
    return {name: find_scaled(img, name, [scale]) for name in ("dlg_cancel", "dlg_ok")}


def check(img, names, threshold=0.85):
    out = {}
    for n in names:
        hit = find(img, n, threshold=threshold)
        if hit:
            out[n] = hit
    return out


def chart(img):
    a = anchor(img)
    return None if not a else {k: point(a, k) for k in OFFSETS}


TAB_KEYS = ("tab_hold", "tab_entrust", "tab_deal", "tab_funds")


def tab_brightness(img, anchor_hit=None, scale=1.0):
    a = anchor_hit or anchor(img)
    if not a:
        return {}
    out = {}
    for k in TAB_KEYS:
        x, y = point(a, k, scale)
        x, y = int(round(x)), int(round(y))
        patch = img[y - 9:y - 3, x - 25:x - 18]
        if patch.size:
            out[k] = int(patch.mean())
    return out


def selected_tab(img, anchor_hit=None, scale=1.0):
    b = tab_brightness(img, anchor_hit, scale)
    if not b:
        return None
    k = min(b, key=b.get)
    return k if b[k] < 200 else None


def dialog_kind(img, scale=1.0):
    """Return 'present' when a confirmation dialog is on screen."""
    hits = dialog_buttons(img, scale) if scale != 1.0 else check(img, ("dlg_ok", "dlg_cancel"), threshold=0.9)
    if len(hits) < 2:
        return None
    # both dialogs look identical; the caller must use OCR text
    return "present"


def warning(img, scale=1.0):
    if scale == 1.0:
        return find(img, "warn_ok", threshold=0.85)
    return find_scaled(img, "warn_ok", [scale])


# icon centers relative to the logo center, used as the second anchor
ICON_OFFSETS = {"trade_icon": (-3, 313)}
CANONICAL_BOUNDS = (1920, 969)


class LayoutMismatch(RuntimeError):
    pass


def _interp(s):
    return cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC


def find_scaled(img, name, scales):
    """Match a template over a list of scales, return the best hit."""
    t0 = read_gray(TPL / f"{name}.png")
    best = None
    for s in scales:
        t = cv2.resize(t0, None, fx=s, fy=s, interpolation=_interp(s))
        if t.shape[0] >= img.shape[0] or t.shape[1] >= img.shape[1]:
            continue
        res = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        if best is None or score > best["score"]:
            h, w = t.shape
            best = {"name": name, "scale": float(s), "score": float(score),
                    "x": loc[0], "y": loc[1], "w": w, "h": h,
                    "cx": loc[0] + w // 2, "cy": loc[1] + h // 2}
    return best


def calibrate(img, coarse=None, fine_step=0.005, max_error_px=4.0):
    """Return (anchor, scale, residual_px) or raise LayoutMismatch.

    The logo alone is too simple to pin the scale: a 2% error still scores
    well but moves the trade icon by ~6 px. So refine the scale by minimizing
    the second-anchor residual over a fine range.
    """
    if coarse is None:
        coarse = [round(x, 2) for x in np.arange(0.6, 1.41, 0.05)]
    logo0 = find_scaled(img, "logo", coarse)
    if not logo0 or logo0["score"] < 0.9:
        raise LayoutMismatch(f"logo score too low: {logo0}")
    center = logo0["scale"]
    candidates = sorted({round(center + d, 3) for d in
                         np.arange(-0.05, 0.0501, fine_step)
                         if center + d > 0.3})
    best = None
    for s in candidates:
        logo = find_scaled(img, "logo", [s])
        trade = find_scaled(img, "trade_icon", [s])
        if not logo or not trade or logo["score"] < 0.88 or trade["score"] < 0.8:
            continue
        ex = logo["cx"] + ICON_OFFSETS["trade_icon"][0] * s
        ey = logo["cy"] + ICON_OFFSETS["trade_icon"][1] * s
        err = ((trade["cx"] - ex) ** 2 + (trade["cy"] - ey) ** 2) ** 0.5
        if best is None or err < best[2]:
            best = (logo, s, err)
    if best is None:
        raise LayoutMismatch("no candidate with both anchors")
    logo, s, err = best
    if err > max_error_px:
        raise LayoutMismatch(f"anchor residual {err:.1f}px > {max_error_px}px at scale {s}")
    return logo, s, err


def _scaled_template(name, scale):
    t0 = read_gray(TPL / f"{name}.png")
    if scale == 1.0:
        return t0
    return cv2.resize(t0, None, fx=scale, fy=scale, interpolation=_interp(scale))


def verify(img, anchor_hit, scale, margin=8, max_err=4.0):
    """Cheaply re-check both anchors near their last positions."""
    out = {}
    for name, exp in (("logo", (anchor_hit["cx"], anchor_hit["cy"])),
                      ("trade_icon",
                       (anchor_hit["cx"] + ICON_OFFSETS["trade_icon"][0] * scale,
                        anchor_hit["cy"] + ICON_OFFSETS["trade_icon"][1] * scale))):
        t = _scaled_template(name, scale)
        th, tw = t.shape
        x0 = int(exp[0] - tw / 2 - margin)
        y0 = int(exp[1] - th / 2 - margin)
        x1 = x0 + tw + 2 * margin
        y1 = y0 + th + 2 * margin
        x0, y0 = max(0, x0), max(0, y0)
        x1 = min(img.shape[1], x1)
        y1 = min(img.shape[0], y1)
        if x1 - x0 < tw or y1 - y0 < th:
            return None
        roi = img[y0:y1, x0:x1]
        res = cv2.matchTemplate(roi, t, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        cx = x0 + loc[0] + tw // 2
        cy = y0 + loc[1] + th // 2
        err = ((cx - exp[0]) ** 2 + (cy - exp[1]) ** 2) ** 0.5
        if score < 0.85 or err > max_err:
            return None
        out[name] = {"score": float(score), "cx": cx, "cy": cy}
    return out
