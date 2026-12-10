"""Smoke tests for the template. Run: python3 test_classify.py"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
import classify as x


def probe(**kw):
    d = {
        "probe_version": 1, "url": "https://x/", "page_url": "",
        "cards": 0, "card_links": [], "login_labels": [],
        "home": False, "write_form": False, "note_container": False,
        "captcha": False, "image_ids": [], "images": 0, "notice": "",
        "upload_text": "", "title": "", "body": "",
        "publish_enabled": False, "publish_visible": False,
        "button_text": "", "errors": [],
    }
    d.update(kw)
    return d


def test_states():
    assert x.classify("", "https://x/search", dom=probe(cards=6)).state == "S_SEARCH"
    assert x.classify("", "https://x/detail", dom=probe(note_container=True)).state == "S_DETAIL"
    assert x.classify("", "https://x/", dom=probe(captcha=True)).state == "S_CAPTCHA"
    assert x.classify("", "https://x/", dom=probe(notice="账号异常")).state == "S_ACCOUNT_PENALTY"
    assert x.classify("", "https://x/", dom=probe(notice="操作频繁")).state == "S_PAGE_LIMIT"


def test_content_is_not_a_penalty():
    assert x.classify("text \"账号异常怎么办\"", "https://x/detail",
                      dom=probe(note_container=True)).state == "S_DETAIL"


def test_write_ready_and_errors_key():
    d = probe(probe_version=1, page_url="https://x/write", url="https://x/write",
              write_form=True, title="标题", body="正文内容", image_ids=["a.jpg"],
              images=1, upload_text="", publish_enabled=True, publish_visible=True,
              button_text=x.SUBMIT_TEXT, errors=[])
    assert x.classify("", "https://x/write", dom=d).state == "S_WRITE_READY"
    broken = dict(d)
    del broken["errors"]
    assert x.classify("", "https://x/write", dom=broken).state == "S_WRITE_FORM"


def test_confirmation():
    assert x.publish_confirmed("确认发布", True)
    assert not x.publish_confirmed("先不要确认发布", True)
    assert not x.publish_confirmed("确认", True)


def test_receipt_is_used_once():
    d = probe(probe_version=1, page_url="https://x/write", url="https://x/write",
              write_form=True, title="标题", body="正文内容", image_ids=["a.jpg"],
              images=1, upload_text="", publish_enabled=True, publish_visible=True,
              button_text=x.SUBMIT_TEXT, errors=[])
    tok = x.preview_token("标题", "正文内容", ["a.jpg"])
    path = tempfile.mktemp()
    x.write_receipt(path, d, "确认发布", True, preview_ts=1, confirm_ts=2,
                    shown_token=tok, expected_token=tok)
    assert x.verify_receipt(path, token=tok, page_url="https://x/write")
    try:
        x.verify_receipt(path, token=tok, page_url="https://x/write")
        assert False, "should raise"
    except ValueError as e:
        assert "used" in str(e)


def test_probe_schema():
    try:
        x.validate_probe({"url": "https://x/"})
        assert False, "should raise"
    except ValueError as e:
        assert "probe missing" in str(e)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
