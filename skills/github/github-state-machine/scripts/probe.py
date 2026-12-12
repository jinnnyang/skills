#!/usr/bin/env python3
"""Read-only probe for the GitHub state machine.

Collects auth/scopes, rate limits, optional repository permissions, and an
optional URL. It never writes. Browser DOM facts come from probe_page.js.

Usage:
  python3 probe.py
  python3 probe.py --repo OWNER/REPO
  python3 probe.py --repo OWNER/REPO --url https://github.com/OWNER/REPO/issues
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

GH = "gh"


def run(cmd: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def parse_auth(text: str) -> dict:
    account = None
    scopes: list[str] = []
    for line in text.splitlines():
        m = re.search(r"Logged in to \S+ account (\S+)", line)
        if m:
            account = m.group(1)
        m = re.search(r"Token scopes:\s*(.+)", line)
        if m:
            scopes = re.findall(r"'([^']+)'", m.group(1))
    return {"ok": account is not None, "account": account, "scopes": scopes}


def parse_status(headers: str) -> tuple[int | None, str | None]:
    m = re.search(r"HTTP/\S+\s+(\d{3})", headers)
    status = int(m.group(1)) if m else None
    return status, None


def scope_hint(stderr: str) -> str | None:
    m = re.search(r'needs the "([^"]+)" scope', stderr)
    return m.group(1) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", help="OWNER/REPO")
    ap.add_argument("--url", help="GitHub web URL to classify")
    ap.add_argument("--api-path", help="REST path to probe, e.g. /repos/OWNER/REPO")
    args = ap.parse_args()

    out: dict = {
        "probe_version": 1,
        "auth": {"ok": None, "account": None, "scopes": []},
        "http": {"status": None, "error": None, "scope_hint": None, "retry_after": None},
        "rate": {},
        "page": {"url": args.url or (f"https://github.com/{args.repo}" if args.repo else None),
                  "title": None, "text": None, "form_ready": False, "empty": False},
        "repo": {"permissions": None},
    }

    code, stdout, stderr = run([GH, "auth", "status"])
    out["auth"].update(parse_auth(stdout + "\n" + stderr))

    code, stdout, stderr = run([GH, "api", "/rate_limit"])
    try:
        data = json.loads(stdout)
        res = data.get("resources", {})
        out["rate"] = {
            "core_remaining": (res.get("core") or {}).get("remaining"),
            "search_remaining": (res.get("search") or {}).get("remaining"),
            "reset": (res.get("core") or {}).get("reset"),
        }
    except Exception:
        pass

    path = args.api_path
    if args.repo and not path:
        path = f"/repos/{args.repo}"
    if path:
        code, stdout, stderr = run([GH, "api", "-i", path])
        status, _ = parse_status(stdout)
        out["http"]["status"] = status
        if code != 0:
            out["http"]["error"] = stderr.strip()[-500:] or stdout.strip()[-500:]
        hint = scope_hint(stderr)
        if hint:
            out["http"]["scope_hint"] = hint
        if args.repo and status == 200:
            try:
                obj = json.loads(stdout.split("\n\n", 1)[1])
                out["repo"]["permissions"] = obj.get("permissions")
            except Exception:
                pass

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
