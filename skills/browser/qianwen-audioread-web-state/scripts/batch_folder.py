#!/usr/bin/env python3
"""Merge a folder of audio/video files into one or more long Qwen inputs.

Each segment is: short silence -> spoken nonce marker -> silence -> source audio -> silence.
The same marker prefixes every segment. Exact boundaries live in mapping.json; the
marker is for human/ASR readability, not the source of truth.

Example:
    python3 batch_folder.py ~/recordings --out-dir /tmp/qwen-batch
    python3 batch_folder.py ~/recordings --out-dir /tmp/qwen-batch --max-minutes 60
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma", ".aiff", ".aif"}
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".flv", ".ts", ".mts", ".m2ts"}
SUPPORTED = AUDIO_EXT | VIDEO_EXT


def run(cmd, check=True):
    p = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError("command failed: " + " ".join(str(x) for x in cmd) + "\n" + (p.stderr or "")[-1600:])
    return p


def find_ffmpeg(explicit=None):
    if explicit:
        return str(Path(explicit).expanduser())
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise SystemExit("ffmpeg not found. Install ffmpeg, pip install imageio-ffmpeg, or pass --ffmpeg /path/to/ffmpeg")


def duration_s(path, ffmpeg):
    p = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr or "")
    if not m:
        raise RuntimeError("cannot read duration: %s\n%s" % (path, (p.stderr or "")[-800:]))
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def natural_key(path):
    name = Path(path).name.lower()
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def collect_files(root, recursive=False):
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit("not a directory: %s" % root)
    it = root.rglob("*") if recursive else root.iterdir()
    files = []
    for p in it:
        if not p.is_file():
            continue
        if p.name.startswith(".") or p.name.startswith("._"):
            continue
        if p.suffix.lower() not in SUPPORTED:
            continue
        files.append(p)
    files.sort(key=natural_key)
    if not files:
        raise SystemExit("no supported audio/video files in %s" % root)
    return files


def aac(src, dst, ffmpeg, bitrate, rate):
    run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", src,
         "-vn", "-ac", "1", "-ar", str(rate), "-c:a", "aac", "-b:a", bitrate, dst])


def silence(dst, seconds, ffmpeg, bitrate, rate):
    run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "anullsrc=r=%d:cl=mono" % rate, "-t", str(seconds),
         "-c:a", "aac", "-b:a", bitrate, dst])


def make_marker(out_dir, text, voice, say_rate, ffmpeg, bitrate, rate):
    say = shutil.which("say")
    if not say:
        raise SystemExit("macOS `say` not found; pass a pre-recorded marker or run on macOS")
    aiff = out_dir / "marker.aiff"
    m4a = out_dir / "marker.m4a"
    run([say, "-v", voice, "-r", str(say_rate), "-o", aiff, text])
    aac(aiff, m4a, ffmpeg, bitrate, rate)
    return m4a, duration_s(m4a, ffmpeg)


def build_items(files, ffmpeg, manifest=None, root=None):
    """Build ordered items from files or from a manifest with full titles."""
    if manifest:
        data = json.loads(Path(manifest).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("items") or []
        if not data:
            raise SystemExit("manifest is empty: %s" % manifest)
        items = []
        for i, raw in enumerate(data, 1):
            f = Path(raw["file"]).expanduser()
            if not f.is_absolute():
                f = Path(root or ".") / f
            if not f.is_file():
                raise SystemExit("manifest file missing: %s" % f)
            if f.suffix.lower() not in SUPPORTED:
                raise SystemExit("manifest file is not supported: %s" % f)
            items.append({
                "index": i,
                "title": raw.get("title") or f.stem,
                "aweme_id": raw.get("aweme_id", ""),
                "source_file": str(f.resolve()),
                "duration_s": round(duration_s(f, ffmpeg), 3),
            })
        return items
    items = []
    for i, p in enumerate(files, 1):
        items.append({
            "index": i,
            "title": p.stem,
            "aweme_id": "",
            "source_file": str(p),
            "duration_s": round(duration_s(p, ffmpeg), 3),
        })
    return items


def plan_batches(items, max_seconds, overhead_s):
    batches, cur, est = [], [], 0.0
    for item in items:
        cost = item["duration_s"] + overhead_s
        if cur and est + cost > max_seconds:
            batches.append(cur)
            cur, est = [], 0.0
        cur.append(item)
        est += cost
    if cur:
        batches.append(cur)
    return batches


def compute_timeline(items, marker_s, lead, gap, tail):
    mapping = []
    cursor = 0.0
    for item in items:
        content_s = float(item["duration_s"])
        segment_start = cursor
        marker_start = segment_start + lead
        marker_end = marker_start + marker_s
        content_start = marker_end + gap
        content_end = content_start + content_s
        cursor = content_end + tail
        mapping.append({
            "index": item["index"],
            "title": item["title"],
            "aweme_id": item.get("aweme_id", ""),
            "source_file": item["source_file"],
            "duration_s": round(content_s, 3),
            "audio_start": round(segment_start, 3),
            "audio_end": round(cursor, 3),
            "marker_start": round(marker_start, 3),
            "marker_end": round(marker_end, 3),
            "content_start": round(content_start, 3),
            "content_end": round(content_end, 3),
        })
    return mapping, cursor


def concat(parts, dst, ffmpeg, bitrate, rate):
    list_file = dst.with_suffix(".concat.txt")
    list_file.write_text("\n".join("file '" + str(p).replace("'", "'\\''") + "'" for p in parts) + "\n", encoding="utf-8")
    p = subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(dst)],
                       capture_output=True, text=True)
    if p.returncode != 0:
        run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
             "-f", "concat", "-safe", "0", "-i", str(list_file),
             "-ac", "1", "-ar", str(rate), "-c:a", "aac", "-b:a", bitrate, str(dst)])
    return dst


def build_batch(batch_items, batch_id, out_dir, marker_m4a, marker_s, args, ffmpeg):
    seg = out_dir / (batch_id + "-segments")
    seg.mkdir(parents=True, exist_ok=True)
    sil_lead = seg / "sil_lead.m4a"
    sil_gap = seg / "sil_gap.m4a"
    sil_tail = seg / "sil_tail.m4a"
    silence(sil_lead, args.lead, ffmpeg, args.bitrate, args.sample_rate)
    silence(sil_gap, args.gap, ffmpeg, args.bitrate, args.sample_rate)
    silence(sil_tail, args.tail, ffmpeg, args.bitrate, args.sample_rate)

    parts = []
    for item in batch_items:
        content = seg / ("%03d_content.m4a" % item["index"])
        aac(item["source_file"], content, ffmpeg, args.bitrate, args.sample_rate)
        parts += [sil_lead, marker_m4a, sil_gap, content, sil_tail]

    mapping, cursor = compute_timeline(batch_items, marker_s, args.lead, args.gap, args.tail)
    final = out_dir / (batch_id + ".m4a")
    concat(parts, final, ffmpeg, args.bitrate, args.sample_rate)
    total = duration_s(final, ffmpeg)
    for m in mapping:
        m["batch"] = batch_id
        m["marker"] = args.marker
    return final, mapping, total, cursor


def main():
    ap = argparse.ArgumentParser(description="Merge a folder of recordings into long Qwen batches.")
    ap.add_argument("input_dir")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--recursive", action="store_true")
    ap.add_argument("--manifest", default=None, help="optional JSON list of {file,title,aweme_id}; preserves full titles")
    ap.add_argument("--batch-name", default=None, help="base name for output; one batch uses it exactly")
    ap.add_argument("--max-minutes", type=float, default=60.0)
    ap.add_argument("--min-minutes", type=float, default=40.0)
    ap.add_argument("--marker", default="哔啵", help="spoken nonce marker; default 哔啵")
    ap.add_argument("--voice", default="Tingting")
    ap.add_argument("--say-rate", type=int, default=190)
    ap.add_argument("--ffmpeg", default=None)
    ap.add_argument("--bitrate", default="48k")
    ap.add_argument("--sample-rate", type=int, default=16000)
    ap.add_argument("--lead", type=float, default=0.20)
    ap.add_argument("--gap", type=float, default=0.30)
    ap.add_argument("--tail", type=float, default=0.50)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    ffmpeg = find_ffmpeg(args.ffmpeg)
    root = Path(args.input_dir).expanduser().resolve()
    out = Path(args.out_dir).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)

    if args.manifest:
        files = []
        items = build_items(files, ffmpeg, manifest=args.manifest, root=root)
    else:
        files = collect_files(root, recursive=args.recursive)
        items = build_items(files, ffmpeg)

    # Marker is generated once; its measured duration is used for planning.
    if args.dry_run:
        marker_s = 0.8
        marker_m4a = None
    else:
        marker_m4a, marker_s = make_marker(out, args.marker, args.voice, args.say_rate, ffmpeg, args.bitrate, args.sample_rate)

    overhead = args.lead + marker_s + args.gap + args.tail
    batches = plan_batches(items, args.max_minutes * 60.0, overhead)
    warnings = []
    if items and sum(x["duration_s"] for x in items) < args.min_minutes * 60.0:
        warnings.append("total content is below %.1f minutes; one short batch is still allowed" % args.min_minutes)

    summary = {
        "input_dir": str(root),
        "out_dir": str(out),
        "marker": args.marker,
        "marker_s": round(marker_s, 3),
        "max_minutes": args.max_minutes,
        "min_minutes": args.min_minutes,
        "file_count": len(items),
        "content_minutes": round(sum(x["duration_s"] for x in items) / 60.0, 2),
        "planned_batches": len(batches),
        "warnings": warnings,
        "batches": [],
    }
    if args.dry_run:
        for bi, batch in enumerate(batches, 1):
            est = sum(x["duration_s"] + overhead for x in batch)
            dry_id = (args.batch_name if len(batches) == 1 else "%s-%02d" % (args.batch_name, bi)) if args.batch_name else "batch-%02d" % bi
            summary["batches"].append({
                "batch": dry_id,
                "items": len(batch),
                "estimated_minutes": round(est / 60.0, 2),
                "first": batch[0]["title"],
                "last": batch[-1]["title"],
            })
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return

    for bi, batch in enumerate(batches, 1):
        if args.batch_name:
            batch_id = args.batch_name if len(batches) == 1 else "%s-%02d" % (args.batch_name, bi)
        else:
            batch_id = "batch-%02d" % bi
        final, mapping, total, cursor = build_batch(batch, batch_id, out, marker_m4a, marker_s, args, ffmpeg)
        bdir = out / batch_id
        bdir.mkdir(exist_ok=True)
        # Keep a self-describing copy next to the audio.
        audio = bdir / final.name
        shutil.move(str(final), str(audio))
        for m in mapping:
            m["audio"] = str(audio)
        mapping_path = bdir / "mapping.json"
        mapping_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
        with (bdir / "mapping.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(mapping[0].keys()))
            w.writeheader(); w.writerows(mapping)
        manifest = {
            "batch": batch_id,
            "source_dir": str(root),
            "marker": args.marker,
            "marker_s": round(marker_s, 3),
            "audio": str(audio),
            "total_s": round(total, 3),
            "total_minutes": round(total / 60.0, 2),
            "mapping_last_end": round(cursor, 3),
            "items": mapping,
            "warnings": warnings if bi == 1 else [],
        }
        (bdir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        lines = ["# %s" % batch_id, "",
                 "- 源目录：`%s`" % root,
                 "- 音频：`%s`" % audio,
                 "- 段数：%d" % len(mapping),
                 "- 总时长：%.1f 分钟" % (total / 60.0),
                 "- 标记：`%s`（%.2f 秒/段）" % (args.marker, marker_s),
                 "- 精确边界：`mapping.json` / `mapping.csv`", ""]
        for m in mapping:
            lines.append("- %03d. %s  %.2f–%.2f 分钟  `%s`" % (
                m["index"], m["title"], m["content_start"] / 60.0, m["content_end"] / 60.0, m["source_file"]))
        (bdir / "batch.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        if total / 60.0 > args.max_minutes + 0.5:
            warnings.append("%s is %.1f minutes, above max %.1f" % (batch_id, total / 60.0, args.max_minutes))
        summary["batches"].append({
            "batch": batch_id,
            "items": len(mapping),
            "minutes": round(total / 60.0, 2),
            "audio": str(audio),
            "mapping": str(mapping_path),
            "mb": round(audio.stat().st_size / 1e6, 2),
        })

    (out / "batches.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
