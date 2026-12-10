#!/usr/bin/env python3
"""Watch the 同花顺 委托 page and emit an event when the order rows change.

Each tick verifies the page, clicks the toolbar refresh icon (right of 撤卖)
with a small random offset, OCRs the table, and compares a normalized
signature. Cadence is intentionally irregular: a triangular draw inside
[min, max] plus an occasional long pause, so clicks look human rather than
metronomic.

The GUI has no accessibility tree and screenshots capture the whole screen,
so the app must be frontmost. Focus policy:
  skip  - only act while 同花顺 is already frontmost (default, safest)
  auto  - if another app is frontmost, activate 同花顺 after the user has
          been idle for --idle-seconds, then act

Notifications:
  - event JSON appended to monitor/events.jsonl
  - macOS notification
  - one JSON line on stdout; with --exit-on-change (default) the process
    then exits 10, which wakes a harness background job with the result.

Examples:
  .venv/bin/python scripts/monitor.py --duration forever --exit-on-change
  .venv/bin/python scripts/monitor.py --duration 6h --min-interval 30 --max-interval 90
  .venv/bin/python scripts/monitor.py --once
  .venv/bin/python scripts/monitor.py --status
"""
import argparse
import json
import os
import random
import re
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ths
import ths_actions as A
import ths_state

MON = ROOT / "monitor"
EVENTS = MON / "events.jsonl"
LATEST = MON / "latest.json"
STATE = MON / "state.json"
LOG = MON / "monitor.log"
LOCK = MON / "monitor.lock"
STOP = MON / "stop"

STATUSES = ("部分成交", "已报待撤", "已成交", "未成交", "已撤单",
            "部成", "已报", "已撤", "废单")
TRADE_TABS = (ths_state.POSITION, ths_state.DEAL, ths_state.FUNDS)
STOP_FLAG = False


class MonitorStop(RuntimeError):
    pass


def _term(signum, frame):
    global STOP_FLAG
    STOP_FLAG = True


def log(msg, **fields):
    MON.mkdir(exist_ok=True)
    rec = {"ts": round(time.time(), 3),
           "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "msg": msg}
    rec.update(fields)
    with LOG.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def notify(title, body):
    body = re.sub(r"\s+", " ", body)[:220]
    esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')
    try:
        subprocess.run(
            ["osascript", "-e",
             f'display notification "{esc(body)}" with title "{esc(title)}"'],
            timeout=5, capture_output=True)
    except Exception:
        pass


def focused():
    try:
        return any(w.get("app_name") == ths.APP and w.get("is_focused")
                   for w in ths.windows())
    except Exception:
        return False


def idle_seconds():
    try:
        out = subprocess.run(["/usr/sbin/ioreg", "-c", "IOHIDSystem"],
                             capture_output=True, text=True, timeout=3).stdout
        m = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', out)
        return int(m.group(1)) / 1e9 if m else 0.0
    except Exception:
        return 0.0


def ensure_focus(args):
    if focused():
        return True
    if args.focus_policy == "skip":
        return False
    if idle_seconds() < args.idle_seconds:
        return False
    subprocess.run(["open", "-a", ths.APP], timeout=5)
    time.sleep(1.0)
    return focused()


def read_snapshot(background=False, verify=True):
    rows = A.read_orders(background=background, verify=verify)
    out = []
    for r in rows:
        text = re.sub(r"\s+", " ", (r.get("text") or "")).strip()
        status = r.get("status") or next((s for s in STATUSES if s in text), None)
        sig = (r.get("code"), r.get("operation"), status,
               str(r.get("qty")), str(r.get("price")), str(r.get("fill_price")))
        key = f'{r.get("code")}@{r.get("time") or r.get("date")}'
        out.append({"key": key, "sig": sig, "text": text,
                    "code": r.get("code"), "op": r.get("operation"),
                    "status": status, "qty": r.get("qty"),
                    "price": r.get("price"), "fill": r.get("fill_price")})
    out.sort(key=lambda x: x["key"])
    return out


def diff_rows(before, after):
    b = {r["key"]: r for r in before}
    a = {r["key"]: r for r in after}
    changes = []
    for k in sorted(set(b) | set(a)):
        if k not in a:
            changes.append({"key": k, "kind": "removed", "before": b[k]["text"]})
        elif k not in b:
            changes.append({"key": k, "kind": "added", "after": a[k]["text"]})
        elif b[k]["sig"] != a[k]["sig"]:
            changes.append({"key": k, "kind": "changed",
                            "before": b[k]["text"], "after": a[k]["text"]})
    return changes


def summarize(changes):
    parts = []
    for c in changes:
        if c["kind"] == "changed":
            parts.append(f'{c["before"]} -> {c["after"]}')
        elif c["kind"] == "added":
            parts.append("新增 " + c["after"])
        else:
            parts.append("消失 " + c["before"])
    return "; ".join(parts)


def emit_event(changes, before, after, ticks):
    MON.mkdir(exist_ok=True)
    event = {"kind": "change", "ts": round(time.time(), 3),
             "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             "ticks": ticks, "summary": summarize(changes),
             "changes": changes, "before": before, "after": after}
    with EVENTS.open("a") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    LATEST.write_text(json.dumps(event, ensure_ascii=False, indent=1))
    print(json.dumps(event, ensure_ascii=False), flush=True)
    notify("同花顺委托变化", event["summary"])
    return event


def emit_stop(reason, **fields):
    MON.mkdir(exist_ok=True)
    event = {"kind": "stop", "ts": round(time.time(), 3),
             "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             "reason": reason}
    event.update(fields)
    with EVENTS.open("a") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    LATEST.write_text(json.dumps(event, ensure_ascii=False, indent=1))
    print(json.dumps(event, ensure_ascii=False), flush=True)
    notify("同花顺监控停止", reason)


def tick_background(args, rng):
    st = A.state(background=True)
    if st.state != ths_state.ENTRUST:
        if st.state in TRADE_TABS and args.ensure_tab:
            A.open_tab("tab_entrust", background=True)
            st = A.state(background=True)
        if st.state != ths_state.ENTRUST:
            raise MonitorStop(f"unexpected state {st.state}")
    A.refresh(background=True, verify=False)
    time.sleep(rng.uniform(0.15, 0.45))
    return read_snapshot(background=True, verify=False)


def tick_foreground(args, rng):
    if not ensure_focus(args):
        log("skip", reason="not_frontmost")
        return None
    st = A.state()
    if st.state == ths_state.NOT_FOREGROUND:
        log("skip", reason="not_foreground")
        return None
    if st.state != ths_state.ENTRUST:
        if st.state in TRADE_TABS and args.ensure_tab:
            if not focused():
                log("skip", reason="lost_focus")
                return None
            A.open_tab("tab_entrust")
            time.sleep(0.6)
            st = A.state()
        if st.state != ths_state.ENTRUST:
            raise MonitorStop(f"unexpected state {st.state}")
    if not focused():
        log("skip", reason="lost_focus")
        return None
    try:
        A.refresh(jitter=args.click_jitter)
    except RuntimeError as e:
        if (isinstance(e, A.NotForeground) or "S_NOT_FOREGROUND" in str(e)
                or not focused()):
            log("skip", reason="lost_focus_during_refresh")
            return None
        raise MonitorStop(str(e))
    time.sleep(rng.uniform(0.15, 0.45))
    return read_snapshot()


def run_tick(args, rng):
    if getattr(args, "_bg", False):
        try:
            return tick_background(args, rng)
        except MonitorStop:
            raise
        except Exception as e:
            if args.mode == "background":
                raise MonitorStop(
                    f"background failed: {type(e).__name__}: {e}")
            log("bg_fallback", error=f"{type(e).__name__}: {e}")
            args._bg = False
    return tick_foreground(args, rng)


def next_delay(args, rng):
    lo, hi = sorted((args.min_interval, args.max_interval))
    d = rng.triangular(lo, hi, (lo + hi) / 2) if hi > lo else float(lo)
    if rng.random() < args.long_pause_chance:
        d *= rng.uniform(2.5, 4.5)
    return max(1.0, d)


def parse_duration(text):
    s = str(text).strip().lower()
    if s in ("forever", "inf", "infinite", "0"):
        return None
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([smhd])", s)
    if not m:
        raise argparse.ArgumentTypeError("duration like 30m, 4h, forever")
    n = float(m.group(1))
    return n * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)]


def save_state(baseline, ticks, started):
    STATE.write_text(json.dumps({
        "pid": os.getpid(), "updated": time.time(),
        "started": started, "ticks": ticks, "baseline": baseline,
    }, ensure_ascii=False, indent=1))


def acquire_lock():
    MON.mkdir(exist_ok=True)
    if LOCK.exists():
        try:
            pid = int(LOCK.read_text().strip())
            os.kill(pid, 0)
            cmd = subprocess.run(["ps", "-p", str(pid), "-o", "command="],
                                 capture_output=True, text=True).stdout
            if "monitor.py" in cmd:
                raise SystemExit(f"monitor already running: pid {pid}")
        except (ValueError, ProcessLookupError, PermissionError):
            pass
    LOCK.write_text(str(os.getpid()))


def release_lock():
    try:
        if LOCK.exists() and LOCK.read_text().strip() == str(os.getpid()):
            LOCK.unlink()
    except OSError:
        pass


def run(args):
    acquire_lock()
    rng = random.Random(args.seed) if args.seed is not None else random.Random()
    started = time.time()
    deadline = started + args.duration if args.duration else None
    baseline = None
    ticks = 0
    try:
        args._bg = args.mode in ("auto", "background") and A.ax_ready()
        if args.mode == "background" and not args._bg:
            emit_stop("background mode requires ThsClick Accessibility permission")
            return 2
        log("start", duration=args.duration, min_interval=args.min_interval,
            max_interval=args.max_interval, mode=args.mode,
            background=args._bg, focus_policy=args.focus_policy)
        while True:
            if STOP_FLAG:
                log("stop", reason="signal")
                break
            if STOP.exists():
                STOP.unlink(missing_ok=True)
                log("stop", reason="stop_file")
                break
            if deadline and time.time() >= deadline:
                log("stop", reason="duration")
                break
            tick_start = time.time()
            try:
                rows = run_tick(args, rng)
            except MonitorStop as e:
                emit_stop(str(e))
                return 2
            except Exception as e:
                emit_stop(f"{type(e).__name__}: {e}")
                return 2
            ticks += 1
            if rows is not None:
                if baseline is None:
                    baseline = rows
                    save_state(baseline, ticks, started)
                    log("baseline", rows=len(rows),
                        summary=[r["text"] for r in rows])
                else:
                    if diff_rows(baseline, rows):
                        confirm = read_snapshot(
                            background=getattr(args, "_bg", False))
                        changes = diff_rows(baseline, confirm)
                        if changes:
                            emit_event(changes, baseline, confirm, ticks)
                            baseline = confirm
                            save_state(baseline, ticks, started)
                            if args.exit_on_change:
                                log("exit_on_change")
                                return 10
                        else:
                            baseline = confirm
                            save_state(baseline, ticks, started)
                            log("false_positive")
                    else:
                        baseline = rows
            delay = next_delay(args, rng)
            sleep = max(0.5, delay - (time.time() - tick_start))
            log("tick", ticks=ticks, target=round(delay, 1), sleep=round(sleep, 1))
            end = time.time() + sleep
            while time.time() < end:
                if STOP_FLAG or STOP.exists():
                    break
                time.sleep(min(1.0, end - time.time()))
        return 0
    finally:
        release_lock()


def once(args):
    acquire_lock()
    try:
        args._bg = args.mode in ("auto", "background") and A.ax_ready()
        if args.mode == "background" and not args._bg:
            print(json.dumps(
                {"error": "background mode requires ThsClick Accessibility permission"},
                ensure_ascii=False))
            return 2
        rows = run_tick(args, random.Random())
        if rows is None:
            print(json.dumps({"skipped": "foreground required at this moment"},
                             ensure_ascii=False))
            return 1
        print(json.dumps({"rows": rows}, ensure_ascii=False, indent=1))
        return 0
    except MonitorStop as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2
    finally:
        release_lock()


def status():
    pid = None
    running = False
    if LOCK.exists():
        try:
            pid = int(LOCK.read_text().strip())
            os.kill(pid, 0)
            running = True
        except (ValueError, ProcessLookupError, PermissionError):
            pass
    latest = json.loads(LATEST.read_text()) if LATEST.exists() else None
    state = json.loads(STATE.read_text()) if STATE.exists() else None
    print(json.dumps({"running": running, "pid": pid,
                      "ax": A.ax_ready(),
                      "state": state, "latest": latest},
                     ensure_ascii=False, indent=1))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--duration", type=parse_duration, default=parse_duration("4h"),
                   help="30m, 4h, forever (default 4h)")
    p.add_argument("--min-interval", type=float, default=25.0)
    p.add_argument("--max-interval", type=float, default=75.0)
    p.add_argument("--long-pause-chance", type=float, default=0.08)
    p.add_argument("--click-jitter", type=float, default=2.0,
                   help="max random pixel offset inside the icon (foreground)")
    p.add_argument("--mode", choices=("auto", "background", "foreground"),
                   default="auto",
                   help="auto uses ThsClick AX when trusted, else foreground")
    p.add_argument("--focus-policy", choices=("skip", "auto"), default="skip")
    p.add_argument("--idle-seconds", type=float, default=120.0)
    p.add_argument("--ensure-tab", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--exit-on-change",
                   action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--once", action="store_true")
    p.add_argument("--status", action="store_true")
    args = p.parse_args(argv)
    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGINT, _term)
    if args.status:
        return status()
    if args.once:
        return once(args)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
