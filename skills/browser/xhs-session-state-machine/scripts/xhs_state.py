"""Pure helpers for the Xiaohongshu session state machine.

No browser calls here: feed in a snapshot string, URL, and optional DOM facts.
Without explicit DOM facts the classifier never returns S13B (ready to publish).
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# --- text signals -----------------------------------------------------------

CAPTCHA_RE = re.compile(r"请完成安全验证|拖动滑块|按顺序点击|滑块验证")
CAPTCHA_SNAP_RE = re.compile(r'(?:iframe[^\n]*captcha|#[^\n]*captcha|class="[^"]*captcha)', re.I)
ACCOUNT_RE = re.compile(r"账号异常|账号存在风险|身份异常|账号受限")
PAGE_LIMIT_RE = re.compile(r"操作频繁")
SITE_RATE_RE = re.compile(r"访问频繁|访问频次异常|请求过于频繁")
SOFT_NOTICE_RE = re.compile(r"请稍后再试|网络开小差")
LOAD_ERROR_RE = re.compile(r"加载失败|网络错误|出错了|请重试|骨架屏|skeleton")
LOGIN_RE = re.compile(r'name="登录"|扫码登录|手机号登录')
LOGIN_URL_RE = re.compile(
    r"^https?://(?:[^/]*\.)?passport\.xiaohongshu\.com(?:[/?#]|$)"
    r"|^https?://[^/]*(?:/passport|/login)(?:[/?#]|$)"
)
UNAVAILABLE_RE = re.compile(r"当前笔记暂时无法浏览|笔记不存在|该笔记已删除|笔记已删除")
EMPTY_RE = re.compile(r"暂无搜索结果|没有找到相关|无相关结果")
OMITTED_RE = re.compile(r"\[more content below the viewport")
COMMENT_RE = re.compile(r"(?:共\s*)?(\d+)\s*条评论")
EXPAND_REPLIES_RE = re.compile(r"展开\s*(\d+)\s*条回复|展开更多回复")
LOAD_MORE_COMMENTS_RE = re.compile(r"查看更多评论|加载更多评论|更多评论")
NOTE_ID_RE = re.compile(r"/(?:search_result|explore)/([0-9a-f]{16,32})")
NOTE_LINK_RE = re.compile(
    r"anchor \[ref=(\d+)[^\n]*?url="
    r"((?:https://www\.xiaohongshu\.com)?/(?:search_result|explore)/[0-9a-f]{16,32}[^\s\],)]*)"
)
NOTE_PATH_RE = re.compile(
    r"/(?:explore|search_result)/([0-9a-f]{16,32})(?:[/?#]|$)"
    r"|/user/profile/[0-9a-f]{16,32}/([0-9a-f]{16,32})(?:[/?#]|$)"
)

# --- states -----------------------------------------------------------------

STATES = {
    "S0_LOGIN_REQUIRED",
    "S1_HOME_OK",
    "S2_SEARCH_OK",
    "S3_SEARCH_EMPTY",
    "S4_RATE_LIMITED",
    "S4_PAGE_LIMIT",
    "S4_SOFT_NOTICE",
    "S4_ACCOUNT_PENALTY",
    "S5_CAPTCHA",
    "S6_LOGIN_EXPIRED",
    "S7_NOTE_OK",
    "S8_NOTE_UNAVAILABLE",
    "S9_COMMENTS_PARTIAL",
    "S10_USER_CONTROL",
    "S11_WARMUP_NEEDED",
    "S12_REFERER_RISK",
    "S13A_PUBLISH_FORM",
    "S13B_PUBLISH_READY",
    "S14_PUBLISHED",
    "S15_DRAFT_BOX",
    "S20_LOAD_ERROR",
    "S_UNKNOWN",
}

ACTIONS = {
    "S0_LOGIN_REQUIRED": "Stop and hand off (handOff with try/catch). Ask the user to log in.",
    "S1_HOME_OK": "Warm up: dwell 20-60s, scroll 1-2 times, then search.",
    "S2_SEARCH_OK": "Read the top 2-3 screens and pick at most 3 notes.",
    "S3_SEARCH_EMPTY": "Confirmed empty (medium confidence). Change keyword or sort once.",
    "S4_RATE_LIMITED": "Site-wide rate limit: stop >=6h, read-only probe, no cookie/IP/account changes.",
    "S4_PAGE_LIMIT": "Single-page '操作频繁': stop 30 min, one read-only probe; no cookie/IP changes.",
    "S4_SOFT_NOTICE": "Single-page notice: wait 30-60s, one re-probe. Do not switch keywords.",
    "S4_ACCOUNT_PENALTY": "Account-level penalty: stop all automation >=7 days; manual review.",
    "S5_CAPTCHA": "Stop and hand off; user solves it. 2nd/24h stops the day; 3rd escalates to L3.",
    "S6_LOGIN_EXPIRED": "Stop and hand off. Ask the user to log in again.",
    "S7_NOTE_OK": "Read the body with a full_page snapshot. Comments load lazily: 10 roots per scroll page; extract with comment_probe.js.",
    "S8_NOTE_UNAVAILABLE": "Record as unavailable (check token) and skip.",
    "S9_COMMENTS_PARTIAL": "Read the loaded window. Page at most one more page (10 roots) or expand one thread (~5 replies per click); record depth. Do not loop.",
    "S10_USER_CONTROL": "Wait. After the user confirms, takeOverTaskSpace and adopt the active tab.",
    "S11_WARMUP_NEEDED": "Session phase: dwell and scroll before searching.",
    "S12_REFERER_RISK": "Pre-action check: prefer in-page navigation over a direct deep URL.",
    "S13A_PUBLISH_FORM": "Form not ready. Fill title, body and image; verify preview.",
    "S13B_PUBLISH_READY": "Preview + explicit confirmation, then one ref click. Never twice.",
    "S14_PUBLISHED": "Verify in the note manager; never click publish twice.",
    "S15_DRAFT_BOX": "Delete drafts only on user instruction; list title+time and confirm.",
    "S20_LOAD_ERROR": "Do not treat as empty. Wait, re-probe once, or stop; never switch keywords.",
    "S_UNKNOWN": "Take a full_page snapshot and inspect before acting.",
}

MANUAL_STATES = {"S10_USER_CONTROL", "S11_WARMUP_NEEDED", "S12_REFERER_RISK"}


@dataclass
class StateResult:
    state: str
    confidence: str
    signals: list[str] = field(default_factory=list)
    action: str = ""

    def as_dict(self) -> dict:
        return {
            "state": self.state,
            "confidence": self.confidence,
            "signals": self.signals,
            "action": self.action or ACTIONS.get(self.state, ""),
        }


# --- publish gate -----------------------------------------------------------

CONFIRM_EXACT = {"确认发布", "发布吧", "发吧"}
NEGATION_RE = re.compile(r"不|别|先|等|改|吗|？|\?|再说|取消|算了|暂停")
PLACEHOLDER_TITLE = "填写标题会有更多赞哦"
PLACEHOLDER_BODY = "输入正文描述，真诚有价值的分享予人温暖"


# --- comments ---------------------------------------------------------------

def comment_stats(data: dict) -> dict:
    """Summarize a comment_probe.js payload without reading every comment."""
    threads = data.get("threads") or []
    replies = sum(len(t.get("rendered_replies") or []) for t in threads)
    with_more = sum(1 for t in threads if t.get("show_more"))
    images = sum(1 for t in threads if t.get("images")) + sum(
        1 for t in threads for r in (t.get("rendered_replies") or []) if r.get("images"))
    ai = sum(1 for t in threads if (t.get("author") or "") == "点点") + sum(
        1 for t in threads for r in (t.get("rendered_replies") or []) if (r.get("author") or "") == "点点")
    return {
        "note_id": data.get("noteId"),
        "total": data.get("commentTotal"),
        "roots_loaded": len(threads),
        "replies_loaded": replies,
        "threads_with_more_replies": with_more,
        "image_comments": images,
        "ai_comments": ai,
        "loading": data.get("loading"),
        "scroll": data.get("scroll"),
    }


def comment_digest(data: dict, top: int = 10, query: str | None = None,
                   include_replies: bool = True) -> list[dict]:
    """Rank loaded roots by likes; keep up to two best replies per root.

    query filters root content, or any rendered reply content, case-insensitive.
    """
    q = (query or "").lower()
    rows = []
    for t in data.get("threads") or []:
        replies = sorted(t.get("rendered_replies") or [],
                         key=lambda r: r.get("likes") or 0, reverse=True)
        if q and q not in (t.get("content") or "").lower() and not any(
                q in (r.get("content") or "").lower() for r in replies):
            continue
        row = {
            "author": t.get("author"),
            "content": t.get("content"),
            "likes": t.get("likes") or 0,
            "date": t.get("date"),
            "location": t.get("location"),
            "reply_count": t.get("reply_count") or 0,
            "is_author": bool(t.get("is_author")),
            "images": t.get("images") or 0,
        }
        if include_replies:
            row["replies"] = [{k: r.get(k) for k in ("author", "content", "likes", "date", "images")}
                              for r in replies[:2]]
        rows.append(row)
    rows.sort(key=lambda r: r["likes"], reverse=True)
    return rows[:top]


def comment_reply_digest(data: dict, top: int = 10, query: str | None = None) -> list[dict]:
    """Rank loaded replies across threads; useful when the reply is better than the root."""
    q = (query or "").lower()
    rows = []
    for t in data.get("threads") or []:
        for r in t.get("rendered_replies") or []:
            if q and q not in (r.get("content") or "").lower():
                continue
            rows.append({
                "author": r.get("author"),
                "content": r.get("content"),
                "likes": r.get("likes") or 0,
                "date": r.get("date"),
                "images": r.get("images") or 0,
                "parent_author": t.get("author"),
                "parent_content": (t.get("content") or "")[:80],
            })
    rows.sort(key=lambda r: r["likes"], reverse=True)
    return rows[:top]


def comment_rows(data: dict) -> list[dict]:
    """Flatten roots and rendered replies into JSONL-friendly rows."""
    rows = []
    for t in data.get("threads") or []:
        base = {"note_id": data.get("noteId"), "date": t.get("date"), "location": t.get("location")}
        rows.append(dict(base, comment_id=t.get("id"), parent_id=None, depth=0,
                         author=t.get("author"), content=t.get("content"),
                         likes=t.get("likes") or 0, images=t.get("images") or 0,
                         is_author=bool(t.get("is_author"))))
        for r in t.get("rendered_replies") or []:
            rows.append(dict(base, comment_id=r.get("id"), parent_id=t.get("id"), depth=1,
                             author=r.get("author"), content=r.get("content"),
                             likes=r.get("likes") or 0, images=r.get("images") or 0,
                             is_author=bool(r.get("is_author"))))
    return rows


def preview_token(title: str, body: str) -> str:
    """Short fingerprint of the exact content shown in the preview."""
    raw = (title or "").strip() + "\n" + (body or "").strip()
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def _as_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def publish_ready(dom: dict) -> tuple[bool, list[str]]:
    """Check the publish form against explicit, probe-issued DOM facts.

    The dict must come from the standard probe (probe_version >= 1), not be
    hand-written. Required keys: probe_version, page_url, title, body, images,
    uploading, publish_enabled, publish_visible, button_text, errors.
    """
    dom = dom or {}
    title = (dom.get("title") or "").strip()
    body = (dom.get("body") or "").strip()
    checks = {
        "probe_version": int(dom.get("probe_version") or 0) >= 1,
        "page_url": "creator.xiaohongshu.com/publish" in (dom.get("page_url") or ""),
        "title": bool(title) and title != PLACEHOLDER_TITLE,
        "body": len(body) >= 2 and body != PLACEHOLDER_BODY,
        "image": int(dom.get("images") or 0) >= 1,
        "no_uploading": not _as_bool(dom.get("uploading")),
        "button_enabled": dom.get("publish_enabled") is True,
        "button_visible": dom.get("publish_visible") is True,
        "button_text": (dom.get("button_text") or "").strip() == "发布",
        "no_errors": dom.get("errors") in (None, [], "", "false", "False"),
    }
    missing = [k for k, ok in checks.items() if not ok]
    return all(checks.values()), missing


def publish_confirmed(
    user_text: str,
    preview_shown: bool,
    *,
    preview_ts: Optional[float] = None,
    confirm_ts: Optional[float] = None,
    shown_token: Optional[str] = None,
    expected_token: Optional[str] = None,
) -> bool:
    """Exact confirmation only.

    Rejects negation/questions ("先不要确认发布", "确认一下…先别发"), requires the
    confirmation to come after the preview, and optionally binds it to the
    content fingerprint that was shown.
    """
    if not preview_shown:
        return False
    s = (user_text or "").strip()
    s = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s)
    if s not in CONFIRM_EXACT:
        return False
    if NEGATION_RE.search(s):
        return False
    if preview_ts is not None and confirm_ts is not None and confirm_ts < preview_ts:
        return False
    if expected_token is not None and shown_token != expected_token:
        return False
    return True


def content_token(dom: dict) -> str:
    return preview_token(dom.get("title") or "", dom.get("body") or "")


def check_publish_gate(
    dom: dict,
    user_text: str,
    preview_shown: bool,
    *,
    preview_ts: float,
    confirm_ts: float,
    shown_token: str,
    expected_token: str,
) -> None:
    """Single entry check. Raises before any click if the gate is not satisfied.

    Timestamps and both tokens are required: an opt-in check is not a gate.
    """
    ready, missing = publish_ready(dom)
    if not ready:
        raise ValueError(f"publish form not ready: {', '.join(missing)}")
    if preview_ts is None or confirm_ts is None:
        raise ValueError("preview and confirmation timestamps are required")
    if confirm_ts < preview_ts:
        raise ValueError("confirmation precedes the preview")
    if confirm_ts - preview_ts > 1800:
        raise ValueError("preview expired; show a fresh screenshot and reconfirm")
    if not publish_confirmed(user_text, preview_shown, preview_ts=preview_ts,
                            confirm_ts=confirm_ts, shown_token=shown_token,
                            expected_token=expected_token):
        raise ValueError("explicit user confirmation after preview is required")


def write_publish_receipt(path: str | Path, dom: dict, user_text: str, preview_shown: bool,
                          *, preview_ts: float, confirm_ts: float,
                          shown_token: str, expected_token: str) -> dict:
    """Run the gate and write a cross-process receipt for the click script."""
    check_publish_gate(dom, user_text, preview_shown, preview_ts=preview_ts,
                       confirm_ts=confirm_ts, shown_token=shown_token,
                       expected_token=expected_token)
    receipt = {
        "token": content_token(dom),
        "ts": time.time(),
        "page_url": dom.get("page_url", ""),
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(receipt))
    return receipt


def verify_publish_receipt(path: str | Path, dom: dict, max_age: float = 600) -> bool:
    """The click script must call this first. Missing/expired/changed = refuse."""
    p = Path(path)
    if not p.exists():
        raise ValueError("publish receipt missing; run the gate first")
    receipt = json.loads(p.read_text())
    if time.time() - receipt.get("ts", 0) > max_age:
        raise ValueError("publish receipt expired")
    if receipt.get("token") != content_token(dom):
        raise ValueError("content changed after the gate")
    if receipt.get("page_url") and dom.get("page_url") and receipt["page_url"] != dom["page_url"]:
        raise ValueError("publish receipt is for a different page")
    return True


def may_retry_publish(published: bool, note_manager_checked: bool, note_manager_has_title: bool) -> bool:
    """Unknown means no. Retry only after an explicit duplicate check."""
    return (not published) and bool(note_manager_checked) and not note_manager_has_title


# --- classification ---------------------------------------------------------

def _count_cards(snapshot: str) -> int:
    return len(set(NOTE_ID_RE.findall(snapshot)))


def _captcha_action(count: int) -> str:
    if count >= 3:
        return "Third captcha within 24h: stop all automation >=7 days (L3)."
    if count == 2:
        return "Second captcha within 24h: stop automation for today; manual only."
    return ACTIONS["S5_CAPTCHA"]


def classify(
    snapshot: str = "",
    url: str = "",
    body_text: str = "",
    *,
    dom: Optional[dict] = None,
    prior_state: Optional[str] = None,
    card_count: Optional[int] = None,
    notice_text: str = "",
    captcha_count: Optional[int] = None,
) -> StateResult:
    """Classify the current Xiaohongshu page.

    Risk text is read from page-level notices (`notice_text` / `dom.notice`)
    and, only when there is no note container AND no feed cards (or the URL is
    a note), from the first lines of the page. A note body or card title is
    never scanned for rate/account text.

    Order: captcha > account penalty > site rate > page limit > login >
    published > publish/draft > note > search > home.
    """
    snap = snapshot or ""
    text = snap + "\n" + (body_text or "")
    signals: list[str] = []
    dom = dom or {}
    cards = card_count if card_count is not None else _count_cards(snap)

    note_path = NOTE_PATH_RE.search(url)
    is_note = bool(note_path) and "/search_result?" not in url and "/search_result_ai" not in url
    notice = notice_text or dom.get("notice_text") or dom.get("notice") or ""

    note_container = dom.get("note_container")
    if note_container is None:
        note_container = bool(
            COMMENT_RE.search(snap)
            or EXPAND_REPLIES_RE.search(snap)
            or re.search(r"note-content|note-detail|noteContainer|note-scroller", snap)
        )
    body_head = "\n".join((body_text or snap).splitlines()[:40])
    # Never scan a feed with cards: card titles can contain "账号异常" as content.
    scan_body = (not note_container) and (cards == 0 or is_note)
    risk = notice if (is_note and note_container) else (notice or (body_head if scan_body else ""))

    n = int(captcha_count if captcha_count is not None else dom.get("captcha_count") or 1)
    if dom.get("captcha") or CAPTCHA_SNAP_RE.search(snap):
        return StateResult("S5_CAPTCHA", "high", [f"captcha_count={n}"], _captcha_action(n))
    if CAPTCHA_RE.search(risk):
        return StateResult("S5_CAPTCHA", "high", ["captcha notice", f"captcha_count={n}"], _captcha_action(n))

    if dom.get("account_penalty") is True or dom.get("rate_scope") == "account" or ACCOUNT_RE.search(risk):
        return StateResult("S4_ACCOUNT_PENALTY", "high", ["account penalty"], ACTIONS["S4_ACCOUNT_PENALTY"])
    if dom.get("rate_scope") == "site" or SITE_RATE_RE.search(risk):
        return StateResult("S4_RATE_LIMITED", "high", ["site rate-limit"], ACTIONS["S4_RATE_LIMITED"])
    if dom.get("rate") is True or dom.get("rate_scope") == "page" or PAGE_LIMIT_RE.search(risk):
        return StateResult("S4_PAGE_LIMIT", "medium", ["page rate-limit"], ACTIONS["S4_PAGE_LIMIT"])
    if LOGIN_URL_RE.search(url) or LOGIN_RE.search(snap):
        prior_ok = prior_state in {"S1_HOME_OK", "S2_SEARCH_OK", "S7_NOTE_OK", "S9_COMMENTS_PARTIAL"}
        state = "S6_LOGIN_EXPIRED" if prior_ok else "S0_LOGIN_REQUIRED"
        return StateResult(state, "high", ["login marker"], ACTIONS[state])

    if LOAD_ERROR_RE.search(risk) and cards == 0 and not COMMENT_RE.search(risk):
        return StateResult("S20_LOAD_ERROR", "medium", ["load error"], ACTIONS["S20_LOAD_ERROR"])
    if dom.get("soft") is True or SOFT_NOTICE_RE.search(risk):
        return StateResult("S4_SOFT_NOTICE", "medium", ["soft notice"], ACTIONS["S4_SOFT_NOTICE"])

    if "published=true" in url:
        return StateResult("S14_PUBLISHED", "high", ["published=true"], ACTIONS["S14_PUBLISHED"])

    if "creator.xiaohongshu.com/publish" in url:
        if dom.get("draft_panel_visible"):
            return StateResult("S15_DRAFT_BOX", "high", ["draft panel visible"], ACTIONS["S15_DRAFT_BOX"])
        ready, missing = publish_ready(dom) if dom else (False, ["dom facts not provided"])
        if ready:
            return StateResult("S13B_PUBLISH_READY", "high", ["publish assertions passed"], ACTIONS["S13B_PUBLISH_READY"])
        return StateResult("S13A_PUBLISH_FORM", "medium", [f"missing: {','.join(missing)}"], ACTIONS["S13A_PUBLISH_FORM"])

    if "草稿箱" in text and re.search(r"(图文|视频|长文|播客)笔记\(\d+\)", text):
        return StateResult("S15_DRAFT_BOX", "high", ["draft tabs"], ACTIONS["S15_DRAFT_BOX"])

    if is_note:
        if UNAVAILABLE_RE.search(text):
            return StateResult("S8_NOTE_UNAVAILABLE", "high", ["unavailable phrase"], ACTIONS["S8_NOTE_UNAVAILABLE"])
        m = COMMENT_RE.search(text)
        blocks = snap.count("xsec_source=pc_comment")
        if m:
            signals.append(f"comments={m.group(1)}")
        if EXPAND_REPLIES_RE.search(text):
            signals.append("expand replies present")
        if LOAD_MORE_COMMENTS_RE.search(text):
            signals.append("load_more_comments present")
        if OMITTED_RE.search(snap):
            signals.append("snapshot_omitted_below_fold")
        total = int(m.group(1)) if m else 0
        if (total > 8 and blocks <= 8) or EXPAND_REPLIES_RE.search(text):
            signals.append("comments_partial")
            return StateResult("S9_COMMENTS_PARTIAL", "medium", signals, ACTIONS["S9_COMMENTS_PARTIAL"])
        return StateResult("S7_NOTE_OK", "high", signals or ["note url"], ACTIONS["S7_NOTE_OK"])

    if "/search_result" in url:
        signals.append(f"cards={cards}")
        if cards == 0:
            if EMPTY_RE.search(text):
                return StateResult("S3_SEARCH_EMPTY", "medium", signals, ACTIONS["S3_SEARCH_EMPTY"])
            return StateResult("S20_LOAD_ERROR", "medium", signals, ACTIONS["S20_LOAD_ERROR"])
        conf = "high" if cards >= 6 else "medium"
        return StateResult("S2_SEARCH_OK", conf, signals, ACTIONS["S2_SEARCH_OK"])

    if "/explore" in url and 'name="我"' in text and not LOGIN_RE.search(snap):
        return StateResult("S1_HOME_OK", "high", ["home feed"], ACTIONS["S1_HOME_OK"])

    return StateResult("S_UNKNOWN", "low", [], ACTIONS["S_UNKNOWN"])


# --- budget -----------------------------------------------------------------

@dataclass
class Budget:
    """Conservative per-session budget. Times use monotonic seconds."""

    max_searches: int = 2
    max_notes: int = 3
    max_minutes: float = 15.0
    max_expansions: int = 2
    max_comment_pages: int = 2
    search_gap: tuple[int, int] = (60, 120)
    note_gap: tuple[int, int] = (20, 60)
    searches: int = 0
    notes: int = 0
    expansions: int = 0
    comment_pages: int = 0
    started: float = field(default_factory=time.monotonic)
    last_search: Optional[float] = None
    last_note: Optional[float] = None
    last_expansion: Optional[float] = None
    last_comment_page: Optional[float] = None
    next_search_gap: Optional[int] = None
    next_note_gap: Optional[int] = None

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def _gap_ok(self, last: Optional[float], target: Optional[int], gap: tuple[int, int]) -> tuple[bool, str]:
        if last is None:
            return True, "first action"
        need = target if target is not None else gap[0]
        waited = time.monotonic() - last
        if waited < need:
            return False, f"wait {int(need - waited)}s more"
        return True, "ok"

    def can_search(self) -> tuple[bool, str]:
        if self.searches >= self.max_searches:
            return False, "search budget exhausted"
        if self.elapsed() > self.max_minutes * 60:
            return False, "session time exhausted"
        return self._gap_ok(self.last_search, self.next_search_gap, self.search_gap)

    def can_open_note(self) -> tuple[bool, str]:
        if self.notes >= self.max_notes:
            return False, "note budget exhausted"
        if self.elapsed() > self.max_minutes * 60:
            return False, "session time exhausted"
        return self._gap_ok(self.last_note, self.next_note_gap, self.note_gap)

    def can_expand(self) -> tuple[bool, str]:
        if self.expansions >= self.max_expansions:
            return False, "expansion budget exhausted"
        if self.elapsed() > self.max_minutes * 60:
            return False, "session time exhausted"
        if self.last_expansion is not None and time.monotonic() - self.last_expansion < 20:
            return False, "expansion too soon after the previous expansion"
        return True, "ok"

    def can_page_comments(self) -> tuple[bool, str]:
        if self.comment_pages >= self.max_comment_pages:
            return False, "comment page budget exhausted"
        if self.elapsed() > self.max_minutes * 60:
            return False, "session time exhausted"
        if self.last_comment_page is not None and time.monotonic() - self.last_comment_page < 10:
            return False, "comment page too soon after the previous page"
        return True, "ok"

    def record_search(self) -> None:
        self.searches += 1
        self.last_search = time.monotonic()
        self.next_search_gap = random.randint(*self.search_gap)

    def record_note(self) -> None:
        self.notes += 1
        self.last_note = time.monotonic()
        self.next_note_gap = random.randint(*self.note_gap)

    def record_expansion(self) -> None:
        self.expansions += 1
        self.last_expansion = time.monotonic()

    def record_comment_page(self) -> None:
        self.comment_pages += 1
        self.last_comment_page = time.monotonic()

    def suggest_wait(self, kind: str = "search") -> int:
        gap = self.search_gap if kind == "search" else self.note_gap
        return random.randint(*gap)

    def status(self) -> dict:
        return {
            "searches": f"{self.searches}/{self.max_searches}",
            "notes": f"{self.notes}/{self.max_notes}",
            "expansions": f"{self.expansions}/{self.max_expansions}",
            "comment_pages": f"{self.comment_pages}/{self.max_comment_pages}",
            "elapsed_min": round(self.elapsed() / 60, 1),
            "can_search": self.can_search(),
            "can_open_note": self.can_open_note(),
            "can_expand": self.can_expand(),
            "can_page_comments": self.can_page_comments(),
        }


class KeywordLedger:
    """Append-only JSONL ledger for 24h keyword dedupe."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _rows(self) -> list[dict]:
        if not self.path.exists():
            return []
        rows = []
        for line in self.path.read_text().splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows

    def count(self, keyword: str, hours: float = 24) -> int:
        cutoff = time.time() - hours * 3600
        return sum(1 for r in self._rows() if r.get("keyword") == keyword and r.get("ts", 0) >= cutoff)

    def can_search(self, keyword: str, limit: int = 2, hours: float = 24) -> bool:
        return self.count(keyword, hours) < limit

    def record(self, keyword: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps({"keyword": keyword, "ts": time.time()}, ensure_ascii=False) + "\n")


class CaptchaLog:
    """JSONL log for captcha escalation (1 human / 2 stop today / 3 stop 7 days)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def count(self, hours: float = 24) -> int:
        if not self.path.exists():
            return 0
        cutoff = time.time() - hours * 3600
        n = 0
        for line in self.path.read_text().splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("ts", 0) >= cutoff:
                n += 1
        return n

    def record(self) -> int:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps({"ts": time.time()}) + "\n")
        return self.count()

    def action(self) -> str:
        return _captcha_action(self.count() or 1)


class PublishLog:
    """JSONL log for publish frequency. Daily limit and topic gap are separate."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def rows(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text().splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return out

    def can_publish_daily(self, per_day: int = 1) -> tuple[bool, str]:
        now = time.time()
        today = [r for r in self.rows() if now - r.get("ts", 0) < 86400]
        if len(today) >= per_day:
            return False, "daily publish limit reached"
        return True, "ok"

    def can_publish_topic(self, title: str, hours: float = 8) -> tuple[bool, str]:
        now = time.time()
        for r in reversed(self.rows()):
            if r.get("title") == title and now - r.get("ts", 0) < hours * 3600:
                return False, f"same topic within {hours:g}h"
        return True, "ok"

    def can_publish(self, title: str | None = None, min_hours: float = 8, per_day: int = 1) -> tuple[bool, str]:
        ok, msg = self.can_publish_daily(per_day)
        if not ok:
            return ok, msg
        if title:
            return self.can_publish_topic(title, min_hours)
        return True, "ok"

    def record(self, title: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps({"title": title, "ts": time.time()}, ensure_ascii=False) + "\n")


# --- snapshot parsing -------------------------------------------------------

def extract_note_links(snapshot: str) -> list[dict]:
    """Extract unique (ref, url, title) note cards from a search snapshot.

    Prefers the ref on the titled anchor (loc=role:link[name=...]) over the
    image-wrapper anchor, and dedupes by note id.
    """
    lines = snapshot.splitlines()
    best: dict[str, dict] = {}
    for i, line in enumerate(lines):
        m = NOTE_LINK_RE.search(line)
        if not m:
            continue
        ref, url = m.group(1), m.group(2).rstrip(".,;")
        if url.startswith("/"):
            url = "https://www.xiaohongshu.com" + url
        note_id_m = NOTE_ID_RE.search(url)
        if not note_id_m:
            continue
        note_id = note_id_m.group(1)
        base_indent = len(line) - len(line.lstrip())
        title = ""
        same = re.search(r'loc=role:link\[name="([^"]+)"\]', line)
        if same:
            title = same.group(1)
        if not title:
            for j in range(i + 1, min(i + 14, len(lines))):
                s = lines[j]
                if s.strip().startswith("anchor") and (len(s) - len(s.lstrip())) <= base_indent:
                    break
                lm = re.search(r'loc=role:link\[name="([^"]+)"\]', s)
                if lm and (note_id in s or "/user/profile/" not in s):
                    title = lm.group(1)
                    break
                tm = re.match(r'\s*text "(.*)"\s*$', s)
                if tm:
                    cand = tm.group(1).strip()
                    if cand and not cand.isdigit() and not re.fullmatch(r"\d+(\.\d+)?万?", cand) \
                            and not re.fullmatch(r"\d{2}-\d{2}", cand):
                        title = cand
                        break
        cand = {"ref": ref, "url": url, "title": title, "note_id": note_id, "self_titled": bool(same)}
        prev = best.get(note_id)
        if prev is None or (cand["self_titled"] and not prev.get("self_titled")) \
                or (not prev["title"] and cand["title"]):
            best[note_id] = cand
    out = []
    for row in best.values():
        row = dict(row)
        row.pop("self_titled", None)
        out.append(row)
    return out
