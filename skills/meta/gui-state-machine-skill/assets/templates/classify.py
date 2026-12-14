"""Skeleton for a GUI state-machine classifier and write gate.

Requires Python >= 3.10. This template is site-agnostic; replace the SITE
CONFIG block. Selectors that must run in the browser live in probe.js; text
and URL patterns live here, in one place. Every generated skill must add its
own tests; this template ships a smoke test only.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path

# ===== SITE CONFIG: replace this block for each site =====
SUBMIT_TEXT = "发布"
CONFIRM_RAW = {"确认发布", "发布吧", "发吧"}

ACCOUNT_RE = re.compile(r"账号异常|账号受限|身份异常")
SITE_RE = re.compile(r"访问频繁|访问频次异常|请求过于频繁")
PAGE_RE = re.compile(r"操作频繁")
SOFT_RE = re.compile(r"请稍后再试")
TRANSPORT_RE = re.compile(
    r"ERR_NETWORK_CHANGED|ERR_INTERNET_DISCONNECTED|ERR_NAME_NOT_RESOLVED|ERR_CONNECTION_|ERR_PROXY_"
)
TRANSPORT_NOTICE_RE = re.compile(r"网络开小差|网络连接失败|网络不可用|网络异常")
EMPTY_RE = re.compile(r"暂无搜索结果|没有找到相关|no results", re.I)
LOGIN_DOM_RE = re.compile(r"button[^\n]*name=[\"']登录")
LOGIN_TEXT_RE = re.compile(r"^(登录|Log in|Sign in)$", re.I)
UPLOADING_RE = re.compile(r"上传中|处理中")
CAPTCHA_STRUCT_RE = re.compile(r"iframe[^\n]*captcha|id=[\"']captcha", re.I)

CARD_RE = re.compile(r"/(?:detail|item|note)/([A-Za-z0-9_-]{6,})")
URL_PATTERNS = {
    "login": re.compile(r"/login|/passport|passport\."),
    "published": re.compile(r"published=true|success"),
    "write": re.compile(r"/write|/publish|/create"),
    "detail": re.compile(r"/detail|/item|/note/"),
    "search": re.compile(r"/search"),
}
PLACEHOLDER_TITLE = {"填写标题", "请输入标题", "title"}
PLACEHOLDER_BODY = {"填写正文", "请输入正文", "body"}
POLICY = {
    "page_limit_minutes": 30,
    "site_limit_hours": 6,
    "account_days": 7,
    "max_cards": 3,
}
# =========================================================

REQUIRED_PROBE = {"probe_version", "url", "cards", "notice", "online", "load_error"}
PUBLISH_PROBE = {"page_url", "title", "body", "image_ids", "images",
                 "upload_text", "publish_enabled", "publish_visible",
                 "button_text", "errors"}


def _norm(text: str) -> str:
    """NFKC + casefold; keep letters/digits, drop spaces and punctuation."""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text or "").casefold())


CONFIRM_EXACT = {_norm(x) for x in CONFIRM_RAW}


@dataclass
class StateResult:
    state: str
    confidence: str          # high | medium | low
    signals: list[str]
    action: str


def validate_probe(dom: dict, *, require_publish: bool = False) -> None:
    """Raise if the adapter omitted a required fact. Do not guess missing keys."""
    required = set(REQUIRED_PROBE)
    if require_publish:
        required |= PUBLISH_PROBE
    missing = sorted(required - set(dom))
    if missing:
        raise ValueError(f"probe missing keys: {', '.join(missing)}")


def _card_count(dom: dict, snapshot: str) -> int:
    if dom.get("cards") is not None:
        return int(dom["cards"])
    links = dom.get("card_links") or []
    if links:
        return len(set(CARD_RE.findall("\n".join(str(x) for x in links))))
    return len(set(CARD_RE.findall(snapshot)))


def classify(snapshot: str = "", url: str = "", *, dom: dict | None = None,
             prior_state: str | None = None, notice_text: str = "",
             card_count: int | None = None,
             captcha_count: int | None = None,
             slow: bool = False,
             input_error: bool = False) -> StateResult:
    """Pure classifier: facts in, state out. No browser calls, no sleeps."""
    if input_error:
        return StateResult("S_INPUT_INVALID", "high", ["resolver failure"],
                           "ask the user; do not guess an id or bulk-open links")
    snap = snapshot or ""
    dom = dom or {}
    url = url or dom.get("url", "")
    notice = notice_text or dom.get("notice") or ""
    if dom.get("probe_version") == 1:
        try:
            validate_probe(dom, require_publish=bool(dom.get("write_form")))
        except ValueError as e:
            state = "S_WRITE_FORM" if dom.get("write_form") else "S_UNKNOWN"
            return StateResult(state, "high" if state == "S_WRITE_FORM" else "low",
                               [str(e)], "fix the probe; do not submit or write")
    cards = card_count if card_count is not None else _card_count(dom, snap)

    # 0. Environment/transport before any platform state.
    load_error = str(dom.get("load_error") or "")
    if slow:
        return StateResult("S_SLOW", "medium", ["caller timeout flag"],
                           "wait once, then re-probe; do not arm a cooldown")
    if dom.get("online") is False or TRANSPORT_RE.search(load_error):
        return StateResult("S_TRANSPORT", "high",
                           [f"online={dom.get('online')}", f"load_error={load_error}"],
                           "pause; check connectivity, reload once, retry once; do not arm a cooldown")
    if TRANSPORT_NOTICE_RE.search(notice):
        return StateResult("S_TRANSPORT", "medium", [f"transport notice: {notice}"],
                           "check connectivity before treating this as a platform notice")

    # 1. Hard blockers: structural/probe facts and page-level notices only.
    n = int(captcha_count if captcha_count is not None
            else (dom["captcha_count"] if dom.get("captcha_count") is not None else 1))
    if dom.get("captcha") is True or CAPTCHA_STRUCT_RE.search(snap):
        return StateResult("S_CAPTCHA", "high", [f"captcha_count={n}"],
                           "hand off; do not script the challenge")
    if ACCOUNT_RE.search(notice):
        return StateResult("S_ACCOUNT_PENALTY", "high", ["account penalty"],
                           f"stop automation >= {POLICY['account_days']} days; manual review")
    if SITE_RE.search(notice):
        return StateResult("S_SITE_LIMIT", "high", ["site rate-limit"],
                           f"stop >= {POLICY['site_limit_hours']}h; no cookie/IP/account changes")
    if PAGE_RE.search(notice):
        return StateResult("S_PAGE_LIMIT", "high", ["page rate-limit"],
                           f"stop {POLICY['page_limit_minutes']} min; one read-only probe")

    # 2. Login and soft notices.
    login_text = any(LOGIN_TEXT_RE.search(str(x)) for x in (dom.get("login_labels") or []))
    if URL_PATTERNS["login"].search(url) or login_text or LOGIN_DOM_RE.search(snap):
        state = "S_LOGIN_EXPIRED" if prior_state else "S_LOGIN"
        return StateResult(state, "high", ["login marker"], "hand off; wait for the user")
    if SOFT_RE.search(notice):
        return StateResult("S_SOFT_NOTICE", "medium", ["soft notice"],
                           "wait 30-60s; one re-probe")

    # 3. Published.
    if URL_PATTERNS["published"].search(url):
        return StateResult("S_PUBLISHED", "high", ["published marker"],
                           "open the manager; verify a duplicate before any retry")

    # 4. Write states before detail: a write URL may also contain a detail container.
    if URL_PATTERNS["write"].search(url) or dom.get("write_form") is True:
        ready, missing = publish_ready(dom)
        if ready:
            return StateResult("S_WRITE_READY", "high", ["all publish assertions pass"],
                               "preview + explicit confirmation + write receipt")
        return StateResult("S_WRITE_FORM", "high", [f"missing={missing}"],
                           "fill title/body/image; do not click submit")

    # 5. Detail, then feed.
    if URL_PATTERNS["detail"].search(url) or dom.get("note_container") is True:
        return StateResult("S_DETAIL", "high", ["detail container"],
                           "snapshot full page; expand replies once")

    if URL_PATTERNS["search"].search(url):
        if cards:
            return StateResult("S_SEARCH", "high" if cards >= 6 else "medium",
                               [f"cards={cards}"],
                               f"open <= {POLICY['max_cards']} cards; read first 2-3 screens")
        if EMPTY_RE.search(snap):
            return StateResult("S_EMPTY", "high", ["empty marker"],
                               "change keyword or sort once")
        return StateResult("S_LOAD_ERROR", "medium", ["no cards, no empty marker"],
                           "re-probe once; do not switch keyword")

    if dom.get("home") is True:
        return StateResult("S_ENTRY", "high", ["home marker"], "warm up, then search")

    return StateResult("S_UNKNOWN", "low", ["no known state"],
                       "full-page snapshot; ask or stop; no write")


def check_record(body: str, *, page_text: str | None = None,
                 cap: int | None = None, marker: str = "") -> tuple[str, list[str]]:
    """Return (R_*, evidence) for a fetched record. Never infer from HTTP 200.

    page_text: rendered body text, when the adapter can read it.
    cap/marker: the documented interface cap and truncation marker string.
    Empty or short bodies are partial, not complete.
    """
    body = (body or "").strip()
    evidence = [f"len={len(body)}"]
    if marker and marker in body:
        return "R_PARTIAL", evidence + [f"marker={marker!r}"]
    if page_text is not None:
        page = (page_text or "").strip()
        evidence.append(f"page_len={len(page)}")
        if len(body) + 10 < len(page):
            return "R_PARTIAL", evidence + ["body shorter than rendered page"]
    if cap is not None and len(body) >= cap:
        return "R_PARTIAL", evidence + [f"at cap={cap}"]
    if not body:
        return "R_PARTIAL", evidence + ["empty body"]
    return "R_COMPLETE", evidence


def publish_ready(dom: dict) -> tuple[bool, list[str]]:
    """All assertions must be literal probe facts. Missing = not ready."""
    try:
        validate_probe(dom, require_publish=True)
    except ValueError as e:
        return False, [str(e)]
    image_ids = dom.get("image_ids") or []
    checks = {
        "probe_version": dom.get("probe_version") == 1,
        "page_url": bool(dom.get("page_url")),
        "title": bool((dom.get("title") or "").strip())
                 and (dom.get("title") or "").strip().lower() not in PLACEHOLDER_TITLE,
        "body": len((dom.get("body") or "").strip()) >= 2
                and (dom.get("body") or "").strip().lower() not in PLACEHOLDER_BODY,
        "images": bool(image_ids),  # pass image src/hash, not just a count
        "not_uploading": not UPLOADING_RE.search(dom.get("upload_text") or ""),
        "button_enabled": dom.get("publish_enabled") is True,
        "button_visible": dom.get("publish_visible") is True,
        "button_text": (dom.get("button_text") or "").strip() == SUBMIT_TEXT,
        "errors": "errors" in dom and dom["errors"] in ([], "", "false", "False"),
    }
    missing = [k for k, ok in checks.items() if not ok]
    return (not missing, missing)


def preview_token(title: str, body: str, image_ids=()) -> str:
    """Fingerprint the exact preview, including image identity when available."""
    imgs = "\n".join(sorted(str(x) for x in image_ids))
    raw = (title or "").strip() + "\n" + (body or "").strip() + "\n" + imgs
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def publish_confirmed(user_text: str, preview_shown: bool, *, preview_ts: float | None = None,
                      confirm_ts: float | None = None, shown_token: str | None = None,
                      expected_token: str | None = None) -> bool:
    if not preview_shown:
        return False
    if _norm(user_text) not in CONFIRM_EXACT:
        return False
    if preview_ts is not None and confirm_ts is not None:
        if confirm_ts < preview_ts or confirm_ts - preview_ts > 1800:
            return False
    if shown_token is not None and expected_token is not None:
        if shown_token != expected_token:
            return False
    return True


def check_publish_gate(dom: dict, user_text: str, preview_shown: bool, *,
                       preview_ts: float, confirm_ts: float,
                       shown_token: str, expected_token: str) -> None:
    """Raise before any click. Timestamps and tokens are required, not opt-in."""
    ok, missing = publish_ready(dom)
    if not ok:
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
        raise ValueError("explicit confirmation after the preview is required")


def write_receipt(path: str | Path, dom: dict, user_text: str, preview_shown: bool, *,
                  preview_ts: float, confirm_ts: float,
                  shown_token: str, expected_token: str) -> dict:
    check_publish_gate(dom, user_text, preview_shown, preview_ts=preview_ts,
                       confirm_ts=confirm_ts, shown_token=shown_token,
                       expected_token=expected_token)
    receipt = {
        "token": preview_token(dom.get("title", ""), dom.get("body", ""),
                               dom.get("image_ids") or []),
        "ts": time.time(),
        "page_url": dom.get("page_url", ""),
        "used": False,
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(receipt), encoding="utf-8")
    os.replace(tmp, p)
    return receipt


def verify_receipt(path: str | Path, *, token: str, page_url: str,
                   max_age: float = 600) -> bool:
    """Consume a receipt. Missing, expired, changed, wrong page, or used = refuse."""
    p = Path(path)
    if not p.exists():
        raise ValueError("receipt missing")
    receipt = json.loads(p.read_text(encoding="utf-8"))
    if receipt.get("used") is True:
        raise ValueError("receipt already used")
    if time.time() - receipt.get("ts", 0) > max_age:
        raise ValueError("receipt expired")
    if receipt.get("token") != token:
        raise ValueError("content changed")
    if not page_url or receipt.get("page_url") != page_url:
        raise ValueError("receipt is for a different page")
    receipt["used"] = True
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(receipt), encoding="utf-8")
    os.replace(tmp, p)
    return True


class Budget:
    """Budget that can persist across processes. Pass `path` to persist."""

    def __init__(self, path: str | Path | None = None, max_minutes: int = 15,
                 max_searches: int = 2, max_opens: int = 3,
                 max_expands: int = 2, max_writes: int = 1):
        self.path = Path(path) if path else None
        self.started = time.time()
        self.max_minutes = max_minutes
        self.max_searches = max_searches
        self.max_opens = max_opens
        self.max_expands = max_expands
        self.max_writes = max_writes
        self.searches = self.opens = self.expands = self.writes = 0
        if self.path and self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.started = data.get("started", self.started)
            self.searches = data.get("searches", 0)
            self.opens = data.get("opens", 0)
            self.expands = data.get("expands", 0)
            self.writes = data.get("writes", 0)

    def _save(self) -> None:
        if not self.path:
            return
        data = {"started": self.started, "searches": self.searches,
                "opens": self.opens, "expands": self.expands, "writes": self.writes}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, self.path)

    def elapsed(self) -> float:
        return time.time() - self.started

    def _time_ok(self) -> tuple[bool, str]:
        if self.elapsed() > self.max_minutes * 60:
            return False, "session time exhausted"
        return True, "ok"

    def can_search(self) -> tuple[bool, str]:
        ok, msg = self._time_ok()
        if not ok:
            return ok, msg
        if self.searches >= self.max_searches:
            return False, "search budget exhausted"
        return True, "ok"

    def record_search(self) -> None:
        self.searches += 1
        self._save()

    def can_open(self) -> tuple[bool, str]:
        ok, msg = self._time_ok()
        if not ok:
            return ok, msg
        if self.opens >= self.max_opens:
            return False, "open budget exhausted"
        return True, "ok"

    def record_open(self) -> None:
        self.opens += 1
        self._save()

    def can_expand(self) -> tuple[bool, str]:
        ok, msg = self._time_ok()
        if not ok:
            return ok, msg
        if self.expands >= self.max_expands:
            return False, "expand budget exhausted"
        return True, "ok"

    def record_expand(self) -> None:
        self.expands += 1
        self._save()

    def can_write(self) -> tuple[bool, str]:
        ok, msg = self._time_ok()
        if not ok:
            return ok, msg
        if self.writes >= self.max_writes:
            return False, "write budget exhausted"
        return True, "ok"

    def record_write(self) -> None:
        self.writes += 1
        self._save()


class SingleFlight:
    """One action at a time. A stale lock is crash recovery, not a guarantee."""

    def __init__(self, path: str | Path, stale: float = 300):
        self.path = Path(path)
        self.stale = stale

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(time.time()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    age = time.time() - self.path.stat().st_mtime
                except FileNotFoundError:
                    continue
                if age > self.stale:
                    self.path.unlink(missing_ok=True)
                    continue
                raise RuntimeError("another action holds the single-flight lock")
        raise RuntimeError("could not acquire the single-flight lock")

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)
        return False


class CaptchaLog:
    """Persist captcha timestamps so escalation is not left to memory."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _rows(self) -> list[float]:
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(float(line))
            except ValueError:
                continue
        return out

    def record(self, ts: float | None = None) -> int:
        ts = time.time() if ts is None else ts
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(f"{ts}\n")
        return self.count_24h()

    def count_24h(self) -> int:
        cutoff = time.time() - 86400
        return sum(1 for ts in self._rows() if ts >= cutoff)


class StateStore:
    """Persist prior_state and other small facts across processes."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> dict:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def get(self, key: str, default=None):
        return self.load().get(key, default)

    def set(self, key: str, value) -> None:
        data = self.load()
        data[key] = value
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, self.path)
