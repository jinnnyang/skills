#!/usr/bin/env python3
"""Batch upload audio/video files to Qianwen Audioread and export each 原文.md.

The browser automation lives in batch_upload_export.js and runs through ego-browser.
This wrapper validates a manifest, writes a spec file, and passes it through the
QWEN_BATCH_SPEC environment variable.

Important UI limit: the audioread page only lists the latest 10 records. Keep
--chunk-size <= 10 (default 10) so every record uploaded by this run stays visible
for export. Export success is detected by a new/updated file in ~/Downloads, not
by the transient 导出成功 toast.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def parse_items(args: argparse.Namespace) -> list[dict[str, str]]:
    raw: list[dict[str, str]] = []
    if args.manifest:
        data = json.loads(Path(args.manifest).expanduser().read_text())
        if isinstance(data, dict):
            raw = list(data.get("items") or [])
        elif isinstance(data, list):
            raw = data
        else:
            raise SystemExit("manifest must be a JSON list or an object with items[]")
    for spec in args.item or []:
        if "=" not in spec:
            raise SystemExit(f"--item must be TITLE=FILE, got: {spec}")
        title, file = spec.split("=", 1)
        raw.append({"title": title.strip(), "file": file.strip()})
    if not raw:
        raise SystemExit("provide --manifest or at least one --item TITLE=FILE")
    items: list[dict[str, str]] = []
    seen: set[str] = set()
    for entry in raw:
        title = str(entry.get("title") or "").strip()
        file = str(entry.get("file") or "").strip()
        if not title or not file:
            raise SystemExit(f"item needs title and file: {entry!r}")
        if "/" in title or "\\" in title or "\x00" in title:
            raise SystemExit(f"title must be a safe filename stem: {title!r}")
        if title in seen:
            raise SystemExit(f"duplicate title in manifest: {title}")
        seen.add(title)
        path = Path(file).expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"file not found: {path}")
        items.append({"title": title, "file": str(path)})
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", help="JSON list of {title,file} or {items:[...]}")
    parser.add_argument("--item", action="append", metavar="TITLE=FILE", help="one item; repeatable")
    parser.add_argument("--out-dir", required=True, help="output root; writes <out>/<title>/原文.md and qwen-batch-report.json")
    parser.add_argument("--chunk-size", type=int, default=10, help="upload batch size (1-10; UI only lists latest 10 records)")
    parser.add_argument("--upload-timeout-sec", type=int, default=1800)
    parser.add_argument("--export-ready-timeout-sec", type=int, default=1200)
    parser.add_argument("--export-timeout-sec", type=int, default=120)
    parser.add_argument("--dry-run", action="store_true", help="validate and print the prepared spec without opening the browser")
    args = parser.parse_args()

    if not 1 <= args.chunk_size <= 10:
        raise SystemExit("--chunk-size must be between 1 and 10 (Qianwen UI lists only the latest 10 records)")
    items = parse_items(args)
    out_dir = Path(args.out_dir).expanduser().resolve()
    spec = {
        "items": items,
        "outDir": str(out_dir),
        "chunkSize": args.chunk_size,
        "uploadTimeoutSec": args.upload_timeout_sec,
        "exportReadyTimeoutSec": args.export_ready_timeout_sec,
        "exportTimeoutSec": args.export_timeout_sec,
    }
    if args.dry_run:
        print(json.dumps(spec, ensure_ascii=False, indent=2))
        return 0

    script = Path(__file__).with_name("batch_upload_export.js")
    if not script.is_file():
        raise SystemExit(f"missing browser script: {script}")
    template = script.read_text()
    injected = "globalThis.__QWEN_BATCH_SPEC__ = " + json.dumps(spec, ensure_ascii=False) + ";\n" + template
    proc = subprocess.run(["ego-browser", "nodejs"], input=injected, text=True)
    report = out_dir / "qwen-batch-report.json"
    if report.is_file():
        data = json.loads(report.read_text())
        done = sum(1 for r in data.get("results", []) if r.get("status") in ("done", "skipped"))
        total = len(data.get("results", []))
        print(f"batch report: {done}/{total} exported/skipped -> {report}")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
