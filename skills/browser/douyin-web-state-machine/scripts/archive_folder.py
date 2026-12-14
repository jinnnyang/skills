
#!/usr/bin/env python3
"""One-command favorites archive.

Usage:
    python3 scripts/archive_folder.py "怎么装修"
    python3 scripts/archive_folder.py "怎么装修" --limit 20
    python3 scripts/archive_folder.py "怎么装修" --no-download

Flow: collect folder JSON -> compute missing video ids -> download missing via
one healthy /video page -> rebuild metadata/CSV/notes/by-title/reconciliation.
"""


from __future__ import annotations

import argparse
import gzip
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive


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
    marker = "RESULT "
    payload = None
    for line in output.splitlines():
        if line.startswith(marker):
            payload = json.loads(line[len(marker):])
    if payload is None:
        raise RuntimeError(f"ego-browser returned no result (exit {proc.returncode}):\n{output[-2000:]}")
    if proc.returncode != 0:
        raise RuntimeError(f"ego-browser failed (exit {proc.returncode}): {payload}")
    return payload


def _collect(root: Path, folder: str) -> dict:
    module = (Path(__file__).resolve().parent / "archive_folder.js").as_uri()
    script = f"""
const task = await taskSpace("douyin archive");
const page = (await task.pages())[0];
const {{ collectToSnapshot }} = await import("{module}");
try {{
  const r = await collectToSnapshot(page, {{ root: {json.dumps(str(root))}, folderName: {json.dumps(folder)} }});
  console.log("RESULT " + JSON.stringify(r));
  if (!r.ok) process.exit(1);
}} catch (e) {{
  console.log("RESULT " + JSON.stringify({{ok:false, error:String(e)}}));
  process.exit(1);
}}
"""
    return _run_ego(script)


def _download(root: Path, ids: list[str], limit: int, seed_id: str) -> dict:
    module = (Path(__file__).resolve().parent / "archive_folder.js").as_uri()
    script = f"""
const task = await taskSpace("douyin archive");
const page = (await task.pages())[0];
const {{ downloadMissing }} = await import("{module}");
try {{
  const r = await downloadMissing(page, {{
    root: {json.dumps(str(root))},
    ids: {json.dumps(ids)},
    limit: {int(limit)},
    seedId: {json.dumps(seed_id)}
  }});
  console.log("RESULT " + JSON.stringify(r));
}} catch (e) {{
  console.log("RESULT " + JSON.stringify({{ok:false, error:String(e)}}));
  process.exit(1);
}}
"""
    return _run_ego(script)


def _load_detail(raw_path: Path) -> dict:
    with gzip.open(raw_path, "rt", encoding="utf-8") as handle:
        payload = json.load(handle)
    return payload.get("aweme_detail") or payload


def _rebuild_metadata(root: Path, folder: str, snapshot: dict) -> dict:
    existing = {str(row.get("aweme_id")): row for row in archive.read_jsonl(root / "metadata" / "videos.jsonl")}
    records = []
    skipped = []
    now = datetime.now(timezone.utc).isoformat()
    for item in snapshot.get("items") or []:
        if str(item.get("type") or "") != "video":
            continue
        aweme_id = str(item.get("id") or item.get("aweme_id") or "")
        media = root / "media" / aweme_id / "video.mp4"
        raw = root / "raw" / f"{aweme_id}.json.gz"
        old = existing.get(aweme_id) or {}
        if not aweme_id or not media.exists():
            skipped.append({"aweme_id": aweme_id, "reason": "missing media"})
            continue
        if old.get("sha256") and old.get("bytes") and old.get("file"):
            continue
        if not raw.exists():
            skipped.append({"aweme_id": aweme_id, "reason": "missing raw detail"})
            continue
        detail = _load_detail(raw)
        rec = archive.record_from_detail(
            detail,
            root=root,
            folder=folder,
            sha256=archive.sha256_file(media),
            bytes_=media.stat().st_size,
            downloaded_at=now,
            raw_file=f"raw/{aweme_id}.json.gz",
        )
        records.append(rec)

    if records:
        archive.upsert_records(root / "metadata" / "videos.jsonl", records)
    rows = archive.read_jsonl(root / "metadata" / "videos.jsonl")
    archive.write_csv(root / "metadata" / "videos.csv", rows)

    notes = archive.write_notes_archive(root, snapshot.get("items") or [])
    manifest = archive.write_manifest(root, rows, notes)
    archive.write_metadata_readme(root)
    links = archive.write_title_links(root, rows)
    declared = snapshot.get("declared_total")
    if declared is None:
        declared = (snapshot.get("folder") or {}).get("total_number")
    if declared is None:
        old_reconciliation = root / "metadata" / "reconciliation.json"
        if old_reconciliation.exists():
            try:
                declared = json.loads(old_reconciliation.read_text(encoding="utf-8")).get("declared_total")
            except (json.JSONDecodeError, OSError):
                declared = None
    reconciliation = archive.reconcile_counts(declared, snapshot.get("items") or [])
    (root / "metadata" / "reconciliation.json").write_text(
        json.dumps(reconciliation, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {
        "records_added": len(records),
        "records_total": len(rows),
        "notes": len(notes),
        "manifest": manifest,
        "by_title": links["created"],
        "title_skipped": links["skipped"],
        "metadata_skipped": skipped,
        "reconciliation": reconciliation,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect and archive one Douyin favorites folder.")
    parser.add_argument("folder", help="favorites folder name, e.g. 怎么装修")
    parser.add_argument("--root", default="", help="archive root; default is skill data/抖音收藏_<folder>")
    parser.add_argument("--limit", type=int, default=0, help="max new videos to download; 0 = all")
    parser.add_argument("--no-download", action="store_true", help="collect and rebuild metadata only")
    parser.add_argument("--from-snapshot", default="", help="skip the browser and rebuild from an existing folder-snapshot.json")
    parser.add_argument("--seed-id", default="", help="existing healthy /video id used as API context")
    parser.add_argument("--skip-ids-file", default="", help="JSON list of ids to leave out of the download queue")
    args = parser.parse_args()

    root = Path(args.root).expanduser() if args.root else archive.default_favorites_root(args.folder)
    root.mkdir(parents=True, exist_ok=True)

    if args.from_snapshot:
        snapshot_path = Path(args.from_snapshot).expanduser()
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        collected = {
            "ok": True,
            "total": snapshot.get("total"),
            "counts": snapshot.get("counts"),
            "reconciliation": snapshot.get("reconciliation"),
        }
    else:
        collected = _collect(root, args.folder)
        if not collected.get("ok"):
            print(json.dumps({"ok": False, "stage": "collect", "result": collected}, ensure_ascii=False, indent=2))
            return 1
        snapshot = json.loads((root / "metadata" / "folder-snapshot.json").read_text(encoding="utf-8"))
    current_video_ids = [
        str(item.get("id") or item.get("aweme_id") or "")
        for item in snapshot.get("items") or []
        if str(item.get("type") or "") == "video"
    ]
    existing_rows = {str(row.get("aweme_id")) for row in archive.read_jsonl(root / "metadata" / "videos.jsonl")}
    missing_all = [
        aweme_id for aweme_id in current_video_ids
        if aweme_id and (aweme_id not in existing_rows or not (root / "media" / aweme_id / "video.mp4").exists())
    ]
    skip_ids = set()
    if args.skip_ids_file:
        skip_ids = {str(x) for x in json.loads(Path(args.skip_ids_file).expanduser().read_text(encoding="utf-8"))}
    skipped_by_ids = [aweme_id for aweme_id in missing_all if aweme_id in skip_ids]
    missing = [aweme_id for aweme_id in missing_all if aweme_id not in skip_ids]

    download_result = {"ok": True, "requested": 0, "downloaded": [], "skipped_existing": [], "unavailable": [], "failed": []}
    if missing and not args.no_download:
        seed = args.seed_id
        if not seed:
            for row in archive.read_jsonl(root / "metadata" / "videos.jsonl"):
                candidate = str(row.get("aweme_id") or "")
                if candidate and (root / "media" / candidate / "video.mp4").exists():
                    seed = candidate
                    break
        download_result = _download(root, missing, args.limit, seed)
        if not download_result.get("ok"):
            print(json.dumps({"ok": False, "stage": "download", "collect": collected, "download": download_result}, ensure_ascii=False, indent=2))
            return 1

    rebuilt = _rebuild_metadata(root, args.folder, snapshot)
    summary = {
        "ok": True,
        "folder": args.folder,
        "root": str(root),
        "collected": {
            "total": collected.get("total"),
            "counts": collected.get("counts"),
            "reconciliation": collected.get("reconciliation"),
        },
        "missing_before": len(missing),
        "skipped_wiki_raw": len(skipped_by_ids),
        "download": {
            "requested": download_result.get("requested", 0),
            "downloaded": len(download_result.get("downloaded") or []),
            "skipped_existing": len(download_result.get("skipped_existing") or []),
            "unavailable": len(download_result.get("unavailable") or []),
            "failed": download_result.get("failed") or [],
            "stopped": download_result.get("stopped", False),
            "error": download_result.get("error"),
        },
        "rebuild": rebuilt,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
