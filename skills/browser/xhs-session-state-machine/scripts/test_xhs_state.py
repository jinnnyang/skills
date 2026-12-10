"""Regression tests for xhs_state. Run: python3 scripts/test_xhs_state.py"""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(__file__))
import xhs_state as x


SEARCH = """anchor [ref=10, url=https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d?xsec_token=x]
  image
container
  anchor [ref=11, loc=role:link[name="笔记A"], url=https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d?xsec_token=x]
    text "笔记A"
anchor [ref=12, url=https://www.xiaohongshu.com/search_result/6a6764c800000000130250ba?xsec_token=y,]
  image
  anchor [ref=13, loc=role:link[name="笔记B"], url=https://www.xiaohongshu.com/search_result/6a6764c800000000130250ba?xsec_token=y]
    text "笔记B"
"""

NOTE = """[p1 "笔记A - 小红书"]
root
  text "共 12 条评论"
  anchor [ref=20, url=https://www.xiaohongshu.com/user/profile/abc?xsec_source=pc_comment]
  text "展开 6 条回复"
"""

PUB_URL = "https://creator.xiaohongshu.com/publish/publish"
GOOD_DOM = {
    "probe_version": 1,
    "page_url": PUB_URL,
    "title": "标题",
    "body": "正文内容",
    "images": 1,
    "uploading": False,
    "publish_enabled": True,
    "publish_visible": True,
    "button_text": "发布",
    "errors": [],
}


def test_search_and_extract():
    r = x.classify(SEARCH, "https://www.xiaohongshu.com/search_result?keyword=x")
    assert r.state == "S2_SEARCH_OK", r
    links = x.extract_note_links(SEARCH)
    assert len(links) == 2
    a = [l for l in links if l["note_id"].startswith("696")][0]
    assert a["ref"] == "11" and a["title"] == "笔记A", a
    b = [l for l in links if l["note_id"].startswith("6a67")][0]
    assert not b["url"].endswith(","), b


def test_empty_vs_load_error():
    assert x.classify("", "https://www.xiaohongshu.com/search_result?keyword=x").state == "S20_LOAD_ERROR"
    assert x.classify("暂无搜索结果", "https://www.xiaohongshu.com/search_result?keyword=x").state == "S3_SEARCH_EMPTY"


def test_note_urls_and_partial():
    assert x.classify(NOTE, "https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d").state == "S9_COMMENTS_PARTIAL"
    assert x.classify(NOTE, "https://www.xiaohongshu.com/search_result/6a6764c800000000130250ba").state == "S9_COMMENTS_PARTIAL"
    assert x.classify(NOTE, "https://www.xiaohongshu.com/user/profile/696dcf9e000000001a033a1d/6a6764c800000000130250ba").state == "S9_COMMENTS_PARTIAL"
    assert x.classify('text "标题"\ntext "正文内容"', "https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d").state == "S7_NOTE_OK"
    assert x.classify(NOTE + '\ntext "该楼层已删除"', "https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d").state == "S9_COMMENTS_PARTIAL"
    assert x.classify("当前笔记暂时无法浏览", "https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d").state == "S8_NOTE_UNAVAILABLE"


def test_note_body_not_treated_as_risk():
    body = 'text "账号异常怎么办"\ntext "操作频繁怎么解决"\ntext "captcha is hard"'
    note_dom = {"note_container": True}
    assert x.classify(body, "https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d", dom=note_dom).state == "S7_NOTE_OK"
    # probe booleans still stop the flow on a note page
    r = x.classify(body, "https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d", dom={"rate": True, "note_container": True})
    assert r.state == "S4_PAGE_LIMIT", r
    r2 = x.classify(body, "https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d", notice_text="账号异常")
    assert r2.state == "S4_ACCOUNT_PENALTY", r2
    # a full-page ban has no note container, so its body text is a signal
    r3 = x.classify("访问频繁", "https://www.xiaohongshu.com/explore/696dcf9e000000001a033a1d",
                    dom={"note_container": False})
    assert r3.state == "S4_RATE_LIMITED", r3


def test_feed_card_title_not_risk():
    feed = SEARCH + '\ntext "账号异常怎么办"\ntext "访问频繁怎么解决"'
    assert x.classify(feed, "https://www.xiaohongshu.com/search_result?keyword=账号异常").state == "S2_SEARCH_OK"


def test_publish_gate():
    assert x.classify("上传图文 发布笔记", PUB_URL).state == "S13A_PUBLISH_FORM"
    assert x.classify("上传图文", PUB_URL, dom=GOOD_DOM).state == "S13B_PUBLISH_READY"
    assert x.classify("上传图文", PUB_URL, dom=dict(GOOD_DOM, uploading=True)).state == "S13A_PUBLISH_FORM"
    assert x.classify("上传图文", PUB_URL, dom=dict(GOOD_DOM, publish_enabled="false")).state == "S13A_PUBLISH_FORM"
    assert x.classify("上传图文", PUB_URL, dom={"title": "x"}).state == "S13A_PUBLISH_FORM"
    assert x.classify("图文笔记(1)", PUB_URL, dom={"draft_panel_visible": True}).state == "S15_DRAFT_BOX"


def test_confirmation_text():
    assert x.publish_confirmed("确认发布", True)
    assert x.publish_confirmed("发吧", True)
    assert x.publish_confirmed("确认发布 👍", True)
    assert not x.publish_confirmed("确认", True)          # too generic for a publish
    assert not x.publish_confirmed("确认发布", False)
    assert not x.publish_confirmed("先不要确认发布", True)
    assert not x.publish_confirmed("确认一下标题是不是太长了？先别发", True)
    tok = x.preview_token("t", "b")
    assert x.publish_confirmed("确认发布", True, shown_token=tok, expected_token=tok)
    assert not x.publish_confirmed("确认发布", True, shown_token="x", expected_token=tok)


def _gate(dom, text="确认发布"):
    tok = x.content_token(dom)
    return x.check_publish_gate(dom, text, True, preview_ts=1, confirm_ts=2,
                                shown_token=tok, expected_token=tok)


def test_check_gate_and_receipt():
    _gate(GOOD_DOM)
    try:
        _gate(dict(GOOD_DOM, uploading=True))
        assert False, "should raise"
    except ValueError as e:
        assert "no_uploading" in str(e)
    try:
        _gate(GOOD_DOM, "先不要确认发布")
        assert False, "should raise"
    except ValueError:
        pass

    path = os.path.join(tempfile.mkdtemp(), "gate.json")
    tok = x.content_token(GOOD_DOM)
    x.write_publish_receipt(path, GOOD_DOM, "确认发布", True,
                            preview_ts=1, confirm_ts=2, shown_token=tok, expected_token=tok)
    assert x.verify_publish_receipt(path, GOOD_DOM)
    try:
        x.verify_publish_receipt(path, dict(GOOD_DOM, title="改了标题"))
        assert False, "should raise"
    except ValueError as e:
        assert "content changed" in str(e)
    try:
        x.verify_publish_receipt(path, GOOD_DOM, max_age=-1)
        assert False, "should raise"
    except ValueError as e:
        assert "expired" in str(e)
    try:
        x.verify_publish_receipt(path, dict(GOOD_DOM, page_url="https://creator.xiaohongshu.com/publish/other"))
        assert False, "should raise"
    except ValueError as e:
        assert "different page" in str(e)
    try:
        x.check_publish_gate(GOOD_DOM, "确认发布", True, preview_ts=1, confirm_ts=2000,
                             shown_token=x.content_token(GOOD_DOM),
                             expected_token=x.content_token(GOOD_DOM))
        assert False, "should raise"
    except ValueError as e:
        assert "expired" in str(e)
    try:
        x.verify_publish_receipt(path + ".missing", GOOD_DOM)
        assert False, "should raise"
    except ValueError as e:
        assert "missing" in str(e)


def test_retry_unknown_is_no():
    assert not x.may_retry_publish(False, False, False)
    assert not x.may_retry_publish(False, True, True)
    assert x.may_retry_publish(False, True, False)


def test_login_rates_captcha():
    assert x.classify('name="登录"', "https://www.xiaohongshu.com/explore").state == "S0_LOGIN_REQUIRED"
    assert x.classify("", "https://www.xiaohongshu.com/login?redirectPath=/explore").state == "S0_LOGIN_REQUIRED"
    assert x.classify("", "https://passport.xiaohongshu.com/").state == "S0_LOGIN_REQUIRED"
    assert x.classify('name="登录"', "https://www.xiaohongshu.com/explore",
                      prior_state="S2_SEARCH_OK").state == "S6_LOGIN_EXPIRED"
    assert x.classify("访问频次异常", notice_text="访问频次异常").state == "S4_RATE_LIMITED"
    assert x.classify("操作频繁", notice_text="操作频繁").state == "S4_PAGE_LIMIT"
    assert x.classify("账号异常", notice_text="账号异常").state == "S4_ACCOUNT_PENALTY"
    assert x.classify("请稍后再试", notice_text="请稍后再试").state == "S4_SOFT_NOTICE"
    r = x.classify("", dom={"captcha": True}, captcha_count=2)
    assert r.state == "S5_CAPTCHA" and "stop automation for today" in r.action


COMMENTS = {
    "noteId": "abc", "commentTotal": 3149,
    "threads": [
        {"id": "c1", "author": "A", "content": "first", "likes": 10, "reply_count": 6,
         "images": 0, "is_author": False, "date": "11-24", "location": "四川",
         "rendered_replies": [{"id": "r1", "author": "B", "content": "reply one", "likes": 3, "images": 0}],
         "show_more": "展开更多回复"},
        {"id": "c2", "author": "C", "content": "second", "likes": 50, "reply_count": 0,
         "images": 1, "is_author": True, "date": "11-25", "location": "上海",
         "rendered_replies": [], "show_more": None},
    ],
}


def test_comment_helpers():
    st = x.comment_stats(COMMENTS)
    assert st["roots_loaded"] == 2 and st["replies_loaded"] == 1
    assert st["threads_with_more_replies"] == 1 and st["image_comments"] == 1
    digest = x.comment_digest(COMMENTS, top=5)
    assert [r["author"] for r in digest] == ["C", "A"], digest
    assert digest[1]["replies"][0]["author"] == "B"
    assert x.comment_digest(COMMENTS, query="reply")[0]["author"] == "A"
    replies = x.comment_reply_digest(COMMENTS)
    assert replies[0]["content"] == "reply one" and replies[0]["parent_author"] == "A"
    rows = x.comment_rows(COMMENTS)
    assert len(rows) == 3
    reply = [r for r in rows if r["depth"] == 1][0]
    assert reply["parent_id"] == "c1" and reply["comment_id"] == "r1"


def test_comment_page_budget():
    b = x.Budget()
    assert b.can_page_comments()[0]
    b.record_comment_page()
    ok, reason = b.can_page_comments()
    assert not ok and "too soon" in reason
    b.last_comment_page = None
    b.record_comment_page()
    assert not b.can_page_comments()[0]
    assert b.status()["comment_pages"] == "2/2"


def test_budget_and_ledgers():
    b = x.Budget()
    assert b.can_search()[0]
    b.record_search()
    ok, reason = b.can_search()
    assert not ok and "wait" in reason
    path = os.path.join(tempfile.mkdtemp(), "ledger.jsonl")
    led = x.KeywordLedger(path)
    led.record("k"); led.record("k")
    assert led.count("k") == 2 and not led.can_search("k")
    cap = x.CaptchaLog(os.path.join(tempfile.mkdtemp(), "cap.jsonl"))
    cap.record()
    assert cap.count() == 1
    pub = x.PublishLog(os.path.join(tempfile.mkdtemp(), "pub.jsonl"))
    pub.record("t")
    assert not pub.can_publish("t")[0]
    assert not pub.can_publish_topic("t")[0]
    assert pub.can_publish_topic("other")[0]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
