"""Tests for the Qianwen audioread state machine. Run: python3 test_qianwen_state.py"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
import qianwen_state as q


def probe(**kw):
    d = {
        "probe_version": 1,
        "url": "https://www.qianwen.com/discover/audioread?ch=tongyi_redirect",
        "page": "audioread",
        "workspace": False,
        "login": {"frame": False, "dialog": False},
        "rows": [],
        "file": {"selected": 0, "confirm_enabled": False},
        "export_panel": {"visible": False, "items": []},
        "row_menu_items": [],
        "rename_input": {"visible": False, "value": ""},
        "delete_modal": {"visible": False, "text": ""},
        "detail": {"present": False, "active_tab": "", "edit_mode": False,
                   "search_open": False, "notes_active": False, "mindmap_active": False},
        "toasts": [],
        "errors": [],
    }
    d.update(kw)
    return d


def row(title="rec", status="", duration="10:00", size="1 M", time="12/10 18:00"):
    return {"title": title, "status": status, "duration": duration,
            "size": size, "time": time, "keywords": []}


def classify(**kw):
    return q.classify(dom=probe(**kw)).state


def test_login_beats_everything():
    d = probe(login={"frame": True, "dialog": False}, rows=[row(status="上传中")])
    assert q.classify(dom=d).state == "S0_LOGIN_REQUIRED"


def test_workspace_is_out_of_scope():
    assert q.classify(dom=probe(workspace=True)).state == "S17_WORKSPACE"
    assert q.classify(dom=probe(), url="https://www.qianwen.com/creations/folders/0").state == "S17_WORKSPACE"


def test_delete_modal_beats_detail():
    d = probe(delete_modal={"visible": True, "text": "确定删除本记录吗？\n删除后将无法恢复"})
    assert q.classify(dom=d).state == "S10_DELETE_CONFIRM"
    d2 = probe(detail={"present": True}, delete_modal={"visible": True, "text": "x"})
    assert q.classify(dom=d2).state == "S10_DELETE_CONFIRM"


def test_export_panel_beats_detail():
    d = probe(detail={"present": True}, export_panel={"visible": True, "items": [
        {"title": "原文", "checked": True, "format": ".docx"}]})
    assert q.classify(dom=d).state == "S9_EXPORT_PANEL"


def test_menu_and_rename_precede_list():
    assert classify(row_menu_items=["导出", "删除"]) == "S7_ROW_MENU"
    assert classify(row_menu_items=["中文", "English"]) == "S1_ENTRY_IDLE"
    assert classify(rename_input={"visible": True, "value": "old"}) == "S8_RENAME_INLINE"


def test_export_toast():
    assert classify(toasts=["原文/导读/脑图 导出中..."]) == "S16_EXPORTING"


def test_detail_substates():
    detail = {"present": True, "active_tab": "导读"}
    assert q.classify(dom=probe(detail=detail)).state == "S11_DETAIL"
    assert q.classify(dom=probe(detail={**detail, "edit_mode": True})).state == "S12_DETAIL_EDIT"
    assert q.classify(dom=probe(detail={**detail, "search_open": True})).state == "S13_DETAIL_SEARCH"
    assert q.classify(dom=probe(detail={**detail, "active_tab": "笔记"})).state == "S14_DETAIL_NOTES"
    assert q.classify(dom=probe(detail={**detail, "active_tab": "脑图"})).state == "S15_DETAIL_MINDMAP"


def test_newest_row_decides_progress():
    d = probe(rows=[row("new", "上传中 50%", "00:00"), row("old", "", "30:00")])
    assert q.classify(dom=d).state == "S3_UPLOADING"
    d = probe(rows=[row("new", "解析中", "00:00"), row("old", "", "30:00")])
    assert q.classify(dom=d).state == "S4_PROCESSING"
    d = probe(rows=[row("new", "处理失败", "00:00"), row("old", "", "30:00")])
    out = q.classify(dom=d)
    assert out.state == "S5_LIST_READY" and any("newest failed" in s for s in out.signals)


def test_cached_failed_row_does_not_pin_state():
    d = probe(rows=[row("new", "", "01:00"), row("old", "解析失败", "00:00")])
    assert q.classify(dom=d).state == "S5_LIST_READY"


def test_failed_newest_with_no_ready_rows():
    d = probe(rows=[row("new", "解析失败", "00:00")])
    assert q.classify(dom=d).state == "S6_PROCESS_FAILED"


def test_file_selected_then_ready_then_entry():
    assert classify(rows=[row(duration="01:00")], file={"selected": 1, "confirm_enabled": True}) == "S2_FILE_SELECTED"
    assert classify(rows=[row(duration="01:00")], file={"selected": 1, "confirm_enabled": False}) == "S5_LIST_READY"
    assert classify(rows=[row(duration="01:00")]) == "S5_LIST_READY"
    assert classify() == "S1_ENTRY_IDLE"


def test_row_status():
    assert q.row_status(row(status="上传中 12%")) == "uploading"
    assert q.row_status(row(status="解析中", duration="00:00")) == "processing"
    assert q.row_status(row(status="", duration="00:11")) == "ready"
    assert q.row_status(row(status="", duration="00:00")) == "unknown"
    assert q.row_status(row(status="失败")) == "failed"


def test_probe_missing_key_is_unknown():
    d = probe()
    del d["rows"]
    out = q.classify(dom=d)
    assert out.state == "S_UNKNOWN" and "probe missing" in out.signals[0]


def test_detail_url_without_content_is_medium():
    d = probe()
    out = q.classify(dom=d, url="https://www.qianwen.com/efficiency/doc/transcripts/abc123")
    assert out.state == "S11_DETAIL" and out.confidence == "medium"


def test_snapshot_fallback():
    snap = "确定删除本记录吗？\n删除后将无法恢复"
    assert q.classify(snap, "https://www.qianwen.com/discover/audioread").state == "S10_DELETE_CONFIRM"


# --- gates -----------------------------------------------------------------

def test_upload_gate():
    p = Path(tempfile.mkdtemp()) / "clip.aiff"
    p.write_bytes(b"0" * 16)
    facts = q.check_upload_gate(p, user_authorized=True)
    assert facts["kind"] == "audio"
    assert q.check_upload_gate(p, user_authorized=True, batch_count=2,
                               batch_confirmed=True)["batch_count"] == 2
    try:
        q.check_upload_gate(p, user_authorized=False)
        assert False
    except ValueError as exc:
        assert "authorized" in str(exc)
    big = p.with_name("big.mp4")
    big.touch()
    os.truncate(big, q.VIDEO_LIMIT + 1)
    try:
        q.check_upload_gate(big, user_authorized=True)
        assert False
    except ValueError as exc:
        assert "exceeds limit" in str(exc)
    finally:
        os.unlink(big)
    bad_file = p.with_suffix(".exe")
    bad_file.write_bytes(b"0")
    try:
        q.check_upload_gate(bad_file, user_authorized=True)
        assert False
    except ValueError as exc:
        assert "unsupported" in str(exc)
    try:
        q.check_upload_gate(p, user_authorized=True, running_uploads=1)
        assert False
    except ValueError as exc:
        assert "in flight" in str(exc)
    try:
        q.check_upload_gate(p, user_authorized=True, batch_count=2)
        assert False
    except ValueError as exc:
        assert "batch" in str(exc)


MODAL = "确定删除本记录吗？\n删除后将无法恢复\n再考虑下\n确定删除"
TITLE = "11月26日 企业申报项目与资金需求汇总"
WHEN = "11/26 16:06"


def test_delete_gate_accepts_exact_record():
    token = q.check_delete_gate(TITLE, WHEN, "删除 11月26日 企业申报项目与资金需求汇总",
                                modal_text=MODAL, confirmed_after_listing=True)
    assert token
    token2 = q.check_delete_gate(TITLE, WHEN, "把 11月26日 那段删掉",
                                 modal_text=MODAL, confirmed_after_listing=True)
    assert token2


def test_delete_gate_rejects():
    cases = [
        ("先不要删除 11月26日", True),
        ("确认删除吗？", True),
        ("删除别的记录", True),
        ("删除 11月26日 企业申报项目与资金需求汇总", False),
    ]
    for text, confirmed in cases:
        try:
            q.check_delete_gate(TITLE, WHEN, text, modal_text=MODAL,
                                confirmed_after_listing=confirmed)
            assert False, text
        except ValueError:
            pass
    try:
        q.check_delete_gate(TITLE, WHEN, "删除 " + TITLE,
                            modal_text="普通弹窗", confirmed_after_listing=True)
        assert False
    except ValueError as exc:
        assert "modal" in str(exc)


def test_cleanup_confirmation_after_listing():
    assert q.check_delete_gate(TITLE, WHEN, "清理吧", modal_text=MODAL,
                               confirmed_after_listing=True, record_listed=True)
    assert q.check_delete_gate(TITLE, WHEN, "确认删除", modal_text=MODAL,
                               confirmed_after_listing=True, record_listed=True)
    for text, listed in (("清理吧", False), ("清理全部", True)):
        try:
            q.check_delete_gate(TITLE, WHEN, text, modal_text=MODAL,
                                confirmed_after_listing=True, record_listed=listed)
            assert False, text
        except ValueError:
            pass


def test_rename_gate():
    assert q.check_rename_gate("old", "new")
    try:
        q.check_rename_gate("same", "same")
        assert False
    except ValueError:
        pass


def test_export_check():
    items = [{"title": i["title"], "checked": True, "format": i["format"]}
             for i in q.recommended_export()]
    assert len(q.check_export(items)) == 3
    assert q.check_export([{"title": "导读", "checked": True, "format": ".md"}])
    try:
        q.check_export([{"title": "脑图", "checked": True, "format": ".docx"}])
        assert False
    except ValueError:
        pass
    try:
        q.check_export([{"title": "原文", "checked": False, "format": ".md"}])
        assert False
    except ValueError:
        pass


def test_export_dir_is_self_contained():
    root = Path(tempfile.mkdtemp())
    d = q.export_dir(root, "11月26日 企业申报项目与资金需求汇总", "2026-11-26")
    assert root.resolve() in d.parents
    assert d.parent.name == "exports"
    assert d.name == "2026-11-26_企业申报项目与资金需求汇总"
    assert " " not in d.name and "/" not in d.name
    paths = q.export_paths(d)
    assert paths["导读"].name == "导读.md"
    assert paths["脑图"].name == "思维导图.md"
    assert paths["原文"].name == "原文.md"
    meta = q.write_export_meta(d, title="测试", record_time="11/26 16:06",
                               record_id="abc123")
    assert (d / "meta.json").exists()
    assert meta["files"] == ["导读.md", "思维导图.md", "原文.md"]


def test_receipt_is_one_shot():
    path = Path(tempfile.mkdtemp()) / "gate.json"
    q.write_receipt(path, action="delete", record=TITLE + WHEN)
    assert q.verify_receipt(path, action="delete", record=TITLE + WHEN)
    try:
        q.verify_receipt(path, action="delete", record=TITLE + WHEN)
        assert False
    except ValueError as exc:
        assert "used" in str(exc)


def test_single_flight():
    path = Path(tempfile.mkdtemp()) / "lock"
    with q.SingleFlight(path, max_age=60):
        try:
            q.SingleFlight(path, max_age=60).acquire()
            assert False
        except RuntimeError as exc:
            assert "holds the lock" in str(exc)
    q.SingleFlight(path, max_age=60).acquire()
    q.SingleFlight(path, max_age=0).acquire()  # stale lock is ignored


def test_budget():
    b = q.Budget(max_uploads=1)
    b.take("upload")
    try:
        b.take("upload")
        assert False
    except q.BudgetExceeded:
        pass


def test_list_records_normalizes():
    rows = q.list_records({"rows": [row("a", "", "01:00"), row("b", "上传中")]})
    assert rows[0]["state"] == "ready" and rows[1]["state"] == "uploading"


def test_fixtures():
    import json
    fixtures = Path(__file__).resolve().parent.parent / "fixtures"
    expected = {
        "list_ready.json": "S5_LIST_READY",
        "detail_guide.json": "S11_DETAIL",
        "delete_modal.json": "S10_DELETE_CONFIRM",
        "export_panel.json": "S9_EXPORT_PANEL",
    }
    for name, state in expected.items():
        dom = json.loads((fixtures / name).read_text())
        assert q.classify(dom=dom).state == state, name


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
