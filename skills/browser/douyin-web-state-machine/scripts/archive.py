# -*- coding: utf-8 -*-
"""Small helpers for an ID-first Douyin media archive.

Layout:
    <root>/media/<aweme_id>/video.mp4
    <root>/by-title/<title>_<aweme_id>.mp4 -> ../media/<aweme_id>/video.mp4
    <root>/metadata/videos.jsonl
    <root>/metadata/videos.csv
    <root>/metadata/notes.jsonl
    <root>/metadata/notes.csv
    <root>/metadata/README.md
    <root>/MANIFEST.csv
    <root>/raw/<aweme_id>.json.gz

Default root: <skill>/data/<task>/ (self-contained; never write elsewhere
unless the user explicitly asks).
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = 1

CSV_COLUMNS = [
    "aweme_id", "title", "desc", "create_time", "author_nickname",
    "author_unique_id", "digg_count", "collect_count", "comment_count",
    "share_count", "duration_ms", "width", "height", "cover_url",
    "file", "bytes", "sha256", "downloaded_at", "status",
]

NOTES_CSV_COLUMNS = [
    "aweme_id", "title", "desc", "create_time", "author_nickname",
    "author_unique_id", "digg_count", "collect_count", "comment_count",
    "share_count", "width", "height", "cover_url", "url", "status",
]

MANIFEST_COLUMNS = [
    "type", "aweme_id", "title", "author", "duration_ms",
    "file", "status", "bytes", "sha256", "url",
]



DEFAULT_TASK_NAME = "default"


def skill_root() -> Path:
    """The skill directory that owns the default data store."""
    return Path(__file__).resolve().parent.parent


def safe_task_name(name: str, max_len: int = 80) -> str:
    """A single safe path component for a task/folder name."""
    text = re.sub(r"\s+", " ", str(name or "")).strip()
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", text)
    text = text.strip(" .")
    if len(text) > max_len:
        text = text[:max_len].rstrip(" .")
    return text or DEFAULT_TASK_NAME


def default_root(task_name: str = DEFAULT_TASK_NAME) -> Path:
    """Default archive root: <skill>/data/<task>/.

    Data stays inside the skill so the skill is self-contained. Do not write
    archives to ~/Downloads or a project directory unless the user asks.
    """
    return skill_root() / "data" / safe_task_name(task_name)


def default_favorites_root(folder_name: str) -> Path:
    """Default root for a Douyin favorites folder: data/抖音收藏_<folder>."""
    return skill_root() / "data" / safe_task_name(f"抖音收藏_{folder_name}")


def media_path(root: str | Path, aweme_id: str, name: str = "video.mp4") -> Path:
    """Canonical media path. The ID is the key; the title never enters the path."""
    return Path(root) / "media" / str(aweme_id) / name


def sha256_file(path: str | Path, chunk_size: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _url_list(value: dict | None) -> list[str]:
    return list((value or {}).get("url_list") or [])


def _cover_url(video: dict) -> str:
    for key in ("raw_cover", "origin_cover", "cover", "dynamic_cover"):
        urls = _url_list(video.get(key))
        if urls:
            return urls[-1]
    return ""


def _play_url(video: dict) -> str:
    for key in ("play_addr_h264", "play_addr_256", "play_addr"):
        urls = _url_list(video.get(key))
        if urls:
            return urls[-1]
    return ""


def _uid_hash(uid: str) -> str:
    return hashlib.sha256(str(uid or "").encode("utf-8")).hexdigest()[:16]


def record_from_detail(
    detail: dict,
    *,
    root: str | Path,
    folder: str = "",
    sha256: str = "",
    bytes_: int | None = None,
    downloaded_at: str | None = None,
    legacy_filename: str | None = None,
    raw_file: str | None = None,
) -> dict:
    """Build one archive record from an ``aweme_detail`` object.

    ``title`` is the full desc. It is never truncated; filenames stay ID-only.
    """
    detail = detail or {}
    aweme_id = str(detail.get("aweme_id") or "")
    video = detail.get("video") or {}
    author = detail.get("author") or {}
    stats = detail.get("statistics") or {}
    music = detail.get("music") or {}
    rel = f"media/{aweme_id}/video.mp4"
    path = Path(root) / rel
    size = bytes_ if bytes_ is not None else (path.stat().st_size if path.exists() else None)
    return {
        "schema_version": SCHEMA_VERSION,
        "aweme_id": aweme_id,
        "aweme_url": f"https://www.douyin.com/video/{aweme_id}",
        "title": str(detail.get("desc") or "").strip(),
        "desc": str(detail.get("desc") or ""),
        "create_time": detail.get("create_time"),
        "aweme_type": detail.get("aweme_type"),
        "author": {
            "nickname": str(author.get("nickname") or ""),
            "unique_id": str(author.get("unique_id") or ""),
            "uid_hash": _uid_hash(author.get("uid") or author.get("sec_uid") or ""),
        },
        "stats": {
            "digg_count": stats.get("digg_count"),
            "collect_count": stats.get("collect_count"),
            "comment_count": stats.get("comment_count"),
            "share_count": stats.get("share_count"),
            "play_count": stats.get("play_count"),
        },
        "video": {
            "duration_ms": video.get("duration"),
            "width": video.get("width"),
            "height": video.get("height"),
            "ratio": video.get("ratio") or "",
            "cover_url": _cover_url(video),
            "play_url": _play_url(video),
        },
        "music": {"title": music.get("title") or "", "author": music.get("author") or ""},
        "source": {"folder": folder},
        "file": rel,
        "bytes": size,
        "sha256": sha256,
        "downloaded_at": downloaded_at,
        "legacy_filename": legacy_filename,
        "raw_file": raw_file,
        "status": "downloaded",
    }


def read_jsonl(path: str | Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: str | Path, rows: Iterable[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def _deep_update(old: dict, new: dict) -> dict:
    merged = dict(old)
    for key, value in new.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_update(merged[key], value)
        elif value not in (None, "", [], {}):
            merged[key] = value
    return merged


def upsert_records(path: str | Path, new_rows: Iterable[dict], key: str = "aweme_id") -> list[dict]:
    rows = {str(row.get(key)): row for row in read_jsonl(path)}
    for row in new_rows:
        row_key = str(row.get(key))
        rows[row_key] = _deep_update(rows.get(row_key, {}), row)
    ordered = sorted(rows.values(), key=lambda row: str(row.get(key)))
    write_jsonl(path, ordered)
    return ordered


def reconcile_counts(declared_total: int | None, items: Iterable[dict]) -> dict:
    """Compare a favorites folder's declared total with collected items.

    ``declared_total`` is the sidebar/folder number. It can include items that
    are deleted, private, or no longer collectable; the API list is the source
    of truth for what can be archived. No IDs are invented for the gap.
    """
    rows = list(items or [])
    try:
        declared = int(declared_total) if declared_total is not None else None
    except (TypeError, ValueError):
        declared = None
    counts = Counter(str(row.get("type") or "unknown") for row in rows)
    collected = len(rows)
    return {
        "declared_total": declared,
        "collected_total": collected,
        "missing_count": max(declared - collected, 0) if declared is not None else None,
        "surplus_count": max(collected - declared, 0) if declared is not None else None,
        "by_type": dict(sorted(counts.items())),
        "note": (
            "declared_total can include deleted or private items; "
            "the API list is authoritative for collectable items."
        ),
    }


def write_csv(path: str | Path, rows: Iterable[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            author = row.get("author") or {}
            stats = row.get("stats") or {}
            video = row.get("video") or {}
            writer.writerow({
                "aweme_id": row.get("aweme_id"),
                "title": " ".join(str(row.get("title") or "").split()),
                "desc": " ".join(str(row.get("desc") or "").split()),
                "create_time": row.get("create_time"),
                "author_nickname": author.get("nickname"),
                "author_unique_id": author.get("unique_id"),
                "digg_count": stats.get("digg_count"),
                "collect_count": stats.get("collect_count"),
                "comment_count": stats.get("comment_count"),
                "share_count": stats.get("share_count"),
                "duration_ms": video.get("duration_ms"),
                "width": video.get("width"),
                "height": video.get("height"),
                "cover_url": video.get("cover_url"),
                "file": row.get("file"),
                "bytes": row.get("bytes"),
                "sha256": row.get("sha256"),
                "downloaded_at": row.get("downloaded_at"),
                "status": row.get("status"),
            })


def _byte_trim(text: str, max_bytes: int) -> str:
    """Trim a UTF-8 string without splitting a character."""
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    return raw[:max_bytes].decode("utf-8", "ignore").rstrip(" .")


def title_link_name(title: str, aweme_id: str, max_bytes: int = 240) -> str:
    """A readable Finder symlink name: title + id + .mp4.

    The id keeps names unique and the byte budget keeps macOS happy. The
    canonical file stays at media/<aweme_id>/video.mp4.
    """
    aweme_id = str(aweme_id or "").strip()
    if not aweme_id:
        return ""
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", str(title or ""))
    text = re.sub(r"\s+", " ", text).strip(" .")
    if not text:
        text = "video"
    # Reserve room for "_<id>.mp4".
    budget = max(20, max_bytes - len(aweme_id) - 5)
    return f"{_byte_trim(text, budget)}_{aweme_id}.mp4"


def write_title_links(root: str | Path, records: Iterable[dict]) -> dict:
    """Create flat, human-readable symlinks under <root>/by-title/.

    Canonical media remains media/<aweme_id>/video.mp4. Existing symlinks in
    by-title/ are rebuilt; regular files are never deleted. Missing media is
    reported and skipped.
    """
    root = Path(root)
    link_dir = root / "by-title"
    link_dir.mkdir(parents=True, exist_ok=True)

    for child in list(link_dir.iterdir()):
        if child.is_symlink():
            child.unlink()

    created: list[str] = []
    skipped: list[dict] = []
    for row in records:
        aweme_id = str(row.get("aweme_id") or "").strip()
        target = root / "media" / aweme_id / "video.mp4"
        if not aweme_id:
            skipped.append({"aweme_id": "", "reason": "missing aweme_id"})
            continue
        if not target.exists():
            skipped.append({"aweme_id": aweme_id, "reason": "missing media"})
            continue
        name = title_link_name(row.get("title") or row.get("desc") or "", aweme_id)
        link = link_dir / name
        if link.exists() or link.is_symlink():
            if link.is_symlink():
                link.unlink()
            else:
                skipped.append({"aweme_id": aweme_id, "reason": "name collision with regular file"})
                continue
        link.symlink_to(Path("..") / "media" / aweme_id / "video.mp4")
        created.append(name)

    readme = link_dir / "README.txt"
    if not readme.exists():
        readme.write_text(
            "Symlinks to ../media/<aweme_id>/video.mp4. "
            "Canonical files stay in media/; this folder is only for Finder/Quick Look.\n",
            encoding="utf-8",
        )

    return {"link_dir": str(link_dir), "created": len(created), "skipped": skipped}


def _note_record(item: dict) -> dict:
    item = item or {}
    aweme_id = str(item.get("id") or item.get("aweme_id") or "")
    author = item.get("author") or {}
    stats = item.get("stats") or {}
    desc = str(item.get("desc") or "")
    return {
        "aweme_id": aweme_id,
        "title": desc,
        "desc": desc,
        "create_time": item.get("create_time"),
        "author": {
            "nickname": str(author.get("nickname") or ""),
            "unique_id": str(author.get("unique_id") or ""),
        },
        "stats": {
            "digg_count": stats.get("digg_count"),
            "collect_count": stats.get("collect_count"),
            "comment_count": stats.get("comment_count"),
            "share_count": stats.get("share_count"),
        },
        "width": item.get("width"),
        "height": item.get("height"),
        "cover_url": str(item.get("cover_url") or ""),
        "url": f"https://www.douyin.com/note/{aweme_id}",
        "status": "note_skipped",
    }


def write_notes_csv(path: str | Path, rows: Iterable[dict]) -> None:
    """Write the image-post (图文) inventory with a fixed column set."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=NOTES_CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            author = row.get("author") or {}
            stats = row.get("stats") or {}
            writer.writerow({
                "aweme_id": row.get("aweme_id"),
                "title": " ".join(str(row.get("title") or "").split()),
                "desc": " ".join(str(row.get("desc") or "").split()),
                "create_time": row.get("create_time"),
                "author_nickname": author.get("nickname"),
                "author_unique_id": author.get("unique_id"),
                "digg_count": stats.get("digg_count"),
                "collect_count": stats.get("collect_count"),
                "comment_count": stats.get("comment_count"),
                "share_count": stats.get("share_count"),
                "width": row.get("width"),
                "height": row.get("height"),
                "cover_url": row.get("cover_url"),
                "url": row.get("url"),
                "status": row.get("status"),
            })


def write_notes_archive(root: str | Path, items: Iterable[dict]) -> list[dict]:
    """Write metadata/notes.jsonl and metadata/notes.csv from folder items.

    Notes stay undownloaded by default; this only makes the skipped 图文
    visible and searchable instead of reducing them to a count.
    """
    root = Path(root)
    existing = {
        str(row.get("aweme_id")): row
        for row in read_jsonl(root / "metadata" / "notes.jsonl")
        if row.get("aweme_id")
    }
    rows: list[dict] = []
    seen: set[str] = set()
    for item in items or []:
        if str(item.get("type") or "") != "note":
            continue
        rec = _note_record(item)
        if not rec["aweme_id"] or rec["aweme_id"] in seen:
            continue
        seen.add(rec["aweme_id"])
        old = existing.get(rec["aweme_id"])
        if old and old.get("note_dir"):
            rec = {**rec, **old}
        rows.append(rec)
    write_jsonl(root / "metadata" / "notes.jsonl", rows)
    write_notes_csv(root / "metadata" / "notes.csv", rows)
    return rows


def _manifest_row(root: Path, row: dict, kind: str) -> dict:
    aweme_id = str(row.get("aweme_id") or "").strip()
    author = row.get("author") or {}
    author_name = author.get("nickname") if isinstance(author, dict) else str(author or "")
    if not author_name:
        author_name = row.get("author_nickname") or ""
    duration = row.get("duration_ms")
    if duration is None:
        duration = (row.get("video") or {}).get("duration_ms")
    file_rel = str(row.get("file") or "")
    if kind == "note" and not file_rel:
        note_md = root / "notes" / aweme_id / "note.md"
        if note_md.exists():
            file_rel = f"notes/{aweme_id}/note.md"
    status = str(row.get("status") or ("note_skipped" if kind == "note" else "downloaded"))
    url = str(row.get("aweme_url") or row.get("url") or "")
    if not url and aweme_id:
        url = f"https://www.douyin.com/{'note' if kind == 'note' else 'video'}/{aweme_id}"
    title = str(row.get("title") or row.get("desc") or "").strip()
    if not title:
        title = f"(无标题) {aweme_id}" if aweme_id else "(无标题)"
    return {
        "type": kind,
        "aweme_id": aweme_id,
        "title": title,
        "author": str(author_name or "(未知作者)"),
        "duration_ms": duration if duration is not None else "",
        "file": file_rel,
        "status": status,
        "bytes": row.get("bytes") if row.get("bytes") is not None else "",
        "sha256": str(row.get("sha256") or ""),
        "url": url,
    }


def write_manifest(root: str | Path, video_rows: Iterable[dict], note_rows: Iterable[dict] = ()) -> dict:
    """Write a single human-facing MANIFEST.csv for videos and notes.

    ``videos.jsonl`` remains authoritative for videos and
    ``metadata/notes.jsonl`` for the note inventory. This file is a generated
    cross-type index, not another editable source of truth.
    """
    root = Path(root)
    rows = [_manifest_row(root, row, "video") for row in video_rows]
    rows += [_manifest_row(root, row, "note") for row in note_rows]
    rows.sort(key=lambda row: (row["type"] != "video", str(row["title"]).casefold(), row["aweme_id"]))
    path = root / "MANIFEST.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row["type"] for row in rows)
    return {"path": str(path), "total": len(rows), "by_type": dict(sorted(counts.items()))}


def write_metadata_readme(root: str | Path) -> Path:
    """Explain which metadata file is authoritative and which are logs."""
    root = Path(root)
    videos = read_jsonl(root / "metadata" / "videos.jsonl")
    notes = read_jsonl(root / "metadata" / "notes.jsonl")
    path = root / "metadata" / "README.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""# metadata 说明

本目录是索引、日志和原始数据，不是媒体文件目录。媒体在 `../media/`，图文未来在 `../notes/`。

## 权威顺序

1. `videos.jsonl`：视频的权威记录。完整标题、描述、作者、互动、时长、文件、`sha256` 以它为准。
2. `notes.jsonl`：图文清单。当前是收藏夹里 90 条图文的库存；图文下载后，单条详情以 `../notes/<aweme_id>/note.json` 为准。
3. `../MANIFEST.csv`：由上面两份数据生成的跨类型总索引，方便人看，不手工编辑。

## 文件

| 文件 | 作用 |
|---|---|
| `videos.jsonl` | 视频权威记录，一行一个视频 |
| `videos.csv` | 视频扁平表，Excel 可读 |
| `notes.jsonl` | 图文清单，一行一个图文 |
| `notes.csv` | 图文扁平表 |
| `../MANIFEST.csv` | 视频 + 图文总索引 |
| `index.html` | 可搜索浏览页，双击打开 |
| `details.jsonl` | 详情抓取的紧凑记录 |
| `folder-snapshot.json` | 收藏夹快照（含未下载项） |
| `source-manifest.json` | 抓取时的收藏夹清单 |
| `reconciliation.json` | 收藏夹声明数与实际返回数的对账 |
| `download-progress.jsonl` | 视频下载日志 |
| `fetch-detail-progress.jsonl` | 详情回填日志 |
| `note-progress.jsonl` | 图文抓取日志 |
| `legacy/` | 迁移前清单和历史文件，不是当前入口 |

## 现状

- 视频：{len(videos)} 条。
- 图文清单：{len(notes)} 条。
- 原始详情：`../raw/<aweme_id>.json.gz`，用于回溯，不是日常入口。
- `by-title/` 是符号链接，方便 Finder，不是第二份媒体。
""",
        encoding="utf-8",
    )
    return path
