#!/usr/bin/env python3
"""Offline cases for scripts/classify.py."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from classify import classify


def case(name, probe, session, page, result=None, handoff=None):
    d = classify(probe)
    assert d.session == session, f"{name}: session {d.session} != {session}"
    assert d.page == page, f"{name}: page {d.page} != {page}"
    if result is not None:
        assert d.result == result, f"{name}: result {d.result} != {result}"
    if handoff is not None:
        assert d.handoff is handoff, f"{name}: handoff {d.handoff} != {handoff}"
    print("ok", name)


def base(**kw):
    p = {
        "auth": {"ok": True, "account": "bot", "scopes": ["repo"]},
        "http": {"status": 200, "error": None, "scope_hint": None, "retry_after": None},
        "rate": {"core_remaining": 4999, "search_remaining": 30},
        "page": {"url": "https://github.com/o/r", "title": "", "text": "", "form_ready": False, "empty": False},
        "repo": {"permissions": {"admin": False, "push": True, "pull": True}},
    }
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(p.get(k), dict):
            p[k].update(v)
        else:
            p[k] = v
    return p


case("auth ok repo", base(), "A_OK", "P_REPO", "R_SUCCESS")
case("no auth", base(auth={"ok": False}), "A_NO_AUTH", "P_REPO", handoff=True)
case("sudo", base(page={"url": "https://github.com/sessions/sudo", "text": "Confirm access"}), "A_SUDO_REQUIRED", "P_SUDO", handoff=True)
case("captcha", base(page={"captcha": True}), "A_CAPTCHA", "P_REPO", handoff=True)
case("scope hint", base(http={"status": 404, "scope_hint": "user"}), "A_SCOPE_MISSING", "P_REPO")
case("403 admin", base(http={"status": 403, "error": "Must have admin rights to Repository."}), "A_PERMISSION_DENIED", "P_REPO", handoff=True)
case("429", base(http={"status": 429, "retry_after": 60}), "A_RATE_LIMITED", "P_REPO")
d = classify(base(http={"status": 429, "retry_after": 60}))
assert d.retry_after == 60
case("network", base(http={"status": None, "error": "dial tcp: operation timed out"}), "A_NETWORK_ERROR", "P_REPO")
case("issue form", base(page={"url": "https://github.com/o/r/issues/new", "form_ready": True}), "A_OK", "P_ISSUE_FORM", "R_READY")
case("pull", base(page={"url": "https://github.com/o/r/pull/12"}), "A_OK", "P_PULL", "R_SUCCESS")
case("wiki 404", base(page={"url": "https://github.com/o/r/wiki"}, http={"status": 404}), "A_OK", "P_WIKI", "R_NOT_FOUND")
case("discussions 404", base(page={"url": "https://github.com/o/r/discussions"}, http={"status": 404}), "A_OK", "P_DISCUSSIONS", "R_NOT_FOUND")
case("settings write", base(page={"url": "https://github.com/o/r/settings"}), "A_OK", "P_SETTINGS", "R_SUCCESS", handoff=True)
case("notifications", base(page={"url": "https://github.com/notifications"}), "A_OK", "P_NOTIFICATIONS", "R_SUCCESS")
case("search", base(page={"url": "https://github.com/search?q=x"}), "A_OK", "P_SEARCH", "R_SUCCESS")
case("new repo", base(page={"url": "https://github.com/new"}), "A_OK", "P_NEW_REPO", "R_SUCCESS")
case("profile", base(page={"url": "https://github.com/someone"}), "A_OK", "P_PROFILE", "R_SUCCESS")
case("account settings", base(page={"url": "https://github.com/settings/profile"}), "A_OK", "P_ACCOUNT_SETTINGS", "R_SUCCESS", handoff=True)
case("device flow", base(page={"url": "https://github.com/login/device"}), "A_OK", "P_DEVICE_FLOW", "R_SUCCESS")
case("dashboard", base(page={"url": "https://github.com/dashboard"}), "A_OK", "P_DASHBOARD", "R_SUCCESS")
case("empty", base(page={"url": "https://github.com/o/r/issues", "empty": True}), "A_OK", "P_ISSUE_LIST", "R_EMPTY")
case("422", base(http={"status": 422, "error": "Validation Failed"}), "A_OK", "P_REPO", "R_VALIDATION_ERROR")
case("409", base(http={"status": 409, "error": "Conflict"}), "A_OK", "P_REPO", "R_CONFLICT")
case("disabled", base(http={"status": 403, "error": "Dependabot alerts are disabled for this repository."}), "A_OK", "P_REPO", "R_DISABLED")
case("browser network error", base(page={"url": "chrome-error://chromewebdata/", "text": "无法访问此网站 ERR_CONNECTION_TIMED_OUT"}), "A_NETWORK_ERROR", "P_UNKNOWN", "R_UNKNOWN")
case("content is not chrome", base(page={"url": "https://github.com/o/r/issues/1", "text": "How to handle Confirm access and captcha?"}), "A_OK", "P_ISSUE", "R_SUCCESS")
case("promo blankslate is not empty", base(page={"url": "https://github.com/o/r/pull/1", "blankslate": True, "blankslate_text": "Try the Overview page"}), "A_OK", "P_PULL", "R_SUCCESS")
case("empty blankslate", base(page={"url": "https://github.com/o/r/issues", "blankslate": True, "blankslate_text": "No results matched your search"}), "A_OK", "P_ISSUE_LIST", "R_EMPTY")
case("load error blankslate", base(page={"url": "https://github.com/o/r/releases", "blankslate": True, "blankslate_text": "Uh oh! There was an error while loading. Please reload this page."}), "A_OK", "P_RELEASES", "R_ERROR")
case("zero search results", base(page={"url": "https://github.com/search?q=zzzzz&type=issues", "results_count": "0 results"}), "A_OK", "P_SEARCH", "R_EMPTY")
case("unknown", base(page={"url": "https://github.com/a/b/c"}), "A_OK", "P_UNKNOWN", "R_UNKNOWN")
print("all cases passed")
