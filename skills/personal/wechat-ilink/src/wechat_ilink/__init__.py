"""Prime Agent skill: manage the WeChat iLink gateway (wechat-ilink).

The CLI (``wechat-ilink``) owns all state and process management; this module is a
thin, typed adapter that returns JSON-friendly dicts.
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import shlex
import shutil
import subprocess
import typing

__all__ = ["ACTIONS", "run"]

#: The actions the router accepts, in the order ``help`` lists them.
ACTIONS: dict[str, str] = {
    "status": "登录、桥接进程、owner 会话、日志路径（只读）",
    "start": "后台启动桥接并绑定当前会话（start --attach <id> 或 --own-session）",
    "stop": "停止桥接并释放 channel（保留凭证）",
    "login": "生成二维码并等待扫码；返回 data.qr",
    "login-status": "查询扫码进度",
    "logout": "停止桥接并删除凭证（需要 confirm=True）",
    "logs": "最近日志（logs 100）",
    "send-text": "发送一条文本消息（send-text <文本> [--to chat]）",
    "send-file": "发送本地文件给用户（send-file <路径> [--name 名称] [--to chat]）",
    "send-image": "发送本地图片给用户（send-image <路径> [--to chat]）",
    "doctor": "检查 prime-agent 与 ACP 握手",
    "help": "显示能力表",
}

CLI_TIMEOUT_S = 30.0


def _home() -> pathlib.Path:
    override = os.environ.get("WECHAT_ILINK_HOME")
    if override:
        return pathlib.Path(override).expanduser()
    return pathlib.Path.home() / ".wechat-ilink"


def _binary() -> str:
    """Resolve the ``wechat-ilink`` executable."""
    override = os.environ.get("WECHAT_ILINK_BIN")
    if override:
        return override
    config = _home() / "skill.json"
    try:
        raw: object = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raw = None
    if isinstance(raw, dict):
        value = typing.cast(dict[str, object], raw).get("binary")
        if isinstance(value, str) and value:
            return value
    found = shutil.which("wechat-ilink")
    if found:
        return found
    local = pathlib.Path.home() / ".local" / "bin" / "wechat-ilink.exe"
    if local.is_file():
        return str(local)
    raise FileNotFoundError(
        "wechat-ilink not found; set WECHAT_ILINK_BIN or write {\"binary\": ...} to "
        f"{config}"
    )


def _cli_sync(args: list[str], timeout: float) -> tuple[int, str, str]:
    try:
        completed = subprocess.run(
            [_binary(), *args],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, "", f"wechat-ilink {' '.join(args)} timed out after {timeout}s"
    return (
        completed.returncode,
        completed.stdout.decode("utf-8", errors="replace"),
        completed.stderr.decode("utf-8", errors="replace"),
    )


async def _cli(args: list[str], timeout: float = CLI_TIMEOUT_S) -> tuple[int, str, str]:
    """Run the CLI and return ``(code, stdout, stderr)``."""
    return await asyncio.to_thread(_cli_sync, args, timeout)


def _result(action: str, ok: bool, message: str, **data: typing.Any) -> dict[str, typing.Any]:
    return {"ok": ok, "action": action, "message": message, "data": data}


def _help() -> dict[str, typing.Any]:
    rows = "\n".join(f"- {name}: {text}" for name, text in ACTIONS.items())
    return _result("help", True, "可用操作：\n" + rows, actions=list(ACTIONS))


async def _status() -> dict[str, typing.Any]:
    code, out, err = await _cli(["status", "--json"])
    if code != 0:
        return _result("status", False, err.strip() or f"exit {code}")
    try:
        payload: object = json.loads(out)
    except json.JSONDecodeError as error:
        return _result("status", False, f"无法解析 status 输出：{error}")
    if not isinstance(payload, dict):
        return _result("status", False, "status 输出不是对象")
    return _result("status", True, _describe_status(payload), status=payload)


def _describe_status(payload: dict[str, typing.Any]) -> str:
    bridge = payload.get("bridge")
    row = typing.cast(dict[str, typing.Any], bridge) if isinstance(bridge, dict) else {}
    alive = bool(row.get("alive"))
    owner = str(row.get("owner_session") or "未绑定")
    if alive:
        return f"运行中（pid {row.get('pid')}，owner {owner}）"
    return "未运行"


async def _start(tokens: list[str]) -> dict[str, typing.Any]:
    session_id = os.environ.get("RLM_SESSION_ID", "")
    args = ["start", "--detach", "--cwd", os.getcwd()]
    if "--attach" in tokens:
        index = tokens.index("--attach")
        if index + 1 >= len(tokens):
            return _result("start", False, "--attach 需要一个会话 id")
        args.extend(["--attach", tokens[index + 1]])
    elif "--own-session" not in tokens and session_id:
        # Bind the channel to this session by default.
        args.extend(["--attach", session_id])
    if session_id:
        args.extend(["--session", session_id])
    code, out, err = await _cli(args)
    message = (out.strip() or err.strip() or f"exit {code}")
    return _result("start", code == 0, message)


async def _stop() -> dict[str, typing.Any]:
    code, out, err = await _cli(["stop"])
    return _result("stop", code == 0, out.strip() or err.strip() or f"exit {code}")


async def _login() -> dict[str, typing.Any]:
    code, out, err = await _cli(["login", "--detach"])
    state = _read_login_state()
    if state is not None and state.get("state") == "waiting" and state.get("qr"):
        return _result(
            "login",
            True,
            "请用微信扫描下面的二维码；扫完用 login-status 查结果。",
            qr=state.get("qr"),
            url=state.get("url", ""),
            state="waiting",
        )
    if state is not None and state.get("state") == "confirmed":
        return _result("login", True, f"已登录：{state.get('account_id', '')}", state="confirmed")
    message = out.strip() or err.strip() or f"exit {code}"
    return _result("login", code == 0, message, state=(state or {}).get("state", "starting"))


def _read_login_state() -> dict[str, typing.Any] | None:
    try:
        raw: object = json.loads((_home() / "login.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return typing.cast(dict[str, typing.Any], raw) if isinstance(raw, dict) else None


async def _login_status() -> dict[str, typing.Any]:
    code, out, err = await _cli(["login-status", "--json"])
    if code != 0:
        return _result("login-status", False, err.strip() or "没有进行中的登录")
    try:
        payload: object = json.loads(out)
    except json.JSONDecodeError:
        payload = {"state": "unknown"}
    state = typing.cast(dict[str, typing.Any], payload) if isinstance(payload, dict) else {}
    return _result(
        "login-status",
        state.get("state") == "confirmed",
        _describe_login(state),
        state=state,
    )


def _describe_login(state: dict[str, typing.Any]) -> str:
    current = state.get("state")
    if current == "confirmed":
        return f"登录成功：{state.get('account_id', '')}"
    if current == "waiting":
        return "等待扫码"
    if current == "expired":
        return "二维码已过期，请重新 login"
    if current == "failed":
        return f"登录失败：{state.get('error', '')}"
    return str(current)


async def _logout(confirm: bool) -> dict[str, typing.Any]:
    if not confirm:
        return _result("logout", False, "这是破坏性操作；向用户确认后传 confirm=True 再调用。")
    code, out, err = await _cli(["logout"])
    return _result("logout", code == 0, out.strip() or err.strip() or f"exit {code}")


async def _logs(tokens: list[str]) -> dict[str, typing.Any]:
    lines = "50"
    if tokens:
        candidate = tokens[0]
        if candidate.isdigit():
            lines = candidate
    code, out, err = await _cli(["logs", "-n", lines])
    return _result("logs", code == 0, out.strip() or err.strip() or "（没有日志）", lines=int(lines))


async def _send(action: str, tokens: list[str]) -> dict[str, typing.Any]:
    if not tokens:
        return _result(action, False, f"{action} 需要一个参数")
    if action == "send-text":
        code, out, err = await _cli(["send-text", " ".join(tokens)], timeout=60.0)
        return _result(action, code == 0, out.strip() or err.strip() or f"exit {code}")
    code, out, err = await _cli([action, *tokens], timeout=120.0)
    return _result(action, code == 0, out.strip() or err.strip() or f"exit {code}", path=tokens[0])


async def _doctor() -> dict[str, typing.Any]:
    code, out, err = await _cli(["doctor"], timeout=60.0)
    return _result("doctor", code == 0, out.strip() or err.strip() or f"exit {code}")


async def run(command: str = "help", *, confirm: bool = False) -> dict[str, typing.Any]:
    """Execute one gateway action and return a JSON-friendly result.

    Args:
        command: ``status`` | ``start [--attach ID]`` | ``stop`` | ``login`` |
            ``login-status`` | ``logout`` | ``logs [n]`` | ``send-file <path> [--name N]`` |
            ``send-image <path>`` | ``doctor`` | ``help``.
        confirm: required for destructive actions (``logout``).

    Returns:
        ``{"ok": bool, "action": str, "message": str, "data": {...}}``.
    """
    tokens = shlex.split(command.strip()) if command.strip() else ["help"]
    action = tokens[0].lower()
    rest = tokens[1:]
    try:
        if action == "help":
            return _help()
        if action == "status":
            return await _status()
        if action == "start":
            return await _start(rest)
        if action == "stop":
            return await _stop()
        if action == "login":
            return await _login()
        if action == "login-status":
            return await _login_status()
        if action == "logout":
            return await _logout(confirm)
        if action == "logs":
            return await _logs(rest)
        if action == "doctor":
            return await _doctor()
        if action in ("send-text", "send-file", "send-image"):
            return await _send(action, rest)
    except FileNotFoundError as error:
        return _result(action, False, str(error))
    except OSError as error:
        return _result(action, False, f"执行失败：{error}")
    return _result(action, False, f"未知操作：{action}\n" + _help()["message"])
