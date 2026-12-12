"""Jike web state classifier. Pure: probe dict in, StateResult out."""
from dataclasses import dataclass, field

RATE_NOTICES = ("操作过于频繁", "访问太频繁")
EXPIRED_NOTICES = ("二维码已过期", "扫码登录已过期")

ALLOWED = {
    "rate_limit": ("wait",),
    "login_expired": ("refresh_login",),
    "login_qr": ("show_qr", "wait_login"),
    "login_wall": ("refresh_login",),
    "notification": ("read",),
    "collection": ("read", "scroll"),
    "my_topics": ("read",),
    "following": ("read",),
    "profile": ("read",),
    "detail": ("read",),
    "unknown": (),
}


@dataclass
class StateResult:
    state: str
    confidence: float
    signals: dict = field(default_factory=dict)
    allowed: tuple = ()

    def __post_init__(self):
        if not self.allowed:
            self.allowed = ALLOWED.get(self.state, ())


def classify(probe: dict) -> StateResult:
    """probe: url, notices[], has_qr_canvas, qr_expired, has_token, has_compose, cards."""
    url = (probe.get("url") or "")
    notices = " ".join(probe.get("notices") or [])
    has_token = bool(probe.get("has_token"))

    if any(k in notices for k in RATE_NOTICES):
        return StateResult("rate_limit", 0.95, {"notice": notices})

    if "/login" in url:
        if probe.get("qr_expired") or any(k in notices for k in EXPIRED_NOTICES):
            return StateResult("login_expired", 0.95, {"url": url})
        if probe.get("has_qr_canvas"):
            return StateResult("login_qr", 0.9, {"url": url})
        return StateResult("login_wall", 0.8 if not has_token else 0.6, {"url": url})

    if not has_token:
        return StateResult("login_wall", 0.7, {"url": url, "reason": "no token"})

    if url.endswith("/notification") or "/notification" in url:
        return StateResult("notification", 0.95, {"url": url})
    if "/collection" in url:
        return StateResult("collection", 0.95, {"url": url, "cards": probe.get("cards")})
    if "/topic" in url and "/u/" in url:
        return StateResult("my_topics", 0.9, {"url": url})
    if "/following" in url or url.rstrip("/") == "https://web.okjike.com":
        return StateResult("following", 0.9, {"url": url})
    if "/u/" in url:
        return StateResult("profile", 0.85, {"url": url})
    if "/post/" in url or "/originalPost/" in url:
        return StateResult("detail", 0.85, {"url": url})
    return StateResult("unknown", 0.3, {"url": url})
