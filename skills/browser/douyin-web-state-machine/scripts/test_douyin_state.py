"""Regression tests for douyin_state. Run: python3 scripts/test_douyin_state.py"""

import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import douyin_state as d
import archive as a
import tempfile
from pathlib import Path

FIXTURES = os.path.join(os.path.dirname(__file__), "..", "fixtures")


def load(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as f:
        return json.load(f)


EXPECTED = {
    "home_probe.json": "S1_HOME_OK",
    "video_probe.json": "S5_VIDEO_PAGE_OK",
    "video_loading_probe.json": "S4_VIDEO_LOADING",
    "search_probe.json": "S2_SEARCH_OK",
    "search_empty_probe.json": "S3_SEARCH_EMPTY",
    "modal_probe.json": "S6_VIDEO_MODAL_OK",
    "comments_probe.json": "S7_COMMENTS_OPEN",
    "folder_probe.json": "S11_FAVORITES_FOLDERS",
    "folder_open_probe.json": "S13_FOLDER_OPEN",
    "favorites_videos_probe.json": "S12_FAVORITES_VIDEOS",
    "login_probe.json": "S0_LOGIN_REQUIRED",
    "rate_probe.json": "S8_RATE_LIMITED",
    "captcha_probe.json": "S9_CAPTCHA",
    "unavailable_probe.json": "S10_VIDEO_UNAVAILABLE",
    "unknown_probe.json": "S_UNKNOWN",
}


def test_fixtures():
    for name, expected in EXPECTED.items():
        r = d.classify(load(name))
        assert r.state == expected, (name, r.state, r.signals)


def test_note_states():
    p = load("video_probe.json")
    p["url"] = "https://www.douyin.com/note/7709465917747531625"
    assert d.classify(p).state == "S15_NOTE_DETAIL_OK"
    p["body_text"] = "作品已删除"
    assert d.classify(p).state == "S16_NOTE_UNAVAILABLE"


def test_captcha_overrides_video():
    p = load("video_probe.json")
    p["captcha"] = {"container": True, "dialog_text": "请完成下列验证后继续"}
    assert d.classify(p).state == "S9_CAPTCHA"


def test_rmc_iframe_alone_is_not_captcha():
    p = load("video_probe.json")
    p["captcha"] = {"container": False, "dialog_text": "", "iframes": ["https://lf-rc1.yhgfb-cn-static.com/obj/rc-verifycenter/rmc-nocaptcha/1.0.0.54/index.html"]}
    assert d.classify(p).state == "S5_VIDEO_PAGE_OK"


def test_rate_limit_without_page_text_is_ignored():
    p = load("search_probe.json")
    p["body_text"] += "\n访问频繁"  # a card title, not a page notice
    assert d.classify(p).state == "S2_SEARCH_OK"
    p["notice_text"] = "访问频繁，请稍后再试"
    assert d.classify(p).state == "S8_RATE_LIMITED"


def test_login_precedence():
    p = load("search_probe.json")
    p["has_user_login"] = False
    assert d.classify(p).state == "S0_LOGIN_REQUIRED"


def test_login_labels_only_are_medium():
    p = load("unknown_probe.json")
    p["buttons"] = ["登录", "注册"]
    r = d.classify(p)
    assert r.state == "S0_LOGIN_REQUIRED" and r.confidence == "medium", r


def test_loading_does_not_become_unavailable():
    p = load("video_loading_probe.json")
    p["body_text"] = "视频数据加载中"
    assert d.classify(p).state == "S4_VIDEO_LOADING"


def test_search_body_tabs_fallback():
    p = load("search_probe.json")
    p["search_tabs"] = []
    assert d.classify(p).state == "S2_SEARCH_OK"


def test_api_context_rule():
    assert d.api_context_ok("https://www.douyin.com/video/7555931058954800442")
    assert not d.api_context_ok("https://www.douyin.com/search/%E7%BC%96%E7%A8%8B?modal_id=7555931058954800442")
    assert not d.api_context_ok("https://www.douyin.com/user/self?showTab=favorite_collection")


def test_parse_aweme_id():
    assert d.parse_aweme_id("https://www.douyin.com/video/7555931058954800442") == "7555931058954800442"
    assert d.parse_aweme_id("https://www.douyin.com/user/x?modal_id=7555931058954800442") == "7555931058954800442"
    assert d.parse_aweme_id("https://www.douyin.com/note/7709465917747531625") == "7709465917747531625"
    assert d.parse_aweme_id("https://www.douyin.com/share/forward/6868098872082697487/?region=CN") == "6868098872082697487"
    assert d.parse_aweme_id("https://www.iesdouyin.com/share/video/7555931058954800442/") == "7555931058954800442"
    assert d.parse_aweme_id("7555931058954800442") == "7555931058954800442"
    assert d.parse_aweme_id("https://v.douyin.com/abc123/") == ""
    assert d.parse_aweme_id("") == ""


def test_classify_target():
    video = d.classify_target("https://www.douyin.com/video/7555931058954800442?foo=1")
    assert video["kind"] == "video" and video["aweme_id"] == "7555931058954800442"
    note = d.classify_target("https://www.douyin.com/note/7709465917747531625")
    assert note["kind"] == "note" and note["aweme_id"] == "7709465917747531625"
    short = d.classify_target("https://v.douyin.com/JkWqeKr/")
    assert short["kind"] == "short" and short["short_code"] == "JkWqeKr" and not short["aweme_id"]
    assert d.is_short_url("https://v.douyin.com/JkWqeKr/")
    assert d.short_code("https://v.douyin.com/JkWqeKr/") == "JkWqeKr"
    forward = d.classify_target("https://www.douyin.com/share/forward/6868098872082697487/?region=CN")
    assert forward["kind"] == "forward" and forward["aweme_id"] == "6868098872082697487"
    ies = d.classify_target("https://www.iesdouyin.com/share/video/7555931058954800442/")
    assert ies["kind"] == "video" and ies["aweme_id"] == "7555931058954800442"
    modal = d.classify_target("https://www.douyin.com/search/x?modal_id=7555931058954800442")
    assert modal["kind"] == "video" and modal["aweme_id"] == "7555931058954800442"
    fav = d.classify_target("https://www.douyin.com/user/self?showTab=favorite_collection&showSubTab=favorite_folder")
    assert fav["kind"] == "favorites"
    search = d.classify_target("https://www.douyin.com/search/%E5%8E%A8%E6%88%BF")
    assert search["kind"] == "search"
    assert d.classify_target("https://example.com/video/7555931058954800442")["kind"] == "invalid"
    assert d.classify_target("")["kind"] == "invalid"


def test_pick_play_url_order():
    detail = {
        "video": {
            "play_addr": {"url_list": ["a", "b"]},
            "play_addr_256": {"url_list": ["c"]},
            "play_addr_h264": {"url_list": ["d", "e"]},
        }
    }
    assert d.pick_play_url(detail) == "e"
    del detail["video"]["play_addr_h264"]
    assert d.pick_play_url(detail) == "c"
    del detail["video"]["play_addr_256"]
    assert d.pick_play_url(detail) == "b"
    assert d.pick_play_url({"video": {}}) == ""


def test_summarize_detail():
    payload = {
        "status_code": 0,
        "aweme_detail": {
            "aweme_id": "7555931058954800442",
            "desc": "一条测试视频",
            "author": {"nickname": "测试作者"},
            "video": {"duration": 12345, "play_addr_h264": {"url_list": ["x", "y"]}},
            "images": [],
        },
    }
    s = d.summarize_detail(payload)
    assert s["ok"] and s["aweme_id"] == "7555931058954800442"
    assert s["desc"] == "一条测试视频" and s["author"] == "测试作者"
    assert s["play_url"] == "y" and s["is_image"] is False


def test_summarize_image_post():
    payload = {"status_code": 0, "aweme_detail": {"aweme_id": "1", "images": [{"url_list": ["i"]}]}}
    s = d.summarize_detail(payload)
    assert s["is_image"] is True and s["images_count"] == 1 and s["play_url"] == ""


def test_mp4_magic():
    assert d.mp4_magic_ok(b"\x00\x00\x00 ftypisom")
    assert not d.mp4_magic_ok(b"<html>")
    assert not d.mp4_magic_ok(b"")


def test_safe_stem():
    assert d.safe_stem('a/b:c?"d', "123") == "abcd_123"
    assert d.safe_stem("", "123") == "video_123"
    long = d.safe_stem("x" * 200, "9")
    assert len(long) == len("x" * 60 + "_9")


def test_build_urls():
    detail = d.build_detail_url("7555931058954800442")
    assert detail.startswith(d.DETAIL_PATH + "?")
    assert "aweme_id=7555931058954800442" in detail
    assert "origin_type=video_page" in detail
    comment = d.build_comment_url("7555931058954800442", cursor=20, count=10)
    assert comment.startswith(d.COMMENT_PATH + "?")
    assert "cursor=20" in comment and "count=10" in comment


def test_archive_path_is_id_only():
    assert a.media_path("/tmp/root", "123") == Path("/tmp/root/media/123/video.mp4")


def test_archive_record_keeps_full_title():
    detail = {
        "aweme_id": "123",
        "desc": "标题" * 300,
        "create_time": 1700000000,
        "author": {"nickname": "作者", "unique_id": "dy123", "uid": "u1"},
        "statistics": {"digg_count": 5, "collect_count": 6},
        "video": {"duration": 1234, "width": 1080, "height": 1920, "cover": {"url_list": ["c"]}},
    }
    with tempfile.TemporaryDirectory() as td:
        rec = a.record_from_detail(detail, root=td, folder="f", sha256="abc", bytes_=9)
        assert rec["title"] == "标题" * 300
        assert rec["file"] == "media/123/video.mp4"
        assert rec["author"]["uid_hash"] and rec["author"]["uid_hash"] != "u1"
        assert rec["video"]["cover_url"] == "c"


def test_archive_upsert_preserves_download_fields():
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "videos.jsonl"
        a.write_jsonl(path, [{"aweme_id": "1", "title": "旧", "file": "media/1/video.mp4", "bytes": 9, "stats": {"digg_count": 1}}])
        rows = a.upsert_records(path, [{"aweme_id": "1", "title": "新", "stats": {"digg_count": 2, "collect_count": 3}}])
        assert rows[0]["title"] == "新" and rows[0]["file"] == "media/1/video.mp4"
        assert rows[0]["bytes"] == 9
        assert rows[0]["stats"] == {"digg_count": 2, "collect_count": 3}


def test_archive_default_root_is_inside_skill():
    root = a.default_root("怎么装修")
    assert root.name == "怎么装修"
    assert root.parent.name == "data"
    assert root.parent.parent.name == "douyin-web-state-machine"
    fav = a.default_favorites_root("怎么装修")
    assert fav.name == "抖音收藏_怎么装修"
    assert fav.parent.name == "data"


def test_archive_safe_task_name():
    assert a.safe_task_name('a/b:c?"d') == "abcd"
    assert a.safe_task_name("") == "default"


def test_reconcile_counts():
    items = [{"type": "video"}, {"type": "video"}, {"type": "note"}]
    r = a.reconcile_counts(5, items)
    assert r["declared_total"] == 5 and r["collected_total"] == 3
    assert r["missing_count"] == 2 and r["surplus_count"] == 0
    assert r["by_type"] == {"note": 1, "video": 2}
    assert a.reconcile_counts(None, items)["missing_count"] is None
    assert a.reconcile_counts(2, items)["surplus_count"] == 1


def test_title_link_name():
    assert a.title_link_name('a/b:c?"d', "123") == "abcd_123.mp4"
    assert a.title_link_name("", "123") == "video_123.mp4"
    long = a.title_link_name("厨" * 200, "123")
    assert long.endswith("_123.mp4")
    assert len(long.encode("utf-8")) <= 240


def test_write_title_links_and_notes():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        target = root / "media" / "123" / "video.mp4"
        target.parent.mkdir(parents=True)
        target.write_bytes(b"ftyp")
        report = a.write_title_links(root, [{"aweme_id": "123", "title": "厨房 视频"}])
        assert report["created"] == 1 and not report["skipped"]
        link = root / "by-title" / "厨房 视频_123.mp4"
        assert link.is_symlink() and link.resolve() == target.resolve()
        assert (root / "by-title" / "README.txt").exists()
        # A rerun removes stale symlinks but keeps the README.
        (root / "by-title" / "stale.mp4").symlink_to(target)
        a.write_title_links(root, [{"aweme_id": "123", "title": "新标题"}])
        assert not (root / "by-title" / "stale.mp4").exists()
        assert (root / "by-title" / "README.txt").exists()

        items = [
            {"type": "note", "id": "n1", "desc": "图文一", "author": {"nickname": "作者", "unique_id": "u"},
             "stats": {"digg_count": 1, "collect_count": 2}, "width": 1080, "height": 1440,
             "cover_url": "https://example.com/c.jpg"},
            {"type": "video", "id": "v1", "desc": "跳过"},
        ]
        notes = a.write_notes_archive(root, items)
        assert len(notes) == 1 and notes[0]["aweme_id"] == "n1"
        assert (root / "metadata" / "notes.jsonl").exists()
        with (root / "metadata" / "notes.csv").open(encoding="utf-8-sig") as f:
            csv_rows = list(csv.DictReader(f))
        assert len(csv_rows) == 1 and csv_rows[0]["aweme_id"] == "n1"
        assert csv_rows[0]["url"] == "https://www.douyin.com/note/n1"


def test_write_notes_archive_preserves_processed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        a.write_jsonl(root / "metadata" / "notes.jsonl", [{
            "aweme_id": "n1", "title": "旧", "desc": "旧", "status": "complete",
            "note_dir": "notes/n1", "image_count": 2, "downloaded_count": 2,
        }])
        rows = a.write_notes_archive(root, [{
            "type": "note", "id": "n1", "desc": "库存标题",
            "author": {"nickname": "作者"}, "stats": {},
        }])
        assert len(rows) == 1
        assert rows[0]["status"] == "complete"
        assert rows[0]["note_dir"] == "notes/n1"
        assert rows[0]["image_count"] == 2


def test_write_manifest_and_metadata_readme():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        video = {
            "aweme_id": "v1", "title": "厨房 视频", "desc": "厨房 视频",
            "author": {"nickname": "作者A"}, "file": "media/v1/video.mp4",
            "status": "downloaded", "bytes": 123, "sha256": "abc",
            "video": {"duration_ms": 120000},
            "aweme_url": "https://www.douyin.com/video/v1",
        }
        note = {
            "aweme_id": "n1", "title": "门窗 图文", "desc": "门窗 图文",
            "author": {"nickname": "作者B"}, "status": "note_skipped",
            "url": "https://www.douyin.com/note/n1",
        }
        a.write_jsonl(root / "metadata" / "videos.jsonl", [video])
        a.write_jsonl(root / "metadata" / "notes.jsonl", [note])
        report = a.write_manifest(root, [video], [note])
        assert report["total"] == 2 and report["by_type"] == {"note": 1, "video": 1}
        with (root / "MANIFEST.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        assert [row["type"] for row in rows] == ["video", "note"]
        assert rows[0]["duration_ms"] == "120000"
        assert rows[0]["file"] == "media/v1/video.mp4"
        assert rows[1]["status"] == "note_skipped"
        assert rows[1]["url"] == "https://www.douyin.com/note/n1"
        readme = a.write_metadata_readme(root)
        text = readme.read_text(encoding="utf-8")
        assert "videos.jsonl" in text and "notes.jsonl" in text
        assert "1 条" in text


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
