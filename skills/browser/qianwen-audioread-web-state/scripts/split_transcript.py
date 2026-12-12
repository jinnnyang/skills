#!/usr/bin/env python3
"""Split a Qwen transcript back to the files that were merged by batch_folder.py.

Inputs:
  - mapping.json from batch_folder.py
  - 原文.md exported from Qwen (or any text with 发言人 HH:MM blocks)

Outputs:
  - one markdown file per source item under <out-dir>/
  - split-report.json with coverage and shared-paragraph flags
"""
import argparse
import json
import re
from pathlib import Path


def parse_time(t):
    p = [float(x) for x in str(t).strip().split(":")]
    if len(p) == 2:
        return p[0] * 60 + p[1]
    if len(p) == 3:
        return p[0] * 3600 + p[1] * 60 + p[2]
    raise ValueError("bad timestamp: %s" % t)


def load_mapping(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("items") or data.get("mapping") or []
    if not data:
        raise SystemExit("mapping is empty: %s" % path)
    return data


def parse_paragraphs(text):
    """Parse Qwen transcript blocks: 发言人 00:00 followed by text."""
    blocks = []
    pat = re.compile(r"发言人\s+(\d{1,3}:\d{2}(?::\d{2})?)\s*\n(.*?)(?=\n发言人\s+\d|\Z)", re.S)
    for m in pat.finditer(text):
        t = m.group(1)
        body = m.group(2).strip()
        if body:
            blocks.append({"time": t, "start": parse_time(t), "text": body})
    if not blocks:
        # Some exports use [00:00] or 00:00 without 发言人.
        pat2 = re.compile(r"(?:^|\n)\s*(?:\[)?(\d{1,3}:\d{2}(?::\d{2})?)(?:\])?\s*\n(.*?)(?=\n\s*(?:\[)?\d{1,3}:\d{2}|\Z)", re.S)
        for m in pat2.finditer(text):
            t = m.group(1)
            body = m.group(2).strip()
            if body:
                blocks.append({"time": t, "start": parse_time(t), "text": body})
    blocks.sort(key=lambda b: b["start"])
    return blocks


def strip_marker(text, marker):
    if not marker:
        return text
    return re.sub(r"^\s*" + re.escape(marker) + r"[\s，,。.、:：;；\-—]*", "", text, count=1).strip()


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def assign_blocks(mapping, blocks, total_s):
    """Assign transcript blocks to items by time overlap; nearest fallback."""
    for m in mapping:
        m["_blocks"] = []
    for b in blocks:
        b["end"] = None
    for i, b in enumerate(blocks):
        b["end"] = blocks[i + 1]["start"] if i + 1 < len(blocks) else total_s
        if b["end"] <= b["start"]:
            b["end"] = b["start"] + 0.1
    for b in blocks:
        hits = []
        for m in mapping:
            ov = overlap(b["start"], b["end"], float(m["content_start"]), float(m["content_end"]))
            if ov > 0:
                hits.append((ov, m))
        if hits:
            for ov, m in hits:
                m["_blocks"].append({"time": b["time"], "start": b["start"], "end": b["end"],
                                     "text": b["text"], "overlap_s": round(ov, 3),
                                     "shared": len(hits) > 1})
        else:
            mid = (b["start"] + b["end"]) / 2.0
            nearest = min(mapping, key=lambda m: abs((float(m["content_start"]) + float(m["content_end"])) / 2.0 - mid))
            nearest["_blocks"].append({"time": b["time"], "start": b["start"], "end": b["end"],
                                       "text": b["text"], "overlap_s": 0.0,
                                       "shared": False, "nearest": True})
    return mapping


def coverage_s(blocks, start=None, end=None):
    spans = []
    for b in blocks:
        b0, b1 = b["start"], b["end"]
        if start is not None:
            b0 = max(b0, start)
        if end is not None:
            b1 = min(b1, end)
        if b1 > b0:
            spans.append((b0, b1))
    if not spans:
        return 0.0
    spans.sort()
    total, cur0, cur1 = 0.0, spans[0][0], spans[0][1]
    for s, e in spans[1:]:
        if s > cur1:
            total += cur1 - cur0
            cur0, cur1 = s, e
        else:
            cur1 = max(cur1, e)
    total += cur1 - cur0
    return total


def safe_name(m):
    stem = Path(str(m.get("source_file") or m.get("title") or "item")).stem
    stem = re.sub(r"[\\/:*?\"<>|\s]+", "_", stem).strip("_")[:80] or "item"
    return "%03d_%s.md" % (int(m["index"]), stem)


def main():
    ap = argparse.ArgumentParser(description="Split a Qwen transcript by batch mapping.")
    ap.add_argument("--mapping", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--marker", default=None)
    args = ap.parse_args()

    mapping = load_mapping(args.mapping)
    marker = args.marker if args.marker is not None else (mapping[0].get("marker") or "")
    total_s = max(float(m.get("audio_end") or m.get("content_end") or 0) for m in mapping)
    text = Path(args.transcript).read_text(encoding="utf-8")
    blocks = parse_paragraphs(text)
    if not blocks:
        blocks = [{"time": "00:00", "start": 0.0, "end": total_s, "text": text.strip()}]
    assign_blocks(mapping, blocks, total_s)

    out = Path(args.out_dir).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    report = {"transcript": str(Path(args.transcript).resolve()), "mapping": str(Path(args.mapping).resolve()),
              "marker": marker, "total_s": round(total_s, 3), "block_count": len(blocks), "items": []}
    marker_hits = 0
    for m in mapping:
        raw = m.get("_blocks", [])
        clean = []
        for b in raw:
            t = strip_marker(b["text"], marker)
            if marker and t != b["text"]:
                marker_hits += 1
            clean.append(dict(b, text=t))
        cov = coverage_s(clean, float(m["content_start"]), float(m["content_end"]))
        entry = {
            "index": m["index"], "title": m.get("title", ""), "source_file": m.get("source_file", ""),
            "content_start": m.get("content_start"), "content_end": m.get("content_end"),
            "duration_s": m.get("duration_s"), "block_count": len(clean),
            "coverage_s": round(cov, 2),
            "coverage_ratio": round(cov / float(m.get("duration_s") or 1), 3),
            "shared_blocks": sum(1 for b in clean if b.get("shared")),
            "nearest_blocks": sum(1 for b in clean if b.get("nearest")),
        }
        report["items"].append(entry)
        lines = ["# %03d %s" % (int(m["index"]), m.get("title", "")), "",
                 "- 源文件：`%s`" % m.get("source_file", ""),
                 "- 长音频区间：%.2f–%.2f 分钟" % (float(m["content_start"]) / 60.0, float(m["content_end"]) / 60.0),
                 "- 覆盖：%.1f 秒 / %.1f 秒（%.0f%%）" % (cov, float(m.get("duration_s") or 0), 100.0 * entry["coverage_ratio"]),
                 "- 原文段落：%d" % len(clean), "", "## 原文", ""]
        for b in clean:
            flag = "（跨段）" if b.get("shared") else ("（就近）" if b.get("nearest") else "")
            lines += ["**%s%s**" % (b["time"], flag), "", b["text"], ""]
        (out / safe_name(m)).write_text("\n".join(lines), encoding="utf-8")

    report["marker_hits"] = marker_hits
    report["uncovered"] = [x["index"] for x in report["items"] if x["block_count"] == 0]
    report["low_coverage"] = [x["index"] for x in report["items"] if x["coverage_ratio"] < 0.5]
    (out / "split-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ["# 拆分报告", "",
          "- 原段落：%d" % len(blocks),
          "- 标记命中：%d" % marker_hits,
          "- 未覆盖：%s" % (report["uncovered"] or "无"),
          "- 低覆盖（<50%%）：%s" % (report["low_coverage"] or "无"), "",
          "| # | 文件 | 段落 | 覆盖 |", "|---|---|---|---|"]
    for x in report["items"]:
        md.append("| %03d | %s | %d | %.0f%% |" % (x["index"], str(x["title"])[:32], x["block_count"], 100 * x["coverage_ratio"]))
    (out / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ["block_count", "marker_hits", "uncovered", "low_coverage"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
