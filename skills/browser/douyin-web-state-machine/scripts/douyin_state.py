"""Pure helpers for the Douyin web state machine.

No browser imports. Feed in a probe dict (from scripts/probe.js) and get a
state decision; the browser adapter lives in references/operations.md.

Verified against douyin.com on 2026-12-10. See references/api.md for the
endpoint evidence and caveats.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlparse

# --- SITE CONFIG: URL and text patterns live only here -----------------------

VIDEO_URL_RE = re.compile(r"^https?://(?:www\.)?douyin\.com/video/(\d+)")
NOTE_URL_RE = re.compile(r"^https?://(?:www\.)?douyin\.com/note/(\d+)")
SHARE_VIDEO_RE = re.compile(r"^https?://(?:www\.|m\.)?(?:douyin\.com|iesdouyin\.com)/share/video/(\d+)")
SHARE_NOTE_RE = re.compile(r"^https?://(?:www\.|m\.)?(?:douyin\.com|iesdouyin\.com)/share/note/(\d+)")
SHARE_FORWARD_RE = re.compile(r"^https?://(?:www\.)?douyin\.com/share/forward/(\d+)")
SHORT_URL_RE = re.compile(r"^https?://v\.douyin\.com/([A-Za-z0-9_-]+)(?:[/?#]|$)")
MODAL_ID_RE = re.compile(r"[?&]modal_id=(\d+)")
SEARCH_URL_RE = re.compile(r"^https?://(?:www\.)?douyin\.com/search/")
SELF_URL_RE = re.compile(r"^https?://(?:www\.)?douyin\.com/user/self")
HOME_URL_RE = re.compile(r"^https?://(?:www\.)?douyin\.com/(?:jingxuan|\?recommend=1)(?:[?#]|$)")

CAPTCHA_TEXT_RE = re.compile(r"请完成下列验证|拖动滑块|安全验证|验证码中间页|完成验证")
RATE_TEXT_RE = re.compile(r"访问频繁|操作频繁|请求过于频繁|访问频次异常|请稍后再试")
LOGIN_LABEL_RE = re.compile(r"^(登录|注册|扫码登录|手机号登录)$")
LOADING_RE = re.compile(r"视频数据加载中|数据加载中")
UNAVAILABLE_RE = re.compile(r"视频不存在|视频已删除|作品已删除|该视频无法播放|当前内容无法观看")
LOAD_ERROR_RE = re.compile(r"加载失败|网络错误|出错了|请重试")
EMPTY_SEARCH_RE = re.compile(r"暂无搜索结果|没有找到相关|无相关结果")
FAV_FOLDER_MARK_RE = re.compile(r"新建收藏夹")
FAV_FOLDER_OPEN_RE = re.compile(r"添加视频")
FAV_FOLDER_BACK_RE = re.compile(r"返回")
FAV_END_RE = re.compile(r"暂时没有更多了|没有更多了")

SEARCH_TABS = {"综合", "视频", "用户", "直播"}

# Verified minimal query sets (2026-12-10). See references/api.md.
DETAIL_PATH = "/aweme/v1/web/aweme/detail/"
COMMENT_PATH = "/aweme/v1/web/comment/list/"

DETAIL_COMMON = {
    "device_platform": "webapp",
    "aid": "6383",
    "channel": "channel_pc_web",
    "request_source": "600",
    "origin_type": "video_page",
    "update_version_code": "1704",
}

DOWNLOAD_HEADERS = {
    "Referer": "https://www.douyin.com/",
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
    ),
}

# --- states -----------------------------------------------------------------

STATES = {
    "S0_LOGIN_REQUIRED",
    "S1_HOME_OK",
    "S2_SEARCH_OK",
    "S3_SEARCH_EMPTY",
    "S4_VIDEO_LOADING",
    "S5_VIDEO_PAGE_OK",
    "S6_VIDEO_MODAL_OK",
    "S7_COMMENTS_OPEN",
    "S8_RATE_LIMITED",
    "S9_CAPTCHA",
    "S10_VIDEO_UNAVAILABLE",
    "S11_FAVORITES_FOLDERS",
    "S12_FAVORITES_VIDEOS",
    "S13_FOLDER_OPEN",
    "S14_LOAD_ERROR",
    "S15_NOTE_DETAIL_OK",
    "S16_NOTE_UNAVAILABLE",
    "S_UNKNOWN",
}

ACTIONS = {
    "S0_LOGIN_REQUIRED": "Stop. handOff() and ask the user to log in. Never automate login.",
    "S1_HOME_OK": "Read data-aweme-id values, or use the search box. Warm up before bulk work.",
    "S2_SEARCH_OK": "Open one result card; never scrape the virtualized card list directly.",
    "S3_SEARCH_EMPTY": "Confirmed empty. Change keyword once, then stop.",
    "S4_VIDEO_LOADING": "Wait for [data-e2e=video-detail] with a bounded wait, then re-probe once.",
    "S5_VIDEO_PAGE_OK": "Read detail JSON with fetchJson (page.evaluate fetch), then download or read comments if asked.",
    "S6_VIDEO_MODAL_OK": "Extract modal_id, then goto /video/<id> before any API read.",
    "S7_COMMENTS_OPEN": "Read comment pages with cursor/has_more; video download is still allowed.",
    "S8_RATE_LIMITED": "Stop. Do not retry the same URL; tell the user and wait.",
    "S9_CAPTCHA": "Stop. handOff() and let the user solve it. Never retry the same URL immediately.",
    "S10_VIDEO_UNAVAILABLE": "Record as unavailable and skip; do not retry.",
    "S11_FAVORITES_FOLDERS": "List folders with resolveFolder (collects/list API). Do not open a folder unless asked.",
    "S12_FAVORITES_VIDEOS": "Collect /video/<id> and /note/<id> links; split download paths by type.",
    "S13_FOLDER_OPEN": "Use collectFolder (collects/video/list API); DOM scrolling is fallback only.",
    "S14_LOAD_ERROR": "Do not treat as empty. Re-probe once, then stop.",
    "S15_NOTE_DETAIL_OK": "Fetch note detail JSON with origin_type=note_page, then download its images.",
    "S16_NOTE_UNAVAILABLE": "Record as unavailable and skip; do not retry.",
    "S_UNKNOWN": "Take a viewport screenshot and stop; do not guess a state.",
}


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


# --- classifier -------------------------------------------------------------

def _probe_get(probe: dict, key: str, default=None):
    value = probe.get(key, default)
    return default if value is None else value


def classify(probe: dict, *, prior_state: str | None = None) -> StateResult:
    """Classify one Douyin page probe.

    Precedence: captcha > rate limit > login > unavailable > loading >
    comments > video page > modal > favorites > search > home > unknown.

    Card titles and video descriptions are never scanned for penalty text;
    only page-level notices and page state are used.
    """
    p = probe or {}
    url = str(p.get("url") or "")
    body = str(p.get("body_text") or "")
    notice = str(p.get("notice_text") or "")
    raw_labels = p.get("login_labels") or p.get("buttons") or []
    login_labels = [x for x in raw_labels if LOGIN_LABEL_RE.match(str(x).strip())]
    has_login = p.get("has_user_login")
    captcha = p.get("captcha") or {}
    video = p.get("video") or {}
    comments = p.get("comments") or {}

    is_video_page = bool(VIDEO_URL_RE.search(url))
    is_note_page = bool(NOTE_URL_RE.search(url))
    modal_id = _modal_id(url) or str(p.get("modal_id") or "")

    # 1. Captcha: a visible challenge, not the always-present rmc-nocaptcha iframe.
    captcha_text = " ".join(str(captcha.get(k) or "") for k in ("text", "dialog_text"))
    if captcha.get("container") or CAPTCHA_TEXT_RE.search(captcha_text):
        return StateResult("S9_CAPTCHA", "high", ["captcha challenge visible"], ACTIONS["S9_CAPTCHA"])
    if notice and CAPTCHA_TEXT_RE.search(notice):
        return StateResult("S9_CAPTCHA", "high", ["captcha notice"], ACTIONS["S9_CAPTCHA"])

    # 2. Rate limit: only page-level notices, never card/video text.
    if notice and RATE_TEXT_RE.search(notice):
        return StateResult("S8_RATE_LIMITED", "high", ["rate-limit notice"], ACTIONS["S8_RATE_LIMITED"])

    # 3. Login: explicit logged-out state, or login chrome plus no login marker.
    if has_login is False:
        return StateResult("S0_LOGIN_REQUIRED", "high", ["HasUserLogin != 1"], ACTIONS["S0_LOGIN_REQUIRED"])
    if has_login is None and login_labels:
        return StateResult("S0_LOGIN_REQUIRED", "medium", ["login labels, login state unknown"], ACTIONS["S0_LOGIN_REQUIRED"])

    # 4. Page-level video/note problems.
    if is_note_page and body and UNAVAILABLE_RE.search(body):
        return StateResult("S16_NOTE_UNAVAILABLE", "medium", ["unavailable phrase"], ACTIONS["S16_NOTE_UNAVAILABLE"])
    if is_note_page and not body and video.get("detail"):
        return StateResult("S15_NOTE_DETAIL_OK", "medium", ["/note route"], ACTIONS["S15_NOTE_DETAIL_OK"])
    if is_note_page:
        return StateResult("S15_NOTE_DETAIL_OK", "medium", ["/note route"], ACTIONS["S15_NOTE_DETAIL_OK"])
    if is_video_page and (video.get("unavailable") or (body and UNAVAILABLE_RE.search(body))):
        return StateResult("S10_VIDEO_UNAVAILABLE", "medium", ["unavailable phrase"], ACTIONS["S10_VIDEO_UNAVAILABLE"])
    if is_video_page and not video.get("detail") and body and LOADING_RE.search(body):
        return StateResult("S4_VIDEO_LOADING", "high", ["loading phrase, no detail yet"], ACTIONS["S4_VIDEO_LOADING"])
    if is_video_page and not video.get("detail") and not video.get("player") and body and LOAD_ERROR_RE.search(body):
        return StateResult("S14_LOAD_ERROR", "medium", ["load-error phrase"], ACTIONS["S14_LOAD_ERROR"])

    # 5. Video surface. A rendered /video page outranks its inline comment list.
    if is_video_page and (video.get("detail") or video.get("player")):
        return StateResult("S5_VIDEO_PAGE_OK", "high", ["video-detail/player present"], ACTIONS["S5_VIDEO_PAGE_OK"])
    if comments.get("open") and (modal_id or p.get("modal") or is_video_page):
        return StateResult("S7_COMMENTS_OPEN", "high", ["comment list visible"], ACTIONS["S7_COMMENTS_OPEN"])
    if p.get("modal") or modal_id:
        return StateResult("S6_VIDEO_MODAL_OK", "high", ["modal container or modal_id"], ACTIONS["S6_VIDEO_MODAL_OK"])

    # 6. Self / favorites pages.
    if SELF_URL_RE.search(url):
        qs = parse_qs(urlparse(url).query)
        show_tab = (qs.get("showTab") or [""])[0]
        show_sub = (qs.get("showSubTab") or [""])[0]
        if show_tab == "favorite_collection" and show_sub == "favorite_folder":
            if FAV_FOLDER_OPEN_RE.search(body) and FAV_FOLDER_BACK_RE.search(body):
                return StateResult("S13_FOLDER_OPEN", "high", ["folder toolbar: 添加视频/返回"], ACTIONS["S13_FOLDER_OPEN"])
            confidence = "high" if FAV_FOLDER_MARK_RE.search(body) else "medium"
            return StateResult("S11_FAVORITES_FOLDERS", confidence, ["favorite_folder route"], ACTIONS["S11_FAVORITES_FOLDERS"])
        if show_tab == "favorite_collection":
            return StateResult("S12_FAVORITES_VIDEOS", "high", ["favorite_collection route"], ACTIONS["S12_FAVORITES_VIDEOS"])

    # 7. Search.
    if SEARCH_URL_RE.search(url):
        tabs = set(p.get("search_tabs") or [])
        head = body[:1200]
        body_tabs = {word for word in SEARCH_TABS if word in head}
        if EMPTY_SEARCH_RE.search(body):
            return StateResult("S3_SEARCH_EMPTY", "high", ["empty-search phrase"], ACTIONS["S3_SEARCH_EMPTY"])
        if tabs & SEARCH_TABS or len(body_tabs) >= 3:
            return StateResult(
                "S2_SEARCH_OK",
                "high",
                [f"tabs={sorted(tabs & SEARCH_TABS) or sorted(body_tabs)}"],
                ACTIONS["S2_SEARCH_OK"],
            )
        return StateResult("S14_LOAD_ERROR", "medium", ["search page without tabs"], ACTIONS["S14_LOAD_ERROR"])

    # 8. Home feed.
    if HOME_URL_RE.search(url) or p.get("feed_id_count", 0) > 0:
        return StateResult("S1_HOME_OK", "high", [f"feed_ids={p.get('feed_id_count', 0)}"], ACTIONS["S1_HOME_OK"])

    return StateResult("S_UNKNOWN", "low", [f"url={url[:120]}"], ACTIONS["S_UNKNOWN"])


# --- URL and API helpers ----------------------------------------------------

def classify_target(value: str) -> dict:
    """Classify a user-supplied Douyin target without touching the browser.

    Kinds:
      video      full /video/ URL, share/video URL, modal_id URL,
                 or a bare aweme id
      note       full /note/ URL or share/note URL
      forward    /share/forward/<id>; id is known, video/note type is not
      short      v.douyin.com short link (needs browser resolution)
      favorites  /user/self favorites URL
      search     /search/ URL
      invalid    empty or unsupported input

    ``url`` is canonical for video/note IDs and the original string otherwise.
    A short link intentionally has no ``aweme_id`` until resolve.js follows it.
    """
    raw = str(value or "").strip()
    out = {"input": raw, "kind": "invalid", "aweme_id": "", "short_code": "", "url": ""}
    if not raw:
        return out

    if raw.isdigit() and len(raw) >= 10:
        out.update(kind="video", aweme_id=raw, url=f"https://www.douyin.com/video/{raw}")
        return out

    m = SHORT_URL_RE.search(raw)
    if m:
        out.update(kind="short", short_code=m.group(1), url=raw)
        return out

    for pattern, kind in (
        (VIDEO_URL_RE, "video"),
        (NOTE_URL_RE, "note"),
        (SHARE_VIDEO_RE, "video"),
        (SHARE_NOTE_RE, "note"),
        (SHARE_FORWARD_RE, "forward"),
    ):
        m = pattern.search(raw)
        if m:
            aweme_id = m.group(1)
            path_kind = "note" if kind == "note" else "video"
            canonical = f"https://www.douyin.com/{path_kind}/{aweme_id}"
            out.update(kind=kind, aweme_id=aweme_id, url=canonical)
            return out

    # A modal_id URL from search, profile, or a feed card.
    m = MODAL_ID_RE.search(raw)
    if m:
        aweme_id = m.group(1)
        out.update(
            kind="video",
            aweme_id=aweme_id,
            url=f"https://www.douyin.com/video/{aweme_id}",
        )
        return out

    if SELF_URL_RE.search(raw):
        out.update(kind="favorites", url=raw)
        return out
    if SEARCH_URL_RE.search(raw):
        out.update(kind="search", url=raw)
        return out
    return out


def parse_aweme_id(value: str) -> str:
    """Return an aweme id from any supported full URL or bare digits.

    Short links return "" because they need a browser redirect; use
    classify_target() and scripts/resolve.js for those.
    """
    return classify_target(value)["aweme_id"]


def short_code(value: str) -> str:
    """Return the code part of a v.douyin.com short link, else ""."""
    m = SHORT_URL_RE.search(str(value or "").strip())
    return m.group(1) if m else ""


def is_short_url(value: str) -> bool:
    return bool(SHORT_URL_RE.search(str(value or "").strip()))


def _modal_id(url: str) -> str:
    m = MODAL_ID_RE.search(url or "")
    return m.group(1) if m else ""


def is_video_page_url(url: str) -> bool:
    return bool(VIDEO_URL_RE.search(url or ""))


def api_context_ok(url: str) -> bool:
    """The detail/comment APIs only returned JSON on /video/<id> pages.

    Verified 2026-12-10: the same detail request from /search?modal_id=<id>
    returned the SPA HTML document instead of JSON.
    """
    parsed = urlparse(url or "")
    return parsed.netloc.endswith("douyin.com") and parsed.path.startswith("/video/")


def build_detail_url(aweme_id: str) -> str:
    from urllib.parse import urlencode

    params = {"aweme_id": str(aweme_id), **DETAIL_COMMON}
    return f"{DETAIL_PATH}?{urlencode(params)}"


def build_comment_url(aweme_id: str, cursor: int = 0, count: int = 20) -> str:
    from urllib.parse import urlencode

    params = {
        "aweme_id": str(aweme_id),
        "cursor": str(cursor),
        "count": str(count),
        "item_type": "0",
        **DETAIL_COMMON,
    }
    return f"{COMMENT_PATH}?{urlencode(params)}"


def pick_play_url(detail: dict) -> str:
    """Pick the last url_list entry, in the same order MediaCrawler uses."""
    video = (detail or {}).get("video") or {}
    for key in ("play_addr_h264", "play_addr_256", "play_addr"):
        urls = ((video.get(key) or {}).get("url_list") or [])
        if urls:
            return str(urls[-1])
    return ""


def summarize_detail(payload: dict) -> dict:
    """Reduce an aweme/detail JSON payload to the fields this skill needs."""
    payload = payload or {}
    detail = payload.get("aweme_detail") or {}
    video = detail.get("video") or {}
    images = detail.get("images") or []
    return {
        "ok": bool(detail),
        "status_code": payload.get("status_code"),
        "aweme_id": str(detail.get("aweme_id") or ""),
        "desc": str(detail.get("desc") or "").strip(),
        "author": str((detail.get("author") or {}).get("nickname") or ""),
        "duration_ms": video.get("duration"),
        "create_time": detail.get("create_time"),
        "is_image": bool(images),
        "images_count": len(images),
        "play_url": pick_play_url(detail),
    }


def safe_stem(title: str, aweme_id: str = "", max_len: int = 60) -> str:
    """A filesystem-safe file stem: title sanitized + aweme id."""
    text = re.sub(r"\s+", " ", str(title or "")).strip()
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", text)
    text = text.strip(" .")
    if len(text) > max_len:
        text = text[:max_len].rstrip(" .")
    if not text:
        text = "video"
    return f"{text}_{aweme_id}" if aweme_id else text


def mp4_magic_ok(head: bytes) -> bool:
    """True when the first bytes look like an ISO-BMFF (MP4) file."""
    return len(head) >= 12 and head[4:8] == b"ftyp"
