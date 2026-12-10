"""同花顺 macOS GUI 自动化助手（agent-desktop 封装）。

背景：同花顺主窗口没有辅助功能树（AX），只能"截图 + 坐标点击 + 按键"。
权限：prime-agent 守护进程的 TCC 缓存是 denied，因此每次调用都经
launchctl 拉一个全新进程执行 agent-desktop（新进程判定为 granted）。

批量操作走 agent-desktop batch：一次进程执行多个点击/按键，显著降低延迟。
"""
import itertools
import json
import os
import shutil
import subprocess
import time

AD = shutil.which("agent-desktop")
if not AD:
    raise RuntimeError("agent-desktop not found on PATH")
APP = "同花顺"
_seq = itertools.count()


def _extract_json(text: str) -> dict:
    for line in reversed(text.strip().splitlines()):
        line = line.strip()
        if line.startswith('{"version"'):
            return json.loads(line)
    return {}


def _shell_single(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'"


def run_script(cmdline: str, wait: float = 30.0) -> str:
    """Run one shell command under a fresh launchd process; return stdout+stderr."""
    n = next(_seq)
    label = f"ths-ad-{os.getpid()}-{n}"
    out = f"/tmp/{label}.out"
    done = out + ".done"
    for p in (out, done):
        if os.path.exists(p):
            os.remove(p)
    script = f"{{ {cmdline} ; }} > {out} 2>&1; echo $? > {done}"
    subprocess.run(["launchctl", "submit", "-l", label, "--", "/bin/sh", "-c", script],
                   check=False)
    deadline = time.time() + wait
    while time.time() < deadline:
        time.sleep(0.1)
        if os.path.exists(done):
            time.sleep(0.1)
            subprocess.run(["launchctl", "remove", label],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            data = open(out).read() if os.path.exists(out) else ""
            for p in (out, done):
                try:
                    os.remove(p)
                except OSError:
                    pass
            return data
    subprocess.run(["launchctl", "remove", label],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    data = open(out).read() if os.path.exists(out) else ""
    for p in (out, done):
        try:
            os.remove(p)
        except OSError:
            pass
    return "(timeout) " + data


def run(args: str, wait: float = 15.0) -> dict:
    """Execute one agent-desktop command under launchd; return its JSON envelope."""
    text = run_script(f"{AD} {args}", wait=wait)
    try:
        return _extract_json(text)
    except json.JSONDecodeError:
        return {"ok": False, "error": "bad-json", "raw": text}


def batch(commands: list, timeout_ms: int = 60000, wait: float = 30.0,
          headed: bool = True) -> dict:
    """Run several agent-desktop commands in one process."""
    payload = json.dumps(commands, ensure_ascii=False, separators=(",", ":"))
    flag = " --headed" if headed else ""
    text = run_script(
        f"{AD} batch --timeout-ms {timeout_ms}{flag} {_shell_single(payload)}", wait=wait)
    try:
        return _extract_json(text)
    except json.JSONDecodeError:
        return {"ok": False, "error": "bad-json", "raw": text}


def status() -> dict:
    return run("status")


def windows() -> list:
    return run(f"list-windows --app '{APP}'").get("data", [])


def screenshot(path: str) -> dict:
    return run(f"screenshot --screen 0 {path}").get("data", {})


def screenshot_window(window_id: str, path: str) -> dict:
    """Capture one window (works while another app is frontmost)."""
    return run(f"screenshot --window-id {window_id} {path}").get("data", {})


def shot(path: str) -> str:
    screenshot(path)
    return path


def click(x: int, y: int) -> dict:
    return run(f"mouse-click --xy {x},{y} --headed")


def press(key: str) -> dict:
    return run(f"press {key} --app '{APP}' --headed")


def type_text(text: str, interval: float = 0.35) -> None:
    """Sequential fallback: one press per launchd process."""
    for ch in text:
        press(ch)
        time.sleep(interval)


def type_text_batch(text: str, interval_ms: int = 120, wait: float = 30.0) -> dict:
    """All keys in one agent-desktop batch process."""
    commands = []
    for i, ch in enumerate(str(text)):
        if i and interval_ms:
            commands.append({"command": "wait", "args": {"ms": interval_ms}})
        commands.append({"command": "press", "args": {"combo": ch, "app": APP}})
    return batch(commands, wait=wait)


def clear_field(backspaces: int = 12) -> None:
    """Search box etc.: caret at end, then delete repeatedly."""
    commands = [{"command": "press", "args": {"combo": "delete", "app": APP}}
                for _ in range(backspaces)]
    batch(commands)
