#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batch_folder as bf
import split_transcript as st


def test_natural_key():
    names = ["10.mp3", "2.mp3", "1b.mp3", "1a.mp3"]
    got = [Path(x).name for x in sorted(names, key=bf.natural_key)]
    assert got == ["1a.mp3", "1b.mp3", "2.mp3", "10.mp3"], got


def test_plan_batches():
    items = [{"duration_s": 300} for _ in range(5)]
    batches = bf.plan_batches(items, 12 * 60, 0)
    assert [len(x) for x in batches] == [2, 2, 1], [len(x) for x in batches]


def test_timeline():
    items = [
        {"index": 1, "title": "a", "source_file": "/a.m4a", "duration_s": 10},
        {"index": 2, "title": "b", "source_file": "/b.m4a", "duration_s": 20},
    ]
    m, cursor = bf.compute_timeline(items, marker_s=1.0, lead=0.2, gap=0.3, tail=0.5)
    assert m[0]["marker_start"] == 0.2
    assert m[0]["marker_end"] == 1.2
    assert m[0]["content_start"] == 1.5
    assert m[0]["content_end"] == 11.5
    assert m[1]["audio_start"] == 12.0
    assert m[1]["content_end"] == 33.5
    assert cursor == 34.0


def test_parse_paragraphs():
    text = "发言人 00:00\n\nhello\n\n发言人 00:10\n\nworld\n"
    blocks = st.parse_paragraphs(text)
    assert [b["start"] for b in blocks] == [0, 10], blocks
    assert blocks[1]["text"] == "world"


def test_assign_shared_block():
    mapping = [
        {"index": 1, "content_start": 0, "content_end": 10},
        {"index": 2, "content_start": 10, "content_end": 20},
    ]
    blocks = [
        {"time": "00:00", "start": 0, "text": "a"},
        {"time": "00:06", "start": 6, "text": "b"},
        {"time": "00:14", "start": 14, "text": "c"},
    ]
    st.assign_blocks(mapping, blocks, 20)
    assert len(mapping[0]["_blocks"]) == 2
    assert len(mapping[1]["_blocks"]) == 2
    assert mapping[0]["_blocks"][1]["shared"] is True
    assert mapping[1]["_blocks"][0]["shared"] is True


def test_strip_marker():
    assert st.strip_marker("哔啵，大家好", "哔啵") == "大家好"
    assert st.strip_marker("大家好", "哔啵") == "大家好"


def test_safe_name():
    assert st.safe_name({"index": 3, "source_file": "/x/a b:c.mp4"}).startswith("003_a_b_c")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all pass")
