"""Action recipes for 同花顺. Every action goes through the geometry guard."""
import random
import subprocess
import sys
import time
from pathlib import Path

import cv2
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import layout
import order_gate
import permissions
import screen_ocr
import ths
import ths_state
import uiloc

THSCLICK = ROOT / "bin" / "thsclick"
_RETURN_APP = None


def _run_thsclick(*args, timeout=10.0):
    p = subprocess.run([str(THSCLICK), *[str(a) for a in args]],
                       capture_output=True, text=True, timeout=timeout)
    return ((p.stdout or "") + (p.stderr or "")).strip(), p.returncode


def ax_ready():
    """True when the signed ThsClick helper has Accessibility permission."""
    try:
        out, _ = _run_thsclick("trust", timeout=5.0)
        return out.strip().splitlines()[-1] == "true"
    except Exception:
        return False


def _app_pid():
    return int(layout.window()["pid"])


def ax_info(x, y, pid=None):
    pid = pid or _app_pid()
    out, _ = _run_thsclick("axinfo", pid, int(round(x)), int(round(y)))
    return out


def ax_press(x, y, pid=None):
    pid = pid or _app_pid()
    out, _ = _run_thsclick("axpress", pid, int(round(x)), int(round(y)))
    if "press=0" not in out:
        raise RuntimeError(f"AXPress failed at {x},{y}: {out}")
    return out


def _logical(png, sf):
    img = uiloc.read_gray(png)
    if sf != 1.0:
        img = cv2.resize(img, None, fx=1.0 / sf, fy=1.0 / sf,
                         interpolation=cv2.INTER_AREA)
    return img


class NotForeground(RuntimeError):
    """同花顺 must be frontmost: capture and clicks are whole-screen."""


def foreground():
    try:
        return any(w.get("app_name") == ths.APP and w.get("is_focused")
                   for w in ths.windows())
    except Exception:
        return False


def ensure_foreground(activate=False):
    if foreground():
        return True
    if activate:
        import subprocess
        subprocess.run(["open", "-a", ths.APP], timeout=5)
        time.sleep(0.8)
        if foreground():
            return True
        try:
            subprocess.run(
                ["osascript", "-e",
                 f'tell application "System Events" to set frontmost of process "{ths.APP}" to true'],
                timeout=5)
            time.sleep(0.8)
        except Exception:
            pass
        if foreground():
            return True
    raise NotForeground(
        f"{ths.APP} is not frontmost; activate it first "
        "(whole-screen capture and clicks require focus)")


def look():
    """Calibrate geometry once; return (layout, logical gray image)."""
    ensure_foreground()
    lay = layout.ensure()
    return lay, _logical(lay.png, lay.screen_scale)


def look_window():
    """Read-only look that captures only the app window (works in background)."""
    lay = layout.ensure_window()
    return lay, _logical(lay.png, lay.screen_scale)


def _look(background=False):
    return look_window() if background else look()


def shot(path=layout.STATE_PNG):
    ths.shot(path)
    return path


def click_key(key):
    lay, _ = look()
    x, y = uiloc.point(lay.anchor, key, lay.scale)
    x, y = int(round(x)), int(round(y))
    ths.click(x, y)
    time.sleep(0.4)
    return x, y


def type_into(key, text):
    click_key(key)
    ths.type_text(str(text))
    time.sleep(0.6)


def state(background=False):
    try:
        lay, img = _look(background)
    except NotForeground as e:
        return ths_state.StateResult(ths_state.NOT_FOREGROUND, 0.0,
                                     {"error": str(e)})
    except uiloc.LayoutMismatch as e:
        return ths_state.StateResult(ths_state.MISMATCH, 0.0,
                                     {"error": str(e)})
    vis = {"dialog": bool(uiloc.dialog_kind(img, lay.scale)),
           "warning": bool(uiloc.warning(img, lay.scale)),
           "tab": uiloc.selected_tab(img, lay.anchor, lay.scale),
           "scale": lay.scale, "bounds": lay.bounds}
    if not vis["dialog"] and not vis["warning"]:
        # only the account strip matters for mode; skip full-screen OCR
        a = lay.anchor
        box = (a["cx"] - 30, a["cy"], a["cx"] + 290, a["cy"] + 120)
        _, entries = _crop_ocr(lay, box, "last_mode.png")
    else:
        entries = []
    if vis["warning"]:
        hit = uiloc.warning(img, lay.scale)
        box = (int((hit["cx"] - 180) * lay.screen_scale),
               int((hit["cy"] - 240) * lay.screen_scale),
               int((hit["cx"] + 180) * lay.screen_scale),
               int((hit["cy"] + 10) * lay.screen_scale))
        crop = Image.open(lay.png).crop(box)
        crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
        cp = str(ROOT / "fixtures" / "last_warning.png")
        crop.save(cp)
        entries = entries + screen_ocr.recognize(cp)
    if vis["dialog"]:
        hits = {k: v for k, v in uiloc.dialog_buttons(img, lay.scale).items() if v}
        if hits:
            entries = entries + _dialog_ocr(lay, hits)
    return ths_state.classify(entries, vis)


def _dialog_ocr(lay, hits):
    xs = [h["x"] for h in hits.values()]
    ys = [h["y"] for h in hits.values()]
    x2 = [h["x"] + h["w"] for h in hits.values()]
    y2 = [h["y"] + h["h"] for h in hits.values()]
    box = (int((min(xs) - 110) * lay.screen_scale), int((min(ys) - 230) * lay.screen_scale),
           int((max(x2) + 50) * lay.screen_scale), int((max(y2) + 12) * lay.screen_scale))
    img = Image.open(lay.png).crop(box)
    img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
    cp = str(ROOT / "fixtures" / "last_dialog.png")
    img.save(cp)
    return screen_ocr.recognize(cp)


def _crop_ocr(lay, logical_box, name):
    box = tuple(int(v * lay.screen_scale) for v in logical_box)
    crop = Image.open(lay.png).crop(box)
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
    cp = str(ROOT / "fixtures" / name)
    crop.save(cp)
    return cp, screen_ocr.recognize(cp)


def read_form(lay=None):
    if lay is None:
        lay, _ = look()
    else:
        ths.screenshot(lay.png)
    a, s = lay.anchor, lay.scale
    box = (a["cx"] + 215 * s, a["cy"] + 35 * s,
           a["cx"] + 410 * s, a["cy"] + 265 * s)
    cp, entries = _crop_ocr(lay, box, "last_form.png")
    return ths_state.read_form(entries), cp


def read_quote(background=False):
    lay, _ = _look(background)
    a, s = lay.anchor, lay.scale
    box = (a["cx"] + 385 * s, a["cy"] - 12 * s,
           a["cx"] + 880 * s, a["cy"] + 32 * s)
    _, entries = _crop_ocr(lay, box, "last_quote.png")
    return ths_state.read_quote(entries)


def _click_cmd(key, lay):
    x, y = uiloc.point(lay.anchor, key, lay.scale)
    return {"command": "mouse-click",
            "args": {"xy": f"{int(round(x))},{int(round(y))}"}}


def fill_fast(code=None, qty=None, price=None, interval_ms=120):
    """One agent-desktop batch: click, type, click, type. One calibration."""
    lay, _ = look()
    cmds = []

    def text(chars):
        for i, ch in enumerate(str(chars)):
            if i and interval_ms:
                cmds.append({"command": "wait", "args": {"ms": interval_ms}})
            cmds.append({"command": "press",
                         "args": {"combo": ch, "app": ths.APP}})

    if code:
        cmds.append(_click_cmd("code", lay))
        text(code)
    if price:
        cmds.append(_click_cmd("price", lay))
        text(price)
    if qty:
        cmds.append(_click_cmd("qty", lay))
        text(qty)
    if cmds:
        ths.batch(cmds)
    time.sleep(0.3)
    return read_form(lay)


def fill(code=None, qty=None, price=None):
    if code:
        type_into("code", code)
    if price:
        type_into("price", price)
    if qty:
        type_into("qty", qty)
    return read_form()


def dialog():
    lay, img = look()
    return {k: v for k, v in uiloc.dialog_buttons(img, lay.scale).items() if v}


def click_dialog(which="ok"):
    st = state()
    if which == "ok":
        if st.state == ths_state.CONFIRM_BUY and not order_gate.check_armed("order"):
            raise order_gate.GateError(
                "order dialog not armed; use confirm_order()")
        if st.state == ths_state.CONFIRM_CANCEL and not order_gate.check_armed("cancel"):
            raise order_gate.GateError(
                "cancel dialog not armed; use confirm_cancel()")
    lay, img = look()
    hit = (uiloc.find_scaled(img, "dlg_" + which, [lay.scale])
           if lay.scale != 1.0 else uiloc.find(img, "dlg_" + which))
    if not hit:
        raise RuntimeError(f"dialog button {which} not found")
    ths.click(hit["cx"], hit["cy"])
    time.sleep(0.8)


def click_warning():
    lay, img = look()
    hit = uiloc.warning(img, lay.scale)
    if not hit:
        raise RuntimeError("warning button not found")
    ths.click(hit["cx"], hit["cy"])
    time.sleep(0.6)


def open_tab(key, background=False):
    if background:
        lay, _ = look_window()
        win = layout.window()
        x, y = uiloc.point(lay.anchor, key, lay.scale)
        ax_press(win["bounds"]["x"] + x, win["bounds"]["y"] + y)
        time.sleep(0.5)
        return state(background=True)
    return click_key(key)


def refresh(jitter=0.0, background=False, verify=True):
    """Click the toolbar refresh icon (right of 撤卖) and re-read the page state."""
    if background:
        lay, img = look_window()
        hit = (uiloc.find_scaled(img, "refresh_btn", [lay.scale])
               if lay.scale != 1.0 else uiloc.find(img, "refresh_btn"))
        if not hit:
            raise RuntimeError("refresh button not found")
        win = layout.window()
        ax_press(win["bounds"]["x"] + hit["cx"],
                 win["bounds"]["y"] + hit["cy"])
        time.sleep(0.8)
        return state(background=True) if verify else None
    st = state()
    if st.state != ths_state.ENTRUST:
        raise RuntimeError(f"not on 委托 page: {st.state}")
    lay, img = look()
    hit = (uiloc.find_scaled(img, "refresh_btn", [lay.scale])
           if lay.scale != 1.0 else uiloc.find(img, "refresh_btn"))
    if not hit:
        raise RuntimeError("refresh button not found")
    x, y = hit["cx"], hit["cy"]
    if jitter:
        x += random.uniform(-jitter, jitter)
        y += random.uniform(-jitter, jitter)
    ths.click(int(round(x)), int(round(y)))
    time.sleep(0.8)
    return state()


def preview(code, qty, price=None, action="buy"):
    action = str(action).lower()
    if action not in ("buy", "sell"):
        raise ValueError("action must be buy or sell")
    if permissions.load()["mode"] == "read":
        raise order_gate.PermissionDenied("read-only mode; order not placed")
    st = state()
    if st.state not in (ths_state.POSITION, ths_state.ENTRUST,
                        ths_state.DEAL, ths_state.FUNDS):
        raise RuntimeError(f"not on trading page: {st.state}")
    click_key("op_sell" if action == "sell" else "op_buy")
    form, png = fill_fast(code=code, qty=qty, price=price)
    form["action"] = form.get("action") or action
    if form["action"] != action:
        raise RuntimeError(f"order direction not selected: {form['action']} != {action}")
    form["mode"] = st.signals.get("mode")
    form["png"] = png
    try:
        form["quote_price"] = read_quote().get("price")
    except Exception:
        form["quote_price"] = None
    decision = order_gate.authorize(action, form, quote_price=form["quote_price"])
    preview = order_gate.make_preview(form)
    form.update({
        "decision": decision["decision"],
        "permission": decision["mode"],
        "reason": decision["reason"],
        "warnings": decision["warnings"],
        "token": preview["token"],
        "expires": preview["ts"] + preview["ttl"],
        "preview": preview,
    })
    order_gate.set_pending(form, action, preview)
    order_gate.audit("preview", action, form, decision)
    return form


def submit(token=None, user_text=None, simulate=False):
    pending = order_gate.get_pending()
    if not pending:
        raise order_gate.GateError("no preview; call preview() first")
    action = pending["action"]
    form, _ = read_form()
    form["action"] = form.get("action") or action
    form["mode"] = pending["form"].get("mode")
    form["quote_price"] = pending.get("quote_price")
    if form["action"] != action:
        raise order_gate.GateError(
            f"order direction changed: {form['action']} != {action}")
    order_gate.assert_form_unchanged(pending["preview"], form)
    decision = order_gate.authorize(action, form,
                                    quote_price=form["quote_price"],
                                    simulate=simulate)
    if decision["decision"] == "deny":
        order_gate.audit("denied", action, form, decision)
        raise order_gate.PermissionDenied(decision["reason"])
    if decision["decision"] == "ask":
        if user_text is not None:
            order_gate.check_confirmation(pending["preview"], user_text)
        elif token:
            order_gate.check_confirmation(
                pending["preview"], f"确认下单 {token}")
        else:
            order_gate.audit("ask", action, form, decision)
            raise order_gate.GateError(
                f"confirmation required: 确认下单 {pending['preview']['token']}")
    click_key("submit")
    time.sleep(0.8)
    st = state()
    order_gate.audit("submitted", action, form, decision)
    order_gate.clear_pending()
    if st.state == ths_state.CONFIRM_BUY:
        order_gate.arm("order", pending["preview"]["token"],
                       action=action, mode=decision["mode"],
                       code=form.get("code"), qty=form.get("qty"),
                       price=form.get("price"), amount=form.get("amount"))
    else:
        order_gate.audit("submit_unconfirmed", action, form,
                         {"decision": "unknown", "reason": st.state})
    return st


def _cancel_pending(button, action, phrase, user_text):
    decision = order_gate.authorize(action, {"action": action})
    if decision["decision"] == "deny":
        raise order_gate.PermissionDenied(decision["reason"])
    if decision["decision"] == "ask":
        if not user_text or phrase not in user_text:
            raise order_gate.GateError(f"需回复 {phrase}")
    open_tab("tab_entrust")
    lay, img = look()
    hit = (uiloc.find_scaled(img, button, [lay.scale])
           if lay.scale != 1.0 else uiloc.find(img, button))
    if not hit:
        raise RuntimeError(f"{button} button not found")
    ths.click(hit["cx"], hit["cy"])
    time.sleep(0.8)
    st = state()
    order_gate.audit(f"{action}_submitted", action, {}, decision)
    if st.state == ths_state.CONFIRM_CANCEL:
        order_gate.arm("cancel", action, action=action, mode=decision["mode"])
    return st


def cancel_pending_buy(user_text=None):
    return _cancel_pending("cancel_buy", "cancel_buy", "确认撤单", user_text)


def cancel_pending_sell(user_text=None):
    return _cancel_pending("cancel_sell", "cancel_sell", "确认撤卖", user_text)


def confirm_order():
    st = state()
    if st.state != ths_state.CONFIRM_BUY:
        raise RuntimeError(f"not at order confirmation: {st.state}")
    if not order_gate.check_armed("order"):
        raise order_gate.GateError("order dialog not armed; submit() first")
    data = order_gate.armed()
    form = {k: data.get(k) for k in ("code", "qty", "price", "amount")}
    click_dialog("ok")
    order_gate.clear_armed()
    st = state()
    if st.state == ths_state.WARNING:
        warning = st.signals.get("warning", "")
        order_gate.audit("order_rejected", data.get("action", "order"), form,
                         {"decision": "deny", "reason": warning,
                          "mode": data.get("mode")})
        try:
            click_warning()
        except Exception:
            pass
        raise order_gate.GateError(f"order rejected: {warning}")
    order_gate.audit("confirmed", data.get("action", "order"), form,
                     {"decision": "allow", "mode": data.get("mode")})
    return st


def confirm_cancel():
    st = state()
    if st.state != ths_state.CONFIRM_CANCEL:
        raise RuntimeError(f"not at cancel confirmation: {st.state}")
    if not order_gate.check_armed("cancel"):
        raise order_gate.GateError(
            "cancel dialog not armed; cancel_pending_buy()/cancel_pending_sell() first")
    data = order_gate.armed()
    click_dialog("ok")
    order_gate.clear_armed()
    st = state()
    if st.state == ths_state.WARNING:
        warning = st.signals.get("warning", "")
        order_gate.audit("cancel_rejected", data.get("action", "cancel"), {},
                         {"decision": "deny", "reason": warning,
                          "mode": data.get("mode")})
        try:
            click_warning()
        except Exception:
            pass
        raise order_gate.GateError(f"cancel rejected: {warning}")
    order_gate.audit("confirmed_cancel", data.get("action", "cancel"), {},
                     {"decision": "allow", "mode": data.get("mode")})
    return st


def _clean_artifacts():
    """Remove transient screenshots; keep the original fixtures."""
    for path in (Path("/tmp/ths_layout.png"), Path("/tmp/thsclick.out")):
        path.unlink(missing_ok=True)
    fixtures = ROOT / "fixtures"
    for pattern in ("last_*.png", "_test_*.png", "_inspect_*.png", "_proto_*.png"):
        for path in fixtures.glob(pattern):
            path.unlink(missing_ok=True)


def cleanup():
    _clean_artifacts()


def _monitor_running():
    p = subprocess.run(["pgrep", "-f", "scripts/monitor.py"],
                       capture_output=True, text=True)
    return p.returncode == 0


def _frontmost():
    out = subprocess.run(
        ["osascript", "-e",
         'tell application "System Events" to get name of first application process whose frontmost is true'],
        capture_output=True, text=True).stdout.strip()
    return out or None


def park(restore=None):
    """Minimize THS after a task; refuse while the monitor needs the window."""
    global _RETURN_APP
    if _monitor_running():
        raise RuntimeError("monitor is running; stop it before park()")
    if order_gate.check_armed("order") or order_gate.check_armed("cancel"):
        raise RuntimeError("confirmation dialog armed; finish it before park()")
    script = ('tell application "System Events" to set value of attribute '
              '"AXMinimized" of window 1 of process "' + ths.APP + '" to true')
    subprocess.run(["osascript", "-e", script], timeout=5)
    time.sleep(0.3)
    target = restore or _RETURN_APP
    if target and target != ths.APP:
        subprocess.run(
            ["osascript", "-e",
             f'tell application "System Events" to set frontmost of process "{target}" to true'],
            timeout=5)
    _RETURN_APP = None
    win = next((w for w in ths.windows() if w.get("app_name") == ths.APP), None)
    _clean_artifacts()
    return bool(win and win.get("minimized"))


def unpark(activate=True):
    """Restore the minimized THS window before a new task."""
    script = ('tell application "System Events" to set value of attribute '
              '"AXMinimized" of window 1 of process "' + ths.APP + '" to false')
    subprocess.run(["osascript", "-e", script], timeout=5)
    time.sleep(0.3)
    if activate:
        subprocess.run(
            ["osascript", "-e",
             f'tell application "System Events" to set frontmost of process "{ths.APP}" to true'],
            timeout=5)
    return True


PAGE_TABS = {
    "positions": "tab_hold", "hold": "tab_hold",
    "orders": "tab_entrust", "entrust": "tab_entrust",
    "deals": "tab_deal", "deal": "tab_deal",
    "funds": "tab_funds",
}
TRADING_STATES = (ths_state.POSITION, ths_state.ENTRUST,
                  ths_state.DEAL, ths_state.FUNDS)


def begin(page="entrust", background=False, activate=None):
    """Bring THS up and switch to the page a task needs."""
    global _RETURN_APP
    if activate is None:
        activate = not background
    if not ths.windows():
        subprocess.run(["open", "-a", ths.APP], timeout=5)
        time.sleep(1.0)
    if activate:
        prev = _frontmost()
        if prev and prev != ths.APP:
            _RETURN_APP = prev
    unpark(activate=activate)
    st = None
    for _ in range(3):
        st = state(background=background)
        if background or st.state != ths_state.NOT_FOREGROUND:
            break
        ensure_foreground(activate=True)
        time.sleep(0.5)
    if st.state == ths_state.LOGIN:
        raise RuntimeError("login required")

    page = str(page or "entrust").lower()
    if page in PAGE_TABS:
        key = PAGE_TABS[page]
        expected = ths_state.TAB_STATE[key]
        if st.state != expected:
            st = open_tab(key, background=background)
            if st.state != expected:
                raise RuntimeError(
                    f"begin({page}): got {st.state}, expected {expected}")
    elif page in ("trade", "buy", "sell", "quote", "account"):
        if st.state not in TRADING_STATES:
            st = open_tab("tab_hold", background=background)
            if st.state not in TRADING_STATES:
                raise RuntimeError(f"begin({page}): got {st.state}")
    else:
        raise ValueError(f"unknown page: {page}")
    return st


def _table_ocr(name, background=False):
    lay, _ = _look(background)
    a, s = lay.anchor, lay.scale
    box = (a["cx"] + 55 * s, a["cy"] + 300 * s,
           a["cx"] + 1115 * s, a["cy"] + 500 * s)
    _, entries = _crop_ocr(lay, box, name)
    return entries


_TAB_FOR_STATE = {ths_state.POSITION: "tab_hold",
                 ths_state.ENTRUST: "tab_entrust",
                 ths_state.DEAL: "tab_deal",
                 ths_state.FUNDS: "tab_funds"}


def _require_state(expected, label, switch=False, background=False):
    st = state(background)
    if st.state == expected:
        return st
    if switch and background:
        raise RuntimeError(f"{label}: switch=True requires a frontmost window")
    if switch and st.state in _TAB_FOR_STATE:
        open_tab(_TAB_FOR_STATE[expected])
        time.sleep(0.6)
        st = state()
        if st.state == expected:
            return st
    raise RuntimeError(
        f"{label}: current state is {st.state}, expected {expected}; "
        "switch to the right page first")


def read_orders(switch=False, background=False, verify=True):
    if verify:
        _require_state(ths_state.ENTRUST, "read_orders", switch, background)
    return ths_state.parse_orders(
        _table_ocr("last_orders_window.png" if background else "last_orders.png",
                   background))


def read_positions(switch=False, background=False, verify=True):
    if verify:
        _require_state(ths_state.POSITION, "read_positions", switch, background)
    return ths_state.parse_positions(
        _table_ocr("last_positions_window.png" if background else "last_positions.png",
                   background))


def read_account(background=False):
    st = state(background)
    if st.state not in (ths_state.POSITION, ths_state.ENTRUST,
                        ths_state.DEAL, ths_state.FUNDS):
        raise RuntimeError(
            f"read_account: current state is {st.state}; open a trade page first")
    lay, _ = _look(background)
    a, s = lay.anchor, lay.scale
    box = (a["cx"] + 15 * s, a["cy"] + 15 * s,
           a["cx"] + 212 * s, a["cy"] + 225 * s)
    _, entries = _crop_ocr(lay, box, "last_account.png")
    return ths_state.read_account(entries)
