"""Geometry guard: window bounds, screen scale, and anchor calibration.

A click is only allowed when the current screen matches a calibrated layout:
the logo anchor and the trade icon anchor must agree within a few pixels after
scaling. Otherwise the layout has reflowed and the caller must stop.
"""
import json
import time
from dataclasses import dataclass, replace
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / "profiles.json"
CANON = (1920, 969)
STATE_PNG = "/tmp/ths_layout.png"
_CACHE = {"layout": None}
_WINDOW_CACHE = {"key": None, "layout": None}


@dataclass
class Layout:
    png: str
    bounds: tuple
    screen_scale: float
    scale: float
    anchor: dict
    error_px: float
    profile: str


def _load_profiles():
    if PROFILES.exists():
        try:
            return json.loads(PROFILES.read_text())
        except json.JSONDecodeError:
            pass
    return {}


def _save_profile(key, data):
    profiles = _load_profiles()
    profiles[key] = data
    PROFILES.write_text(json.dumps(profiles, ensure_ascii=False, indent=1))


def _window():
    import ths
    wins = [w for w in ths.windows() if w.get("visible")]
    if not wins:
        raise RuntimeError("同花顺 window not found")
    return max(wins, key=lambda w: w["bounds"]["width"] * w["bounds"]["height"])


def window():
    """Return the app window dict (bounds, id, pid, focus state)."""
    return _window()


def invalidate():
    _CACHE["layout"] = None
    _WINDOW_CACHE["layout"] = None


def _crop_window(img, bounds, scale_factor):
    """Crop a window screenshot (which includes a shadow) to logical content."""
    h, w = img.shape[:2]
    cw = int(round(bounds[0] * scale_factor))
    ch = int(round(bounds[1] * scale_factor))
    if cw <= 0 or ch <= 0 or cw > w or ch > h:
        raise RuntimeError(f"window capture {w}x{h} smaller than content {cw}x{ch}")
    mx = (w - cw) // 2
    my = (h - ch) // 2
    crop = img[my:my + ch, mx:mx + cw]
    if scale_factor != 1.0:
        crop = cv2.resize(crop, (bounds[0], bounds[1]), interpolation=cv2.INTER_AREA)
    return crop


def ensure_window(max_error_px=4.0, fast=True):
    """Capture only the app window, crop its shadow, and calibrate.

    Works while another application is frontmost. The returned layout's
    coordinates are relative to the window content, so it is for reads only;
    physical clicks still need screen coordinates and a frontmost window.
    """
    import ths
    import uiloc

    win = _window()
    if win.get("minimized") or not win.get("visible"):
        raise RuntimeError("同花顺 window is minimized or not visible")
    bounds = (int(win["bounds"]["width"]), int(win["bounds"]["height"]))
    data = ths.screenshot_window(win["id"], STATE_PNG)
    sf = float(data.get("scale_factor") or 1.0)
    img = cv2.imread(STATE_PNG)
    if img is None:
        raise RuntimeError("window screenshot not readable")
    crop = _crop_window(img, bounds, sf)
    cv2.imwrite(STATE_PNG, crop)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop

    key = (win["id"], bounds)
    cached = _WINDOW_CACHE["layout"]
    if fast and cached and _WINDOW_CACHE["key"] == key:
        if uiloc.verify(gray, cached.anchor, cached.scale):
            lay = replace(cached, png=STATE_PNG)
            _WINDOW_CACHE["layout"] = lay
            return lay

    anchor, scale, err = uiloc.calibrate(gray, max_error_px=max_error_px)
    lay = Layout(STATE_PNG, bounds, 1.0, scale, anchor, err,
                 f"window:{bounds[0]}x{bounds[1]}")
    _WINDOW_CACHE["key"] = key
    _WINDOW_CACHE["layout"] = lay
    return lay


def ensure(allow_resize=True, max_error_px=4.0, fast=True):
    """Check/canonicalize geometry and calibrate anchors.

    With fast=True a cached layout is re-verified with a local ROI match; only
    a moved window or changed scale triggers a full calibration.
    """
    import ths
    import uiloc

    cached = _CACHE["layout"]
    if fast and cached is not None:
        try:
            data = ths.screenshot(STATE_PNG)
            sf = float(data.get("scale_factor") or cached.screen_scale)
            img = uiloc.read_gray(STATE_PNG)
            if sf != 1.0:
                img = cv2.resize(img, None, fx=1.0 / sf, fy=1.0 / sf,
                                 interpolation=cv2.INTER_AREA)
            if uiloc.verify(img, cached.anchor, cached.scale):
                lay = replace(cached, png=STATE_PNG, screen_scale=sf)
                _CACHE["layout"] = lay
                return lay
        except Exception:
            pass
        invalidate()

    win = _window()
    bounds = (int(win["bounds"]["width"]), int(win["bounds"]["height"]))
    mode = "canonical"
    if bounds != CANON and allow_resize:
        ths.run(f"resize-window --window-id {win['id']} "
                f"--width {CANON[0]} --height {CANON[1]}")
        time.sleep(0.7)
        win = _window()
        nb = (int(win["bounds"]["width"]), int(win["bounds"]["height"]))
        if nb == CANON:
            bounds, mode = nb, "resized"
        else:
            bounds, mode = nb, "scaled"

    data = ths.screenshot(STATE_PNG)
    sf = float(data.get("scale_factor") or 1.0)
    img = uiloc.read_gray(STATE_PNG)
    if sf != 1.0:
        img = cv2.resize(img, None, fx=1.0 / sf, fy=1.0 / sf,
                         interpolation=cv2.INTER_AREA)

    anchor, scale, err = uiloc.calibrate(img, max_error_px=max_error_px)
    key = f"{bounds[0]}x{bounds[1]}@{sf:g}"
    _save_profile(key, {
        "bounds": list(bounds), "screen_scale": sf, "matched_scale": scale,
        "anchor": [anchor["cx"], anchor["cy"]], "error_px": round(err, 2),
        "mode": mode, "last_seen": int(time.time()),
    })
    lay = Layout(STATE_PNG, bounds, sf, scale, anchor, err, key)
    _CACHE["layout"] = lay
    return lay
