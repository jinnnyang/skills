"""Vision OCR wrapper (bin/ocr, built from scripts/ocr.swift)."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OCR = ROOT / "bin" / "ocr"


def recognize(png):
    p = subprocess.run([str(OCR), str(png)], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "ocr failed")
    return json.loads(p.stdout)


def texts(entries):
    return [e["text"] for e in entries]
