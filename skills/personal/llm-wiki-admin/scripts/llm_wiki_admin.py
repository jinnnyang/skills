#!/usr/bin/env python3
"""Administrative CLI for the local LLM Wiki service.

This is the executable behind the llm-wiki-admin skill. It reuses the
read-only client in ../llm-wiki/llm_wiki.py for HTTP/auth/project logic,
and adds the operations that mutate state: ingest queue inspection and
retry, source rescan, Review resolution, page embedding/writing, and
container maintenance.

Safety defaults: mutations require --yes; bulk queue edits print a
dry-run unless executed; page writes are restricted to wiki/.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import posixpath
import shutil
import subprocess
import tempfile
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

HOME = Path.home()
SKILLS = HOME / ".prime" / "agent" / "skills"
CORE_PATH = SKILLS / "llm-wiki" / "llm_wiki.py"
WIKI_ROOT = HOME / "Docker" / "llm-wiki"
PROJECT_ROOT = WIKI_ROOT / "data" / "wiki" / "math-reference"
STATE_DIR = PROJECT_ROOT / ".llm-wiki"
QUEUE_PATH = STATE_DIR / "ingest-queue.json"
REVIEW_PATH = STATE_DIR / "review.json"
APP_STATE = WIKI_ROOT / "data" / "app" / "app-state.json"
COMPOSE_DIR = WIKI_ROOT
BACKUP_DIR = HOME / "Backups"


def load_core():
    if not CORE_PATH.is_file():
        raise RuntimeError(f"Core client not found: {CORE_PATH}")
    sys.path.insert(0, str(CORE_PATH.parent))
    import llm_wiki  # type: ignore
    return llm_wiki


core = load_core()


def _read_json(path: Path) -> Any:
    with path.open() as f:
        return json.load(f)


def _write_json(path: Path, value: Any) -> None:
    with tempfile.NamedTemporaryFile(
        "w", dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False
    ) as handle:
        json.dump(value, handle, ensure_ascii=False, indent=1)
        tmp = Path(handle.name)
    tmp.replace(path)


def _backup(path: Path, label: str) -> Path | None:
    if not path.exists():
        return None
    target = path.with_name(f"{path.name}.bak-{label}")
    shutil.copy2(path, target)
    return target


def _run_compose(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        ["docker", "compose", *args],
        cwd=str(COMPOSE_DIR),
        text=True,
        capture_output=True,
    )
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"docker compose {' '.join(args)} failed ({proc.returncode}): {detail}")
    return proc


def _queue() -> list[dict[str, Any]]:
    return _read_json(QUEUE_PATH)


def _queue_stats(queue: list[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter(str(t.get("status", "unknown")) for t in queue)
    failed = [t for t in queue if t.get("status") == "failed"]
    processing = [t for t in queue if t.get("status") == "processing"]
    return {
        "total": len(queue),
        "counts": dict(counts),
        "failed": failed,
        "processing": processing,
    }


def _container_running() -> bool:
    proc = _run_compose("ps", "-q", "llm-wiki", check=False)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"cannot determine whether llm-wiki is running: {detail}")
    return bool(proc.stdout.strip())


def _safe_wiki_path(path: str) -> str:
    if not path or path.startswith("/") or "\\" in path:
        raise RuntimeError(f"unsafe wiki path: {path!r}")
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise RuntimeError(f"unsafe wiki path: {path!r}")
    normalized = posixpath.normpath(path)
    if normalized != path or not normalized.startswith("wiki/"):
        raise RuntimeError(f"unsafe wiki path: {path!r}")
    return normalized


def cmd_queue(args: argparse.Namespace) -> int:
    stats = _queue_stats(_queue())
    if args.json:
        print(json.dumps({
            "total": stats["total"],
            "counts": stats["counts"],
            "failed": [
                {"sourcePath": t.get("sourcePath"), "error": t.get("error"), "retryCount": t.get("retryCount")}
                for t in stats["failed"]
            ],
            "processing": [{"sourcePath": t.get("sourcePath")} for t in stats["processing"]],
        }, ensure_ascii=False, indent=2))
        return 0
    print(f"total: {stats['total']}")
    print("counts: " + ", ".join(f"{k}={v}" for k, v in sorted(stats["counts"].items())))
    if stats["processing"]:
        print("processing:")
        for t in stats["processing"]:
            print(f"  - {t.get('sourcePath')}")
    if stats["failed"]:
        print("failed:")
        for t in stats["failed"][: args.limit]:
            print(f"  - {t.get('sourcePath')}  [{t.get('retryCount', 0)} retries]")
            print(f"    {(t.get('error') or '')[:300]}")
    return 0


def cmd_retry(args: argparse.Namespace) -> int:
    queue = _queue()
    failed = [t for t in queue if t.get("status") == "failed"]
    if not failed:
        print("No failed tasks.")
        return 0
    selected = failed[: args.limit] if args.limit else failed
    print(f"selected {len(selected)} of {len(failed)} failed task(s):")
    for t in selected:
        print(f"  - {t.get('sourcePath')}")
    if args.dry_run or not args.yes:
        print("dry run only. Re-run with --yes --restart to mark them pending.")
        return 0
    if not args.restart and _container_running():
        raise RuntimeError(
            "llm-wiki is running; editing the queue now can be overwritten. "
            "Use --restart (stop, edit, start) or pause the queue in the UI first."
        )

    label = time.strftime("%Y%m%d-%H%M%S")
    stopped = False
    try:
        if args.restart:
            print("stopping llm-wiki before editing the queue...")
            _run_compose("stop", "llm-wiki")
            stopped = True
        # Re-read AFTER the app has stopped; the earlier snapshot may be stale.
        queue = _queue()
        failed = [t for t in queue if t.get("status") == "failed"]
        selected = failed[: args.limit] if args.limit else failed
        if not selected:
            print("No failed tasks after stopping; nothing to do.")
            return 0
        backup = _backup(QUEUE_PATH, label)
        if backup:
            print(f"queue backup: {backup}")
        for t in selected:
            t["lastError"] = t.get("error")
            t["status"] = "pending"
            t["error"] = None
            t["retryCount"] = int(t.get("retryCount", 0)) + 1
        _write_json(QUEUE_PATH, queue)
        print(f"marked {len(selected)} task(s) pending.")
        if args.restart:
            print("starting llm-wiki...")
            _run_compose("up", "-d", "llm-wiki")
            stopped = False
            print("restarted.")
        else:
            print("llm-wiki is stopped; start it to reload the queue.")
        return 0
    finally:
        if stopped:
            _run_compose("up", "-d", "llm-wiki", check=False)


def cmd_rescan(args: argparse.Namespace) -> int:
    if not args.yes:
        print("dry run: rescan will add changed sources to the ingest queue; pass --yes to trigger it.")
        return 0
    result = core.rescan(project=args.project)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_reviews_list(args: argparse.Namespace) -> int:
    result = core.reviews(status=args.status, type=args.type, limit=args.limit, project=args.project)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(f"count: {result.get('count')}")
    for item in result.get("reviews", []):
        print(f"- [{item.get('type')}] {item.get('title')}")
        print(f"  id: {item.get('id')}")
        if item.get("sourcePath"):
            print(f"  source: {item.get('sourcePath')}")
    return 0


def cmd_reviews_resolve(args: argparse.Namespace) -> int:
    if not args.ids:
        raise RuntimeError("provide at least one review id")
    if not args.yes:
        print("dry run: pass --yes to resolve these review items:")
        for rid in args.ids:
            print(f"  - {rid}")
        print("note: the API marks items resolved only; it does not create pages.")
        return 0
    label = time.strftime("%Y%m%d-%H%M%S")
    backup = _backup(REVIEW_PATH, label)
    if backup:
        print(f"review backup: {backup}")
    seg = core._project_segment(args.project)
    result = core._post(
        f"/projects/{seg}/reviews/resolve",
        {"ids": args.ids, "action": args.action or "Marked resolved via llm-wiki-admin"},
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("note: mark-only. The desktop UI is still where a concept page gets created.")
    return 0


def cmd_page_embed(args: argparse.Namespace) -> int:
    path = _safe_wiki_path(args.path)
    if not args.yes:
        print(f"dry run: would embed {path}; pass --yes to rebuild its vectors.")
        return 0
    seg = core._project_segment(args.project)
    result = core._post(
        f"/projects/{seg}/pages/embed",
        {"path": path, "force": args.force},
        timeout=600.0,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_page_write(args: argparse.Namespace) -> int:
    path = _safe_wiki_path(args.path)
    if args.file == "-":
        content = sys.stdin.read()
    else:
        content = Path(args.file).read_text()
    if not content.strip():
        raise RuntimeError("refusing to write an empty page")
    encoded = content.encode("utf-8")
    if len(encoded) > 2 * 1024 * 1024:
        raise RuntimeError(f"refusing to write {len(encoded)} bytes; page limit is 2 MiB")
    if not args.yes:
        print(f"dry run: would write {len(encoded)} bytes to {path}")
        print("pass --yes to persist.")
        return 0
    seg = core._project_segment(args.project)
    result = core._post(
        f"/projects/{seg}/pages/write",
        {"path": path, "content": content, "allowOverwrite": args.allow_overwrite},
        timeout=120.0,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_ops_health(args: argparse.Namespace) -> int:
    print(json.dumps(core.health(), ensure_ascii=False, indent=2))
    return 0


def cmd_ops_logs(args: argparse.Namespace) -> int:
    proc = _run_compose("logs", "--tail", str(args.tail), "llm-wiki", check=False)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    return proc.returncode


def cmd_ops_restart(args: argparse.Namespace) -> int:
    if not args.yes:
        print("dry run: pass --yes to restart the llm-wiki container.")
        return 0
    proc = _run_compose("restart", "llm-wiki", check=False)
    print(proc.stdout.strip() or proc.stderr.strip())
    return proc.returncode


def cmd_ops_backup(args: argparse.Namespace) -> int:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = BACKUP_DIR / f"llm-wiki-admin-{stamp}"
    dest.mkdir(parents=True, exist_ok=False, mode=0o700)
    dest.chmod(0o700)
    copied = []
    for src in [APP_STATE, QUEUE_PATH, REVIEW_PATH, PROJECT_ROOT / "purpose.md", PROJECT_ROOT / "schema.md"]:
        if src.exists():
            target = dest / src.name
            shutil.copy2(src, target)
            target.chmod(0o600)
            copied.append(str(src))
    print(f"backup: {dest}")
    for item in copied:
        print(f"  - {item}")
    return 0


def cmd_slug_audit(args: argparse.Namespace) -> int:
    root = PROJECT_ROOT / "wiki" / "sources"
    if not root.is_dir():
        raise RuntimeError(f"sources directory not found: {root}")
    bad = []
    for path in sorted(root.glob("*.md")):
        name = path.stem
        reasons = []
        if name[:1].isdigit():
            reasons.append("numeric prefix")
        if "--" in name:
            reasons.append("double hyphen")
        if "_" in name:
            reasons.append("underscore")
        if len(name) > 70:
            reasons.append("too long")
        if reasons:
            bad.append((name, reasons))
    print(f"flagged {len(bad)} of {len(list(root.glob('*.md')))} source pages")
    for name, reasons in bad[: args.limit]:
        print(f"- {name}: {', '.join(reasons)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llm-wiki-admin", description="Administer the local LLM Wiki.")
    parser.add_argument("--project", help="project UUID/path/name/current (default from profile)")
    parser.add_argument("--profile", help="connection profile (for API commands; queue/ops stay local)")
    parser.add_argument("--config", help="config file path (default ~/.config/llm-wiki/config.json)")
    parser.add_argument("--allow-public-write", action="store_true", help="allow mutating commands against a public profile")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_queue = sub.add_parser("queue", help="show ingest queue stats and failures")
    p_queue.add_argument("--json", action="store_true")
    p_queue.add_argument("--limit", type=int, default=20)
    p_queue.set_defaults(func=cmd_queue)

    p_retry = sub.add_parser("retry-failed", help="mark failed ingest tasks pending")
    p_retry.add_argument("--limit", type=int, default=0, help="0 means all failed tasks")
    p_retry.add_argument("--yes", action="store_true")
    p_retry.add_argument("--dry-run", action="store_true")
    p_retry.add_argument("--restart", action="store_true", help="stop/edit/start the container")
    p_retry.set_defaults(func=cmd_retry)

    p_rescan = sub.add_parser("rescan", help="trigger a source folder rescan")
    p_rescan.add_argument("--yes", action="store_true")
    p_rescan.set_defaults(func=cmd_rescan)

    p_reviews = sub.add_parser("reviews", help="inspect or resolve Review items")
    rsub = p_reviews.add_subparsers(dest="reviews_cmd", required=True)
    p_rlist = rsub.add_parser("list")
    p_rlist.add_argument("--status", default="unresolved", choices=["unresolved", "resolved", "all"])
    p_rlist.add_argument("--type")
    p_rlist.add_argument("--limit", type=int, default=20)
    p_rlist.add_argument("--json", action="store_true")
    p_rlist.set_defaults(func=cmd_reviews_list)
    p_rresolve = rsub.add_parser("resolve")
    p_rresolve.add_argument("ids", nargs="+")
    p_rresolve.add_argument("--action")
    p_rresolve.add_argument("--yes", action="store_true")
    p_rresolve.set_defaults(func=cmd_reviews_resolve)

    p_page = sub.add_parser("page", help="embed or write a wiki page")
    psub = p_page.add_subparsers(dest="page_cmd", required=True)
    p_embed = psub.add_parser("embed")
    p_embed.add_argument("path")
    p_embed.add_argument("--force", action="store_true")
    p_embed.add_argument("--yes", action="store_true")
    p_embed.set_defaults(func=cmd_page_embed)
    p_write = psub.add_parser("write")
    p_write.add_argument("path")
    p_write.add_argument("--file", required=True, help="file path, or - for stdin")
    p_write.add_argument("--allow-overwrite", action="store_true")
    p_write.add_argument("--yes", action="store_true")
    p_write.set_defaults(func=cmd_page_write)

    p_ops = sub.add_parser("ops", help="container health and maintenance")
    osub = p_ops.add_subparsers(dest="ops_cmd", required=True)
    p_health = osub.add_parser("health")
    p_health.set_defaults(func=cmd_ops_health)
    p_logs = osub.add_parser("logs")
    p_logs.add_argument("--tail", type=int, default=100)
    p_logs.set_defaults(func=cmd_ops_logs)
    p_restart = osub.add_parser("restart")
    p_restart.add_argument("--yes", action="store_true")
    p_restart.set_defaults(func=cmd_ops_restart)
    p_backup = osub.add_parser("backup")
    p_backup.set_defaults(func=cmd_ops_backup)

    p_slug = sub.add_parser("slug", help="audit source page slugs")
    ssub = p_slug.add_subparsers(dest="slug_cmd", required=True)
    p_audit = ssub.add_parser("audit")
    p_audit.add_argument("--limit", type=int, default=50)
    p_audit.set_defaults(func=cmd_slug_audit)

    return parser


def _mutating_command(args: argparse.Namespace) -> bool:
    if args.cmd == "rescan":
        return True
    if args.cmd == "reviews" and getattr(args, "reviews_cmd", None) == "resolve":
        return True
    if args.cmd == "page" and getattr(args, "page_cmd", None) in ("write", "embed"):
        return True
    return False


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.config:
        core.set_config_path(args.config)
    if args.profile:
        core.use_profile(args.profile)
    if _mutating_command(args) and core.is_public_profile() and not args.allow_public_write:
        raise RuntimeError(
            "public profile is read-only for admin commands; add --allow-public-write only if you "
            "really intend to mutate a public wiki."
        )
    return args.func(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"llm-wiki-admin: {error}", file=sys.stderr)
        raise SystemExit(1)
