#!/usr/bin/env python3
"""Administrative CLI for the local LLM Wiki service.

This is the executable behind the llm-wiki-admin skill. It bundles
scripts/llm_wiki.py for HTTP/auth/project logic, and adds operations that
mutate state: ingest queue inspection and retry, source rescan, Review
resolution, page embedding/writing, container maintenance, plus read/search/
chat helpers.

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
CORE_PATH = Path(__file__).with_name("llm_wiki.py")
WIKI_ROOT = Path(os.environ.get("LLM_WIKI_ROOT", HOME / "Docker" / "llm-wiki")).expanduser()
PROJECT_NAME = os.environ.get("LLM_WIKI_PROJECT", "math-reference")
PROJECT_ROOT = Path(
    os.environ.get("LLM_WIKI_PROJECT_ROOT", WIKI_ROOT / "data" / "wiki" / PROJECT_NAME)
).expanduser()
STATE_DIR = Path(os.environ.get("LLM_WIKI_STATE_DIR", PROJECT_ROOT / ".llm-wiki")).expanduser()
QUEUE_PATH = Path(os.environ.get("LLM_WIKI_QUEUE", STATE_DIR / "ingest-queue.json")).expanduser()
REVIEW_PATH = Path(os.environ.get("LLM_WIKI_REVIEW", STATE_DIR / "review.json")).expanduser()
APP_STATE = Path(
    os.environ.get("LLM_WIKI_APP_STATE", WIKI_ROOT / "data" / "app" / "app-state.json")
).expanduser()
COMPOSE_DIR = Path(os.environ.get("LLM_WIKI_COMPOSE_DIR", WIKI_ROOT)).expanduser()
CONTAINER = os.environ.get("LLM_WIKI_CONTAINER", "llm-wiki")
BACKUP_DIR = Path(os.environ.get("LLM_WIKI_BACKUP_DIR", HOME / "Backups")).expanduser()


def load_core():
    if not CORE_PATH.is_file():
        raise RuntimeError(f"Bundled client not found: {CORE_PATH}")
    sys.path.insert(0, str(CORE_PATH.parent))
    import llm_wiki  # type: ignore
    return llm_wiki


core = load_core()


def _require_local(path: Path, label: str) -> None:
    if not path.exists():
        raise RuntimeError(
            f"{label} not found: {path}. This command needs the local Docker instance; "
            "use an API command (rescan/reviews/page/status/search) for remote access."
        )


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
    _require_local(COMPOSE_DIR, "compose directory")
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


def _project_root_for(project: str) -> Path:
    """Resolve a project name/id/path to its wiki root on this host."""
    base = WIKI_ROOT / "data" / "wiki"
    if project in ("current", ""):
        try:
            state = json.loads(APP_STATE.read_text())
        except (OSError, json.JSONDecodeError) as error:
            raise RuntimeError(f"cannot read app state {APP_STATE}: {error}") from error
        name = Path(str((state.get("lastProject") or {}).get("path", ""))).name
        if name and (base / name).is_dir():
            return base / name
        raise RuntimeError("cannot resolve the current project")
    candidate = Path(project).expanduser()
    if candidate.is_dir():
        return candidate
    if (base / project).is_dir():
        return base / project
    try:
        registry = json.loads(APP_STATE.read_text()).get("projectRegistry") or {}
    except (OSError, json.JSONDecodeError):
        registry = {}
    for info in registry.values():
        if project in (info.get("name"), info.get("id")):
            name = Path(str(info.get("path", ""))).name
            if name and (base / name).is_dir():
                return base / name
    raise RuntimeError(f"unknown project: {project}")


def _use_project_root(root: Path) -> None:
    """Point local state paths at another project (env overrides win)."""
    global PROJECT_ROOT, STATE_DIR, QUEUE_PATH, REVIEW_PATH
    PROJECT_ROOT = root
    STATE_DIR = Path(os.environ.get("LLM_WIKI_STATE_DIR", root / ".llm-wiki")).expanduser()
    QUEUE_PATH = Path(os.environ.get("LLM_WIKI_QUEUE", STATE_DIR / "ingest-queue.json")).expanduser()
    REVIEW_PATH = Path(os.environ.get("LLM_WIKI_REVIEW", STATE_DIR / "review.json")).expanduser()


def _queue() -> list[dict[str, Any]]:
    _require_local(QUEUE_PATH, "ingest queue")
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
    proc = _run_compose("ps", "-q", CONTAINER, check=False)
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
    if getattr(args, "action", None) == "reset-processing":
        return cmd_queue_reset_processing(args)
    stats = _queue_stats(_queue())
    if args.json:
        print(json.dumps({
            "queuePath": str(QUEUE_PATH),
            "total": stats["total"],
            "counts": stats["counts"],
            "failed": [
                {"sourcePath": t.get("sourcePath"), "error": t.get("error"), "retryCount": t.get("retryCount")}
                for t in stats["failed"]
            ],
            "processing": [{"sourcePath": t.get("sourcePath")} for t in stats["processing"]],
        }, ensure_ascii=False, indent=2))
        return 0
    print(f"queue: {QUEUE_PATH}")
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


def cmd_queue_reset_processing(args: argparse.Namespace) -> int:
    queue = _queue()
    processing = [t for t in queue if t.get("status") == "processing"]
    if not processing:
        print("No processing tasks.")
        return 0
    print(f"selected {len(processing)} processing task(s):")
    for t in processing:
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
            _run_compose("stop", CONTAINER)
            stopped = True
        # Re-read AFTER the app has stopped; the earlier snapshot may be stale.
        queue = _queue()
        processing = [t for t in queue if t.get("status") == "processing"]
        if not processing:
            print("No processing tasks after stopping; nothing to do.")
            return 0
        backup = _backup(QUEUE_PATH, label)
        if backup:
            print(f"queue backup: {backup}")
        for t in processing:
            t["status"] = "pending"
            t["error"] = None
        _write_json(QUEUE_PATH, queue)
        print(f"marked {len(processing)} task(s) pending.")
        if args.restart:
            print("starting llm-wiki...")
            _run_compose("up", "-d", CONTAINER)
            stopped = False
            print("restarted.")
        else:
            print("llm-wiki is stopped; start it to reload the queue.")
        return 0
    finally:
        if stopped:
            _run_compose("up", "-d", CONTAINER, check=False)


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
            _run_compose("stop", CONTAINER)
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
            _run_compose("up", "-d", CONTAINER)
            stopped = False
            print("restarted.")
        else:
            print("llm-wiki is stopped; start it to reload the queue.")
        return 0
    finally:
        if stopped:
            _run_compose("up", "-d", CONTAINER, check=False)


def cmd_rescan(args: argparse.Namespace) -> int:
    if not args.yes:
        print("dry run: rescan will add changed sources to the ingest queue; pass --yes to trigger it.")
        return 0
    result = core.rescan(project=args.project)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    changed = (result.get("result") or {}).get("changedTasks") or []
    if not changed:
        print(
            "note: no changed tasks; sources are unchanged or already represented by a wiki page",
            file=sys.stderr,
        )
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
    proc = _run_compose("logs", "--tail", str(args.tail), CONTAINER, check=False)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    return proc.returncode


def cmd_ops_restart(args: argparse.Namespace) -> int:
    if not args.yes:
        print("dry run: pass --yes to restart the llm-wiki container.")
        return 0
    proc = _run_compose("restart", CONTAINER, check=False)
    print(proc.stdout.strip() or proc.stderr.strip())
    return proc.returncode


def cmd_ops_backup(args: argparse.Namespace) -> int:
    _require_local(WIKI_ROOT, "llm-wiki root")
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


def cmd_status(args: argparse.Namespace) -> int:
    print(json.dumps(core.status(), ensure_ascii=False, indent=2))
    return 0


def cmd_projects(args: argparse.Namespace) -> int:
    print(json.dumps(core.projects(), ensure_ascii=False, indent=2))
    return 0


def cmd_profiles(args: argparse.Namespace) -> int:
    data = core.list_profiles()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(f"default: {data['default']} | active: {data['active']}")
        for name, row in data["profiles"].items():
            print(f"- {name}: {row['base_url']} | project={row['project']} | token={row['token_source']}")
    return 0


def cmd_config(args: argparse.Namespace) -> int:
    print(core._config_file())
    return 0


def cmd_files(args: argparse.Namespace) -> int:
    result = core.files(
        root=args.root,
        recursive=not args.no_recursive,
        project=args.project,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_read(args: argparse.Namespace) -> int:
    print(core.read(args.path, project=args.project))
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    result = core.search(
        args.query,
        top_k=args.top_k,
        include_content=args.include_content,
        project=args.project,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    result = core.chat(
        args.message,
        mode=args.mode,
        session_id=args.session_id,
        top_k=args.top_k,
        web=args.web,
        project=args.project,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_graph(args: argparse.Namespace) -> int:
    result = core.graph(
        q=args.q,
        node_type=args.node_type,
        limit=args.limit,
        project=args.project,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llm-wiki-admin", description="Administer or query an LLM Wiki. API commands work remotely; local queue/ops need Docker.")
    parser.add_argument("--project", help="project UUID/path/name/current (default from profile)")
    parser.add_argument("--profile", help="connection profile (for API commands; queue/ops stay local)")
    parser.add_argument("--config", help="config file path (default ~/.config/llm-wiki/config.json)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_status = sub.add_parser("status", help="API health and project status")
    p_status.set_defaults(func=cmd_status)
    p_projects = sub.add_parser("projects", help="list projects")
    p_projects.set_defaults(func=cmd_projects)
    p_profiles = sub.add_parser("profiles", help="show connection profiles and token sources")
    p_profiles.add_argument("--json", action="store_true")
    p_profiles.set_defaults(func=cmd_profiles)
    p_config = sub.add_parser("config", help="show the active config file path")
    p_config.set_defaults(func=cmd_config)

    p_files = sub.add_parser("files", help="list project files")
    p_files.add_argument("--root", default="wiki", choices=["wiki", "sources", "all"])
    p_files.add_argument("--no-recursive", action="store_true")
    p_files.set_defaults(func=cmd_files)

    p_read = sub.add_parser("read", help="read one wiki page")
    p_read.add_argument("path")
    p_read.set_defaults(func=cmd_read)

    p_search = sub.add_parser("search", help="hybrid wiki search")
    p_search.add_argument("query")
    p_search.add_argument("--top-k", type=int, default=8)
    p_search.add_argument("--include-content", action="store_true")
    p_search.set_defaults(func=cmd_search)

    p_chat = sub.add_parser("chat", help="ask the wiki agent")
    p_chat.add_argument("message")
    p_chat.add_argument("--mode", default="standard")
    p_chat.add_argument("--session-id")
    p_chat.add_argument("--top-k", type=int, default=8)
    p_chat.add_argument("--web", action="store_true")
    p_chat.set_defaults(func=cmd_chat)

    p_graph = sub.add_parser("graph", help="read the wiki graph")
    p_graph.add_argument("--q")
    p_graph.add_argument("--node-type")
    p_graph.add_argument("--limit", type=int, default=100)
    p_graph.set_defaults(func=cmd_graph)

    p_queue = sub.add_parser("queue", help="show ingest queue stats, or reset stuck tasks")
    p_queue.add_argument(
        "action",
        nargs="?",
        choices=["reset-processing"],
        help="reset-processing: mark tasks stuck in processing as pending (requires --restart when the app is running)",
    )
    p_queue.add_argument("--json", action="store_true")
    p_queue.add_argument("--limit", type=int, default=20)
    p_queue.add_argument("--yes", action="store_true")
    p_queue.add_argument("--dry-run", action="store_true")
    p_queue.add_argument("--restart", action="store_true", help="stop/edit/start the container")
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


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.project and args.cmd in ("queue", "retry-failed", "slug"):
        _use_project_root(_project_root_for(args.project))
    if args.config:
        core.set_config_path(args.config)
    if args.profile:
        core.use_profile(args.profile)
    return args.func(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"llm-wiki-admin: {error}", file=sys.stderr)
        raise SystemExit(1)
