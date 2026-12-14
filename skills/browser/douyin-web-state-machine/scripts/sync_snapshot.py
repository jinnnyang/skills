#!/usr/bin/env python3
"""Diff a fresh favorites report against the stored folder snapshot.

The fresh report is the JSON produced by collectFolderReport() (or a
folder-snapshot.json). By default this only prints the delta; pass
--apply to back up and replace metadata/folder-snapshot.json.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path


def load_items(path: Path) -> tuple[dict | list, list[dict]]:
    data = json.loads(path.read_text())
    items = data.get("items") if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise SystemExit(f"{path}: no items list")
    return data, items


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True, help="archive root, e.g. data/抖音收藏_怎么装修")
    ap.add_argument("--report", required=True, help="fresh report JSON")
    ap.add_argument("--apply", action="store_true", help="back up and replace folder-snapshot.json")
    args = ap.parse_args()

    root = Path(args.root).expanduser()
    snap_path = root / "metadata" / "folder-snapshot.json"
    _, old_items = load_items(snap_path)
    new_data, new_items = load_items(Path(args.report).expanduser())

    old_ids = {item["id"] for item in old_items}
    new_ids = {item["id"] for item in new_items}
    added = [item for item in new_items if item["id"] not in old_ids]
    removed = [item for item in old_items if item["id"] not in new_ids]

    def count(items, kind):
        return sum(1 for item in items if item.get("type") == kind)

    result = {
        "added": len(added),
        "removed": len(removed),
        "addedByType": {"video": count(added, "video"), "note": count(added, "note")},
        "removedByType": {"video": count(removed, "video"), "note": count(removed, "note")},
        "addedIds": [item["id"] for item in added],
        "removedIds": [item["id"] for item in removed],
        "declared": (new_data.get("reconciliation") or {}).get("declared_total")
        if isinstance(new_data, dict) else None,
        "collected": len(new_ids),
    }

    if args.apply:
        backup = root / "metadata" / f"folder-snapshot.prev-{time.strftime('%Y%m%d-%H%M%S')}.json"
        shutil.copy2(snap_path, backup)
        snap_path.write_text(json.dumps(new_data, ensure_ascii=False, indent=1) + "\n")
        result["backup"] = str(backup)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
