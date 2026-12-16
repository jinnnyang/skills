"""Smoke tests for the workflow. Run: python3 test_workflow.py"""

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
import douyin_to_wiki as w


def test_source_parsing():
    assert w.parse_source("favorites:怎么装修") == ("favorites", "怎么装修")
    assert w.parse_source("creator:https://www.douyin.com/user/MS4w") == (
        "creator", "https://www.douyin.com/user/MS4w")
    try:
        w.parse_source("nope")
        assert False
    except SystemExit:
        pass


def test_slugify():
    assert w.slugify("钟灏论道") == "钟灏论道"
    assert w.slugify("a/b c") == "a_b_c"


def test_manifest_phases_and_diff():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        snapshot = {
            "source": {"kind": "creator", "name": "x"},
            "collected_at": "2026-01-01T00:00:00",
            "items": [
                {"id": "1", "type": "video", "url": "u1", "desc": "a"},
                {"id": "2", "type": "note", "url": "u2", "desc": "b"},
            ],
        }
        (root / "metadata").mkdir()
        (root / "metadata" / "source-snapshot.json").write_text(json.dumps(snapshot))
        m = w.build_manifest(root, snapshot)
        assert sorted(m["added"]) == ["1", "2"]
        assert m["items"]["1"]["phase"] == "LISTED"

        (root / "media" / "1").mkdir(parents=True)
        (root / "media" / "1" / "video.mp4").write_bytes(b"x")
        (root / "notes" / "2").mkdir(parents=True)
        (root / "notes" / "2" / "note.json").write_text("{}")
        m2 = w.build_manifest(root, snapshot)
        assert m2["items"]["1"]["phase"] == "MEDIA"
        assert m2["items"]["2"]["phase"] == "TEXT"
        assert m2["added"] == m["added"]  # same snapshot keeps the run's diff


def test_batched_ids():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        ok = root / "transcribe" / "batch-ok"
        ok.mkdir(parents=True)
        (ok / "manifest.json").write_text(json.dumps([{"aweme_id": "1"}]))
        (ok / "batches.json").write_text("{}")
        failed = root / "transcribe" / "batch-failed"
        failed.mkdir()
        (failed / "manifest.json").write_text(json.dumps([{"aweme_id": "2"}]))
        assert w.batched_ids(root) == {"1"}


def test_dedupe_items():
    items = [{"id": "1"}, {"id": "2"}, {"id": "1"}, {"id": ""}]
    assert [x["id"] for x in w.dedupe_items(items)] == ["1", "2"]


def test_wiki_import_skips_identical_and_updates_changed():
    import contextlib
    import io
    import subprocess
    import types

    with tempfile.TemporaryDirectory() as d:
        wiki = Path(d) / "wiki"
        proj = wiki / "data" / "wiki" / "p"
        (proj / "raw" / "sources" / "sub").mkdir(parents=True)
        root = Path(d) / "root"
        root.mkdir()
        transcript = Path(d) / "tr.md"
        transcript.write_text("转写正文\n")
        (root / "manifest.json").write_text(json.dumps({
            "items": {
                "1": {"id": "1", "type": "video", "url": "u", "desc": "d", "phase": "MEDIA",
                      "transcript": str(transcript)},
                "2": {"id": "2", "type": "video", "url": "u2", "desc": "d2", "phase": "MEDIA"},
            }
        }))
        (root / "source.json").write_text(json.dumps({"name": "n", "kind": "creator"}))
        old_root, old_run = w.WIKI_ROOT, w.run
        w.WIKI_ROOT = wiki
        w.run = lambda *a, **k: subprocess.CompletedProcess(a, 0, "", "")
        try:
            ns = types.SimpleNamespace(action="import", root=str(root), project="p", subdir="sub",
                                       transcribed_only=True)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                w.cmd_wiki(ns)
            assert json.loads(buf.getvalue())["written"] == 1
            assert "## 转写" in (proj / "raw" / "sources" / "sub" / "video-1.md").read_text()
            assert not (proj / "raw" / "sources" / "sub" / "video-2.md").exists()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                w.cmd_wiki(ns)
            second = json.loads(buf.getvalue())
            assert second["written"] == 0 and second["skipped_identical"] == 1
            manifest = json.loads((root / "manifest.json").read_text())
            manifest["items"]["1"]["phase"] = "QUEUED"
            (root / "manifest.json").write_text(json.dumps(manifest))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                w.cmd_wiki(ns)
            assert json.loads(buf.getvalue())["skipped_identical"] == 1
            assert json.loads((root / "manifest.json").read_text())["items"]["1"]["phase"] == "QUEUED"
            target = proj / "raw" / "sources" / "sub" / "video-1.md"
            target.write_text(target.read_text() + "\nstale\n")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                w.cmd_wiki(ns)
            third = json.loads(buf.getvalue())
            assert third["updated"] == 1 and "stale" not in target.read_text()
        finally:
            w.WIKI_ROOT, w.run = old_root, old_run


def test_wiki_import_skips_raw_in_other_subdir():
    import contextlib
    import io
    import subprocess
    import types

    with tempfile.TemporaryDirectory() as d:
        wiki = Path(d) / "wiki"
        proj = wiki / "data" / "wiki" / "p"
        other = proj / "raw" / "sources" / "other"
        other.mkdir(parents=True)
        (other / "video-9.md").write_text("# elsewhere\n")
        root = Path(d) / "root"
        root.mkdir()
        (root / "manifest.json").write_text(json.dumps({
            "items": {"9": {"id": "9", "type": "video", "url": "u", "desc": "d", "phase": "MEDIA"}}
        }))
        (root / "source.json").write_text(json.dumps({"name": "n", "kind": "creator"}))
        old_root, old_run = w.WIKI_ROOT, w.run
        w.WIKI_ROOT = wiki
        w.run = lambda *a, **k: subprocess.CompletedProcess(a, 0, "", "")
        try:
            ns = types.SimpleNamespace(action="import", root=str(root), project="p", subdir="sub")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                w.cmd_wiki(ns)
            result = json.loads(buf.getvalue())
            assert result["skipped_elsewhere"] == 1
            assert not (proj / "raw" / "sources" / "sub" / "video-9.md").exists()
        finally:
            w.WIKI_ROOT, w.run = old_root, old_run


def test_manifest_sees_existing_wiki_raw():
    with tempfile.TemporaryDirectory() as d:
        wiki = Path(d) / "wiki"
        raw = wiki / "data" / "wiki" / "p" / "raw" / "sources" / "a"
        raw.mkdir(parents=True)
        (raw / "video-1.md").write_text("# v\n")
        root = Path(d) / "root"
        (root / "metadata").mkdir(parents=True)
        snapshot = {
            "source": {"kind": "creator", "name": "x"},
            "collected_at": "2026-01-01T00:00:00",
            "items": [{"id": "1", "type": "video", "url": "u", "desc": "a"}],
        }
        old_root = w.WIKI_ROOT
        w.WIKI_ROOT = wiki
        try:
            m = w.build_manifest(root, snapshot)
            assert m["items"]["1"]["phase"] == "RAW"
            m["items"]["1"]["phase"] = "QUEUED"
            (root / "manifest.json").write_text(json.dumps(m))
            m2 = w.build_manifest(root, snapshot)
            assert m2["items"]["1"]["phase"] == "QUEUED"
        finally:
            w.WIKI_ROOT = old_root


def test_transcript_match_uses_mapping_index():
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)
        (out / "018_761145.md").write_text("x")
        assert w.transcript_match({"index": 18, "aweme_id": "761145"}, 1, out).name == "018_761145.md"
        assert w.transcript_match({"aweme_id": "761145"}, 2, out) is None


def test_needs_transcription_uses_transcript_not_phase():
    assert w.needs_transcription({"type": "video", "phase": "QUEUED"})
    assert w.needs_transcription({"type": "video", "phase": "RAW"})
    assert w.needs_transcription({"type": "video", "phase": "MEDIA"})
    assert not w.needs_transcription({"type": "video", "phase": "RAW", "transcript": "/x.md"})
    assert not w.needs_transcription({"type": "video", "phase": "TEXT"})
    assert not w.needs_transcription({"type": "note", "phase": "RAW"})


def test_transcript_files_complete():
    with tempfile.TemporaryDirectory() as d:
        batch = Path(d) / "batch-01"
        batch.mkdir()
        mapping = batch / "mapping.json"
        mapping.write_text(json.dumps([{"index": 1, "aweme_id": "1"}]))
        assert not w.transcript_files_complete(batch, mapping)
        out = batch / "transcripts"
        out.mkdir()
        (out / "001_x.md").write_text("body")
        assert w.transcript_files_complete(batch, mapping)
        assert not w.transcript_files_complete(batch, batch / "missing.json")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
