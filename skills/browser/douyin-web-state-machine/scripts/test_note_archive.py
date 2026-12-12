"""Tests for note_archive. Run: python3 scripts/test_note_archive.py"""

import csv
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
import note_archive as n


def test_note_link_name():
    assert n.note_link_name('a/b:c?"d', "123") == "abcd_123.md"
    assert n.note_link_name("", "123") == "note_123.md"
    name = n.note_link_name("厨" * 200, "123")
    assert name.endswith("_123.md")
    assert len(name.encode("utf-8")) <= 240


def test_build_index_and_files():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        note_dir = root / "notes" / "n1"
        (note_dir / "images").mkdir(parents=True)
        (note_dir / "note.md").write_text("# 标题\n", encoding="utf-8")
        (note_dir / "images" / "001.jpg").write_bytes(b"jpg")
        full = {
            "aweme_id": "n1", "type": "note", "title": "图文一", "desc": "正文",
            "author": {"nickname": "作者", "unique_id": "u"},
            "stats": {"digg_count": 1}, "image_count": 1, "downloaded_count": 1,
            "bytes": 3, "status": "complete", "url": "https://www.douyin.com/note/n1",
            "images": [{"index": 1, "file": "images/001.jpg"}],
        }
        (note_dir / "note.json").write_text(json.dumps(full, ensure_ascii=False), encoding="utf-8")
        inventory = [{"aweme_id": "n1", "title": "旧标题", "desc": "旧"},
                     {"aweme_id": "n2", "title": "未处理", "desc": "未处理"}]
        rows = n.build_index(root, inventory)
        assert len(rows) == 2
        by_id = {row["aweme_id"]: row for row in rows}
        assert by_id["n1"]["status"] == "complete"
        assert by_id["n1"]["image_count"] == 1
        assert by_id["n1"]["note_dir"] == "notes/n1"
        assert by_id["n2"]["status"] == "note_skipped"

        n.write_index(root, rows)
        with (root / "metadata" / "notes.csv").open(encoding="utf-8-sig") as f:
            csv_rows = list(csv.DictReader(f))
        assert len(csv_rows) == 2
        assert set(csv_rows[0]) == set(n.NOTE_INDEX_COLUMNS)

        links = n.write_links(root, rows)
        assert links["created"] == 1
        link = root / "notes" / "by-title" / "图文一_n1.md"
        assert link.is_symlink() and link.resolve() == (note_dir / "note.md").resolve()

        report = n.write_report(root, rows)
        text = report.read_text(encoding="utf-8")
        assert "笔记：2 条" in text and "complete=1" in text
        n.write_notes_readme(root)
        assert (root / "notes" / "README.md").exists()


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
