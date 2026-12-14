#!/usr/bin/env python3
"""douyin-to-wiki v1: orchestrate Douyin collection -> archive -> wiki raw.

Reuses douyin-web-state-machine for media/metadata and llm-wiki-admin for
import. This script owns only the workflow: source snapshot, diff, per-item
phase, resume, and the wiki gate.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
SKILL_DIR = Path(__file__).resolve().parent.parent
QIANWEN_SKILL = Path(
    os.environ.get("QIANWEN_SKILL", SKILL_DIR.parent / "qianwen-audioread-web-state")
).expanduser()
DOUYIN_SKILL = Path(
    os.environ.get("DOUYIN_SKILL", SKILL_DIR.parent / "douyin-web-state-machine")
).expanduser()
DATA_ROOT = Path(os.environ.get("DOUYIN_TO_WIKI_DATA", SKILL_DIR / "data")).expanduser()
WIKI_ROOT = Path(os.environ.get("LLM_WIKI_ROOT", HOME / "Docker" / "llm-wiki")).expanduser()
APP_STATE = WIKI_ROOT / "data" / "app" / "app-state.json"

PHASES = ["LISTED", "MEDIA", "TEXT", "RAW", "QUEUED"]


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def run(cmd: list[str], *, timeout: int = 3600, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, input=stdin, text=True, capture_output=True, timeout=timeout)


def run_ego(script: str, *, timeout: int = 1800) -> dict:
    exe = shutil.which("ego-browser")
    if not exe:
        raise SystemExit("ego-browser not found on PATH")
    proc = run([exe, "nodejs"], stdin=script, timeout=timeout)
    output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    payload = None
    for line in output.splitlines():
        if line.startswith("RESULT "):
            payload = json.loads(line[len("RESULT "):])
    if payload is None:
        raise SystemExit(f"ego-browser returned no RESULT (exit {proc.returncode}):\n{output[-2000:]}")
    if proc.returncode != 0 or not payload.get("ok"):
        raise SystemExit(f"collector failed: {json.dumps(payload, ensure_ascii=False)}")
    return payload


def parse_source(value: str) -> tuple[str, str]:
    if ":" not in value:
        raise SystemExit("source must be favorites:<name> or creator:<url|sec_uid>")
    kind, rest = value.split(":", 1)
    if kind not in ("favorites", "creator") or not rest.strip():
        raise SystemExit("source must be favorites:<name> or creator:<url|sec_uid>")
    return kind, rest.strip()


def slugify(name: str) -> str:
    text = re.sub(r"[/\\:*?\"<>|\s]+", "_", name).strip("_")
    return text or "source"


def dedupe_items(items) -> list[dict]:
    out = []
    seen = set()
    for item in items:
        item_id = str(item.get("id") or "")
        if not item_id or item_id in seen:
            continue
        seen.add(item_id)
        out.append(item)
    return out


def source_dir(kind: str, name: str) -> Path:
    prefix = "creator_" if kind == "creator" else "抖音收藏_"
    return DATA_ROOT / (prefix + slugify(name))


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    text = path.read_text(encoding="utf-8")
    if text.endswith("\\n"):
        text = text[:-2]
    return json.loads(text)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


def collect_creator(rest: str) -> dict:
    url = rest
    if rest.startswith("MS4w"):
        url = "https://www.douyin.com/user/" + rest
    if not url.startswith("https://www.douyin.com/user/"):
        raise SystemExit("creator source needs a /user/ URL or a sec_uid")
    template = (SKILL_DIR / "scripts" / "collect_creator.js").read_text(encoding="utf-8")
    params = {
        "url": url,
        "spaceName": "douyin-to-wiki: " + url.rsplit("/", 1)[-1][:24],
        "initialWaitMs": 3500,
        "scrollWaitMs": 1500,
        "maxScrolls": 120,
        "stableRounds": 12,
    }
    script = template.replace("__PARAMS__", json.dumps(params, ensure_ascii=False))
    return run_ego(script)


def cmd_collect(args) -> int:
    kind, rest = parse_source(args.source)
    if kind == "favorites":
        base = DOUYIN_SKILL / "data" / ("抖音收藏_" + slugify(rest))
        snapshot = load_json(base / "metadata" / "folder-snapshot.json")
        if not snapshot:
            raise SystemExit(f"favorites snapshot not found: {base}; run the douyin archive first")
        result = {
            "ok": True,
            "name": rest,
            "kind": "favorites",
            "url": "",
            "declared": snapshot.get("reconciliation", {}).get("declared_total"),
            "items": snapshot.get("items", []),
            "collected_at": now(),
        }
    else:
        result = collect_creator(rest)
        result["kind"] = "creator"

    name = result.get("name") or rest.rsplit("/", 1)[-1]
    root = source_dir(kind, name)
    items = dedupe_items(result.get("items") or [])
    snapshot = {
        "source": {
            "kind": kind,
            "name": name,
            "ref": rest,
            "url": result.get("url", ""),
            "declared": result.get("declared"),
        },
        "collected_at": result.get("collected_at", now()),
        "items": items,
    }
    write_json(root / "source.json", snapshot["source"])
    write_json(root / "metadata" / "source-snapshot.json", snapshot)
    counts = {}
    for item in snapshot["items"]:
        counts[item.get("type") or "unknown"] = counts.get(item.get("type") or "unknown", 0) + 1
    print(json.dumps({
        "ok": True,
        "root": str(root),
        "declared": snapshot["source"].get("declared"),
        "collected": len(snapshot["items"]),
        "counts": counts,
        "snapshot": str(root / "metadata" / "source-snapshot.json"),
    }, ensure_ascii=False, indent=2))
    return 0


def media_path(root: Path, item_id: str) -> Path:
    return root / "media" / item_id / "video.mp4"


def note_path(root: Path, item_id: str) -> Path:
    return root / "notes" / item_id / "note.json"


def raw_path(root: Path, item_id: str) -> Path:
    return root / "raw" / item_id


def wiki_raw_ids() -> dict[str, Path]:
    """Map item id -> raw file already present under any local wiki project."""
    found: dict[str, Path] = {}
    root = WIKI_ROOT / "data" / "wiki"
    if not root.is_dir():
        return found
    for path in root.glob("*/raw/sources/**/*-*.md"):
        match = re.fullmatch(r"(?:video|note)-(\d+)\.md", path.name)
        if match:
            found.setdefault(match.group(1), path)
    return found


def item_phase(root: Path, item: dict, wiki_raw: dict[str, Path] | None = None) -> str:
    item_id = str(item.get("id"))
    raw_done = raw_path(root, item_id).exists() or bool(wiki_raw and item_id in wiki_raw)
    if item.get("type") == "note":
        return "RAW" if raw_done else ("TEXT" if note_path(root, item_id).exists() else "LISTED")
    return "RAW" if raw_done else ("MEDIA" if media_path(root, item_id).exists() else "LISTED")


def build_manifest(root: Path, snapshot: dict) -> dict:
    old = load_json(root / "manifest.json", {"items": {}})
    old_items = old.get("items", {})
    wiki_raw = wiki_raw_ids()
    items = {}
    for item in snapshot.get("items") or []:
        item_id = str(item.get("id"))
        prev = old_items.get(item_id, {})
        phase = item_phase(root, item, wiki_raw)
        if prev.get("phase") == "QUEUED":
            phase = "QUEUED"
        elif prev.get("phase") == "RAW" and phase in ("LISTED", "MEDIA", "TEXT"):
            phase = "RAW"
        items[item_id] = {
            "id": item_id,
            "type": item.get("type"),
            "url": item.get("url"),
            "desc": item.get("desc", ""),
            "pinned": bool(item.get("pinned")),
            "phase": phase,
            "first_seen": prev.get("first_seen", now()),
            "updated_at": now(),
            "wiki_project": prev.get("wiki_project"),
        }
    previous_ids = set(old_items)
    current_ids = set(items)
    same_run = old.get("snapshot_at") == snapshot.get("collected_at")
    return {
        "source": snapshot.get("source"),
        "snapshot_at": snapshot.get("collected_at"),
        "generated_at": now(),
        "items": items,
        "added": old.get("added", []) if same_run else sorted(current_ids - previous_ids),
        "removed": old.get("removed", []) if same_run else sorted(previous_ids - current_ids),
    }


def cmd_plan(args) -> int:
    root = Path(args.root).expanduser() if args.root else None
    if root is None:
        kind, rest = parse_source(args.source)
        root = source_dir(kind, rest)
    snapshot = load_json(root / "metadata" / "source-snapshot.json")
    if not snapshot:
        raise SystemExit(f"no source snapshot under {root}; run collect first")
    manifest = build_manifest(root, snapshot)
    write_json(root / "manifest.json", manifest)
    counts = {}
    for row in manifest["items"].values():
        counts[row["phase"]] = counts.get(row["phase"], 0) + 1
    print(json.dumps({
        "ok": True,
        "root": str(root),
        "total": len(manifest["items"]),
        "phases": counts,
        "added": len(manifest["added"]),
        "removed": len(manifest["removed"]),
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_archive(args) -> int:
    root = Path(args.root).expanduser()
    snapshot = root / "metadata" / "source-snapshot.json"
    source = load_json(root / "source.json", {})
    name = source.get("name") or root.name
    script = DOUYIN_SKILL / "scripts" / "archive_folder.py"
    manifest = load_json(root / "manifest.json", {"items": {}}) or {"items": {}}
    wiki_raw = wiki_raw_ids()
    skip_ids = sorted({
        item_id for item_id, row in manifest.get("items", {}).items()
        if row.get("phase") in ("RAW", "QUEUED") or item_id in wiki_raw
    })
    cmd = [sys.executable, str(script), name, "--root", str(root), "--from-snapshot", str(snapshot)]
    if skip_ids:
        skip_file = root / "metadata" / "wiki-skip-ids.json"
        write_json(skip_file, skip_ids)
        cmd += ["--skip-ids-file", str(skip_file)]
    if args.limit:
        cmd += ["--limit", str(args.limit)]
    if args.no_download:
        cmd.append("--no-download")
    proc = run(cmd, timeout=args.timeout)
    sys.stdout.write(proc.stdout or "")
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    if proc.returncode != 0:
        return proc.returncode
    # Re-plan after media/text changes.
    manifest = build_manifest(root, load_json(snapshot))
    write_json(root / "manifest.json", manifest)
    counts = {}
    for row in manifest["items"].values():
        counts[row["phase"]] = counts.get(row["phase"], 0) + 1
    print(json.dumps({"ok": True, "phases": counts}, ensure_ascii=False, indent=2))
    return 0


def find_ffmpeg(explicit=None) -> str | None:
    if explicit:
        return explicit
    env = os.environ.get("FFMPEG_BINARY")
    if env and Path(env).expanduser().exists():
        return str(Path(env).expanduser())
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if Path(exe).exists():
            return exe
    except Exception:
        pass
    for pat in (
        Path.home() / ".prime/agent/kernel-venv/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg-*",
        Path.home() / ".local/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg-*",
    ):
        hits = sorted(glob.glob(str(pat)))
        if hits:
            return hits[-1]
    return None

def batched_ids(root: Path) -> set[str]:
    """IDs already merged into a completed local batch (batches.json exists)."""
    ids: set[str] = set()
    for batch_dir in sorted((root / "transcribe").glob("batch-*")):
        if not (batch_dir / "batches.json").exists():
            continue
        for row in load_json(batch_dir / "manifest.json", []) or []:
            aweme_id = str(row.get("aweme_id") or "")
            if aweme_id:
                ids.add(aweme_id)
    return ids


def transcript_match(row: dict, position: int, out_dir: Path) -> Path | None:
    index = int(row.get("index") or position)
    matches = sorted(out_dir.glob(f"{index:03d}_*.md"))
    return matches[0] if matches else None


def needs_transcription(row: dict) -> bool:
    """Phase alone is not enough: a raw/queued row may still lack a transcript."""
    return (row.get("type") == "video" and row.get("phase") != "TEXT"
            and not row.get("transcript"))


def cmd_transcribe(args) -> int:
    root = Path(args.root).expanduser()
    if args.action == "prepare":
        manifest = load_json(root / "manifest.json")
        if not manifest:
            raise SystemExit("no manifest; run plan first")
        batch_dir = root / "transcribe" / time.strftime("batch-%Y%m%d-%H%M%S")
        inputs = batch_dir / "inputs"
        inputs.mkdir(parents=True, exist_ok=True)
        rows = []
        already_batched = set() if args.rebatch else batched_ids(root)
        skipped_batched = []
        for row in manifest["items"].values():
            if not needs_transcription(row):
                continue
            if row["id"] in already_batched:
                skipped_batched.append(row["id"])
                continue
            src = media_path(root, row["id"])
            if not src.exists():
                continue
            dst = inputs / f"{row['id']}.mp4"
            if not dst.exists():
                shutil.copy2(src, dst)
            rows.append({"file": str(dst), "title": row.get("desc") or row["id"],
                         "aweme_id": row["id"]})
            if args.limit and len(rows) >= args.limit:
                break
        if not rows:
            print(json.dumps({"ok": True, "message": "nothing to transcribe",
                              "skipped_batched": len(skipped_batched)}, ensure_ascii=False))
            return 0
        manifest_path = batch_dir / "manifest.json"
        write_json(manifest_path, rows)
        ffmpeg = find_ffmpeg(args.ffmpeg)
        if not ffmpeg:
            print(json.dumps({"ok": False, "stage": "merge", "reason": "no ffmpeg found",
                              "hint": "install ffmpeg, pip install imageio-ffmpeg, or pass --ffmpeg"},
                             ensure_ascii=False, indent=2))
            return 4
        cmd = [sys.executable, str(QIANWEN_SKILL / "scripts" / "batch_folder.py"),
               str(inputs), "--out-dir", str(batch_dir), "--manifest", str(manifest_path),
               "--ffmpeg", ffmpeg]
        proc = run(cmd, timeout=args.timeout)
        sys.stdout.write(proc.stdout or "")
        if proc.stderr:
            sys.stderr.write(proc.stderr)
        if proc.returncode != 0:
            print(json.dumps({"ok": False, "stage": "merge", "reason": "ffmpeg missing or merge failed",
                              "hint": "install ffmpeg or pass --ffmpeg", "batch": str(batch_dir)},
                             ensure_ascii=False, indent=2))
            return 4
        print(json.dumps({"ok": True, "batch": str(batch_dir),
                          "skipped_batched": len(skipped_batched),
                          "next": "upload the batch .m4a with qianwen-audioread-web-state, export 原文.md, then run transcribe split"},
                         ensure_ascii=False, indent=2))
        return 0
    if args.action == "split":
        if not args.mapping or not args.transcript:
            raise SystemExit("--mapping and --transcript are required for split")
        out_dir = Path(args.out_dir or (root / "transcripts")).expanduser()
        proc = run([sys.executable, str(QIANWEN_SKILL / "scripts" / "split_transcript.py"),
                    "--mapping", args.mapping, "--transcript", args.transcript,
                    "--out-dir", str(out_dir)], timeout=300)
        sys.stdout.write(proc.stdout or "")
        if proc.returncode != 0:
            return proc.returncode
        mapping = load_json(Path(args.mapping), [])
        by_id = {}
        for i, row in enumerate(mapping, 1):
            aweme_id = row.get("aweme_id")
            if not aweme_id:
                continue
            # split_transcript names files by mapping index: NNN_<stem>.md.
            match = transcript_match(row, i, out_dir)
            if match:
                by_id[aweme_id] = match
        manifest = load_json(root / "manifest.json") or {"items": {}}
        for aweme_id, path in by_id.items():
            if aweme_id in manifest["items"]:
                manifest["items"][aweme_id]["phase"] = "TEXT"
                manifest["items"][aweme_id]["transcript"] = str(path)
        write_json(root / "manifest.json", manifest)
        print(json.dumps({"ok": True, "split": len(by_id), "out": str(out_dir)}, ensure_ascii=False, indent=2))
        return 0
    raise SystemExit(f"unknown transcribe action: {args.action}")


def wiki_projects() -> list[dict]:
    state = load_json(APP_STATE, {})
    return [
        {"id": info.get("id"), "name": info.get("name"), "path": info.get("path")}
        for info in (state.get("projectRegistry") or {}).values()
    ]


def cmd_wiki(args) -> int:
    root = Path(args.root).expanduser()
    source = load_json(root / "source.json", {})
    manifest = load_json(root / "manifest.json")
    if not manifest:
        raise SystemExit("no manifest; run plan first")
    if args.action == "match":
        projects = wiki_projects()
        keywords = [source.get("name") or "", source.get("ref") or ""]
        print(json.dumps({"ok": True, "projects": projects, "keywords": keywords,
                          "note": "match is agent-led: search each project for the keywords; do not auto-import"}, ensure_ascii=False, indent=2))
        return 0
    if args.action == "verify":
        if not args.project:
            raise SystemExit("--project is required for verify")
        queue = load_json(WIKI_ROOT / "data" / "wiki" / args.project / ".llm-wiki" / "ingest-queue.json", [])
        pending = [x for x in queue if x.get("status") in ("pending", "processing")]
        failed = [x for x in queue if x.get("status") == "failed"]
        marked = 0
        if not pending and not failed:
            for row in manifest["items"].values():
                if row.get("phase") == "RAW" and row.get("wiki_project") == args.project:
                    row["phase"] = "QUEUED"
                    marked += 1
            write_json(root / "manifest.json", manifest)
        print(json.dumps({"ok": not failed, "pending": len(pending), "failed": len(failed),
                          "marked_queued": marked}, ensure_ascii=False, indent=2))
        return 1 if failed else 0
    if args.action == "import":
        if not args.project:
            raise SystemExit("--project is required for import")
        project_root = WIKI_ROOT / "data" / "wiki" / args.project
        if not project_root.is_dir():
            raise SystemExit(f"wiki project not found: {project_root}")
        raw_dir = project_root / "raw" / "sources" / args.subdir.strip("/")
        raw_dir.mkdir(parents=True, exist_ok=True)
        written = updated = skipped = skipped_elsewhere = 0
        sources_root = project_root / "raw" / "sources"
        for row in manifest["items"].values():
            if row["type"] != "video":
                continue
            if row["phase"] not in ("MEDIA", "TEXT", "RAW", "QUEUED"):
                continue
            if getattr(args, "transcribed_only", False) and row["phase"] != "TEXT" and not row.get("transcript"):
                continue
            target = raw_dir / f"video-{row['id']}.md"
            if not target.exists():
                elsewhere = sorted(sources_root.rglob(f"video-{row['id']}.md"))
                if elsewhere:
                    skipped_elsewhere += 1
                    row["wiki_project"] = args.project
                    continue
            desc = (row.get("desc") or "").strip()
            transcript = ""
            transcript_path = row.get("transcript")
            if transcript_path and Path(transcript_path).is_file():
                transcript = Path(transcript_path).read_text(encoding="utf-8").strip()
            body = (
                f"# {desc or row['id']}\n\n"
                f"- 类型：视频\n"
                f"- 作者：{source.get('name','')}\n"
                f"- 原链接：{row.get('url','')}\n"
                f"- 来源：{source.get('kind','')} / {source.get('name','')}\n\n"
                f"## 简介\n\n{desc}\n"
            )
            if transcript:
                body += f"\n## 转写\n\n{transcript}\n"
            if target.exists():
                if target.read_text(encoding="utf-8") == body:
                    skipped += 1
                    if row["phase"] in ("MEDIA", "TEXT"):
                        row["phase"] = "RAW"
                    row["wiki_project"] = args.project
                    continue
                target.write_text(body, encoding="utf-8")
                updated += 1
            else:
                target.write_text(body, encoding="utf-8")
                written += 1
            row["phase"] = "RAW"
            row["wiki_project"] = args.project
        write_json(root / "manifest.json", manifest)
        proc = run(["llm-wiki-admin", "--project", args.project, "rescan", "--yes"], timeout=300)
        print(json.dumps({"ok": proc.returncode == 0, "written": written, "updated": updated,
                          "skipped_identical": skipped, "skipped_elsewhere": skipped_elsewhere,
                          "rescan": (proc.stdout or "").strip()[-2000:]},
                         ensure_ascii=False, indent=2))
        return proc.returncode
    raise SystemExit(f"unknown wiki action: {args.action}")


def cmd_status(args) -> int:
    root = Path(args.root).expanduser()
    manifest = load_json(root / "manifest.json")
    if not manifest:
        raise SystemExit(f"no manifest under {root}")
    counts = {}
    for row in manifest["items"].values():
        counts[row["phase"]] = counts.get(row["phase"], 0) + 1
    print(json.dumps({"ok": True, "source": manifest.get("source"), "total": len(manifest["items"]),
                      "phases": counts, "added": manifest.get("added"), "removed": manifest.get("removed")},
                     ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="douyin-to-wiki")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("collect", help="collect a creator or favorites snapshot")
    p.add_argument("--source", required=True, help="favorites:<name> or creator:<url|sec_uid>")
    p.set_defaults(func=cmd_collect)

    p = sub.add_parser("plan", help="diff the snapshot and build the manifest")
    p.add_argument("--source", default="", help="favorites:<name> or creator:<url|sec_uid>")
    p.add_argument("--root", default="")
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("archive", help="download media / archive notes via the douyin skill")
    p.add_argument("--root", required=True)
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--no-download", action="store_true")
    p.add_argument("--timeout", type=int, default=3600)
    p.set_defaults(func=cmd_archive)

    p = sub.add_parser("status", help="show phases")
    p.add_argument("--root", required=True)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("transcribe", help="merge short videos to one batch and split the transcript")
    p.add_argument("action", choices=["prepare", "split"])
    p.add_argument("--root", required=True)
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--mapping", default="")
    p.add_argument("--transcript", default="")
    p.add_argument("--out-dir", default="")
    p.add_argument("--ffmpeg", default="")
    p.add_argument("--rebatch", action="store_true", help="include IDs already merged into a previous batch")
    p.add_argument("--timeout", type=int, default=3600)
    p.set_defaults(func=cmd_transcribe)

    p = sub.add_parser("wiki", help="match or import into an llm-wiki project")
    p.add_argument("action", choices=["match", "import", "verify"])
    p.add_argument("--root", required=True)
    p.add_argument("--project", default="")
    p.add_argument("--subdir", default="", help="directory under raw/sources, e.g. 钟灏论道")
    p.add_argument("--transcribed-only", action="store_true", help="import only items with a transcript")
    p.set_defaults(func=cmd_wiki)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
