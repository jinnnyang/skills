#!/usr/bin/env python3
"""Download and organize Douyin image posts (图文) into the archive.

Usage:
    python3 scripts/note_archive.py "怎么装修" --limit 3
    python3 scripts/note_archive.py "怎么装修" --ids 7709465917747531625
    python3 scripts/note_archive.py "怎么装修" --no-images
    python3 scripts/note_archive.py "怎么装修" --refresh

The note inventory (metadata/notes.jsonl) is the starting point. The browser
stays on one healthy /note/<seed> page and fetches each note by aweme_id.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive

NOTE_INDEX_COLUMNS = [
    "aweme_id", "type", "title", "desc", "create_time", "author_nickname",
    "author_unique_id", "digg_count", "collect_count", "comment_count",
    "share_count", "width", "height", "cover_url", "image_count",
    "downloaded_count", "bytes", "status", "note_dir", "url", "updated_at",
]


def _run_ego(script: str, timeout: int = 60 * 60) -> dict:
    exe = shutil.which("ego-browser")
    if not exe:
        raise RuntimeError("ego-browser not found on PATH")
    proc = subprocess.run(
        [exe, "nodejs"],
        input=script,
        text=True,
        capture_output=True,
        timeout=timeout,
    )
    output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    payload = None
    for line in output.splitlines():
        if line.startswith("RESULT "):
            payload = json.loads(line[len("RESULT "):])
    if payload is None:
        raise RuntimeError(f"ego-browser returned no result (exit {proc.returncode}):\n{output[-2000:]}")
    if proc.returncode != 0:
        raise RuntimeError(f"ego-browser failed (exit {proc.returncode}): {payload}")
    return payload


def _inventory(root: Path) -> list[dict]:
    rows = archive.read_jsonl(root / "metadata" / "notes.jsonl")
    if rows:
        return rows
    snapshot_path = root / "metadata" / "folder-snapshot.json"
    if snapshot_path.exists():
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        return [
            {"aweme_id": str(item.get("id") or ""), "title": item.get("desc") or "",
             "desc": item.get("desc") or "", "author": item.get("author") or {},
             "stats": item.get("stats") or {}, "url": f"https://www.douyin.com/note/{item.get('id')}"}
            for item in snapshot.get("items") or []
            if str(item.get("type") or "") == "note" and item.get("id")
        ]
    raise RuntimeError("no note inventory; run archive_folder.py --no-download first")


def _note_json(root: Path, aweme_id: str) -> dict | None:
    path = root / "notes" / aweme_id / "note.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _author_name(row: dict) -> str:
    author = row.get("author") or {}
    return str(author.get("nickname") if isinstance(author, dict) else author or "")


def _compact_note(root: Path, row: dict) -> dict:
    aweme_id = str(row.get("aweme_id") or "").strip()
    full = _note_json(root, aweme_id) or {}
    source = {**row, **full}
    author = source.get("author") or {}
    stats = source.get("stats") or {}
    images = source.get("images") or []
    note_dir = f"notes/{aweme_id}" if (root / "notes" / aweme_id / "note.json").exists() else ""
    status = str(source.get("status") or ("note_skipped" if not note_dir else "unknown"))
    image_count = source.get("image_count")
    if image_count is None:
        image_count = len(images)
    downloaded_count = source.get("downloaded_count")
    if downloaded_count is None:
        downloaded_count = sum(1 for image in images if image.get("file"))
    return {
        "aweme_id": aweme_id,
        "type": "note",
        "title": str(source.get("title") or source.get("desc") or ""),
        "desc": str(source.get("desc") or ""),
        "create_time": source.get("create_time"),
        "author_nickname": str(author.get("nickname") if isinstance(author, dict) else author or ""),
        "author_unique_id": str(author.get("unique_id") if isinstance(author, dict) else ""),
        "digg_count": stats.get("digg_count"),
        "collect_count": stats.get("collect_count"),
        "comment_count": stats.get("comment_count"),
        "share_count": stats.get("share_count"),
        "width": source.get("width"),
        "height": source.get("height"),
        "cover_url": str(source.get("cover_url") or ""),
        "image_count": image_count,
        "downloaded_count": downloaded_count,
        "bytes": source.get("bytes") if source.get("bytes") is not None else "",
        "status": status,
        "note_dir": note_dir,
        "url": str(source.get("url") or f"https://www.douyin.com/note/{aweme_id}"),
        "updated_at": str(source.get("updated_at") or ""),
    }


def build_index(root: Path, inventory: Iterable[dict]) -> list[dict]:
    rows = {str(row.get("aweme_id")): row for row in inventory if row.get("aweme_id")}
    for note_json in sorted((root / "notes").glob("*/note.json")):
        try:
            full = json.loads(note_json.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        aweme_id = str(full.get("aweme_id") or note_json.parent.name)
        rows[aweme_id] = {**rows.get(aweme_id, {}), **full}
    return sorted((_compact_note(root, row) for row in rows.values()), key=lambda row: row["aweme_id"])


def write_index(root: Path, rows: Iterable[dict]) -> None:
    rows = list(rows)
    archive.write_jsonl(root / "metadata" / "notes.jsonl", rows)
    path = root / "metadata" / "notes.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=NOTE_INDEX_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def _byte_trim(text: str, max_bytes: int) -> str:
    raw = text.encode("utf-8")
    return text if len(raw) <= max_bytes else raw[:max_bytes].decode("utf-8", "ignore").rstrip(" .")


def note_link_name(title: str, aweme_id: str, max_bytes: int = 240) -> str:
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", str(title or ""))
    text = re.sub(r"\s+", " ", text).strip(" .") or "note"
    budget = max(20, max_bytes - len(aweme_id) - 4)
    return f"{_byte_trim(text, budget)}_{aweme_id}.md"


def write_links(root: Path, rows: Iterable[dict]) -> dict:
    link_dir = root / "notes" / "by-title"
    link_dir.mkdir(parents=True, exist_ok=True)
    for child in list(link_dir.iterdir()):
        if child.is_symlink():
            child.unlink()
    created = 0
    skipped = []
    for row in rows:
        aweme_id = str(row.get("aweme_id") or "")
        note_md = root / "notes" / aweme_id / "note.md"
        if not aweme_id or not note_md.exists():
            continue
        name = note_link_name(row.get("title") or row.get("desc") or "", aweme_id)
        link = link_dir / name
        if link.exists() or link.is_symlink():
            skipped.append({"aweme_id": aweme_id, "reason": "name collision"})
            continue
        link.symlink_to(Path("..") / aweme_id / "note.md")
        created += 1
    readme = link_dir / "README.txt"
    if not readme.exists():
        readme.write_text("Symlinks to ../<aweme_id>/note.md. Canonical notes stay in notes/<id>/.\n", encoding="utf-8")
    return {"created": created, "skipped": skipped}


def write_report(root: Path, rows: Iterable[dict], run: dict | None = None) -> Path:
    rows = list(rows)
    counts = Counter(row["status"] for row in rows)
    images = sum(int(row.get("image_count") or 0) for row in rows)
    downloaded = sum(int(row.get("downloaded_count") or 0) for row in rows)
    total_bytes = sum(int(row.get("bytes") or 0) for row in rows)
    failed = [row for row in rows if row["status"] in ("failed", "partial")]
    lines = [
        "# 图文归档报告",
        "",
        f"- 笔记：{len(rows)} 条",
        f"- 状态：{', '.join(f'{key}={value}' for key, value in sorted(counts.items()))}",
        f"- 图片：{downloaded}/{images} 张已下载，合计 {total_bytes} 字节",
        f"- 待处理：{counts.get('note_skipped', 0)} 条",
        f"- 输出：`notes/<aweme_id>/note.md`、`note.json`、`images/`",
        "",
    ]
    if run:
        lines += [
            "## 本次运行",
            "",
            f"- 请求：{run.get('requested', 0)}",
            f"- 下载：{len(run.get('downloaded') or [])}",
            f"- 跳过：{len(run.get('skipped') or [])}",
            f"- 失败：{len(run.get('failed') or [])}",
            f"- 停止：{run.get('stopped', False)} {run.get('error') or ''}",
            "",
        ]
        if run.get("failed"):
            lines += ["| ID | 阶段 | 错误 |", "|---|---|---|"]
            for item in run["failed"]:
                lines.append(f"| {item.get('id')} | {item.get('stage','')} | {str(item.get('error',''))[:120]} |")
            lines.append("")
    if failed:
        lines += ["## 需要补跑", "", "| ID | 状态 | 已下载/总数 |", "|---|---|---:|"]
        for row in failed:
            lines.append(f"| {row['aweme_id']} | {row['status']} | {row['downloaded_count']}/{row['image_count']} |")
        lines.append("")
    path = root / "notes" / "report.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_notes_readme(root: Path) -> None:
    text = """# 图文笔记

单条笔记：

```text
notes/<aweme_id>/
  note.md          # 人读：标题、作者、正文、图片
  note.json        # 机器读：完整元数据 + 图片清单 + hash
  images/001.jpg   # 按原顺序保存
```

索引：

- `../metadata/notes.jsonl` / `notes.csv`：一条笔记一行
- `../MANIFEST.csv`：视频 + 图文总索引
- `by-title/`：指向 `../<aweme_id>/note.md` 的符号链接
- `report.md`：本次运行和需要补跑的项目

图片识别和内容摘要不在这里做；下游读取 `note.json` 和 `images/` 后写 `summary.md`。
"""
    path = root / "notes" / "README.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _pending_ids(root: Path, inventory: list[dict], refresh: bool) -> list[str]:
    ids = []
    for row in inventory:
        aweme_id = str(row.get("aweme_id") or "")
        if not aweme_id:
            continue
        if not refresh:
            full = _note_json(root, aweme_id)
            if full and full.get("status") == "complete":
                images = full.get("images") or []
                if images and all(image.get("file") and (root / "notes" / aweme_id / image["file"]).exists() for image in images):
                    continue
        ids.append(aweme_id)
    return ids


def main() -> int:
    parser = argparse.ArgumentParser(description="Download and organize Douyin image posts.")
    parser.add_argument("folder", nargs="?", default="", help="favorites folder name; default root uses it")
    parser.add_argument("--root", default="", help="archive root; default is skill data/抖音收藏_<folder>")
    parser.add_argument("--limit", type=int, default=5, help="max notes to process; default 5; 0 = all pending")
    parser.add_argument("--ids", default="", help="comma-separated aweme_ids to process")
    parser.add_argument("--refresh", action="store_true", help="re-fetch details even if complete")
    parser.add_argument("--refresh-images", action="store_true", help="re-download images on refresh")
    parser.add_argument("--no-images", action="store_true", help="write metadata only, do not download images")
    parser.add_argument("--seed-id", default="", help="healthy /note id used as the API page context")
    parser.add_argument("--delay-min", type=int, default=2000, help="min dwell between notes, ms")
    parser.add_argument("--delay-max", type=int, default=45000, help="max dwell between notes, ms")
    args = parser.parse_args()

    if args.root:
        root = Path(args.root).expanduser()
    elif args.folder:
        root = archive.default_favorites_root(args.folder)
    else:
        parser.error("provide a folder or --root")
    root.mkdir(parents=True, exist_ok=True)

    inventory = _inventory(root)
    by_id = {str(row.get("aweme_id")): row for row in inventory}
    if args.ids:
        wanted = [part.strip() for part in args.ids.split(",") if part.strip()]
        for aweme_id in wanted:
            if aweme_id not in by_id:
                inventory.append({"aweme_id": aweme_id, "title": "", "desc": ""})
        pending = wanted
    else:
        pending = _pending_ids(root, inventory, args.refresh)
    if args.limit > 0:
        pending = pending[:args.limit]

    seed = args.seed_id
    if not seed:
        for row in inventory:
            candidate = str(row.get("aweme_id") or "")
            full = _note_json(root, candidate) if candidate else None
            if full and full.get("status") == "complete":
                seed = candidate
                break
    if not seed and pending:
        seed = pending[0]

    module = (Path(__file__).resolve().parent / "note_archive.js").as_uri()
    script = f"""
const task = await taskSpace("douyin notes");
const page = (await task.pages())[0];
const {{ downloadNotes }} = await import("{module}");
try {{
  const r = await downloadNotes(page, {{
    root: {json.dumps(str(root))},
    ids: {json.dumps(pending)},
    refresh: {json.dumps(bool(args.refresh))},
    noImages: {json.dumps(bool(args.no_images))},
    refreshImages: {json.dumps(bool(args.refresh_images))},
    seedId: {json.dumps(seed)},
    delayMin: {int(args.delay_min)},
    delayMax: {int(args.delay_max)}
  }});
  console.log("RESULT " + JSON.stringify(r));
  if (!r.ok) process.exit(1);
}} catch (e) {{
  console.log("RESULT " + JSON.stringify({{ok:false, error:String(e)}}));
  process.exit(1);
}}
"""
    run = _run_ego(script) if pending else {
        "ok": True, "requested": 0, "downloaded": [], "skipped": [],
        "failed": [], "stopped": False, "error": None,
    }
    if not run.get("ok"):
        print(json.dumps({"ok": False, "stage": "download", "result": run}, ensure_ascii=False, indent=2))
        return 1

    rows = build_index(root, inventory)
    write_index(root, rows)
    links = write_links(root, rows)
    write_notes_readme(root)
    write_report(root, rows, run)
    videos = archive.read_jsonl(root / "metadata" / "videos.jsonl")
    manifest = archive.write_manifest(root, videos, rows)
    archive.write_metadata_readme(root)

    summary = {
        "ok": True,
        "root": str(root),
        "requested": len(pending),
        "run": {key: run.get(key) for key in ("downloaded", "skipped", "failed", "stopped", "error")},
        "notes_total": len(rows),
        "notes_by_status": dict(sorted(Counter(row["status"] for row in rows).items())),
        "images": {
            "total": sum(int(row.get("image_count") or 0) for row in rows),
            "downloaded": sum(int(row.get("downloaded_count") or 0) for row in rows),
            "bytes": sum(int(row.get("bytes") or 0) for row in rows),
        },
        "by_title": links,
        "manifest": manifest,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
