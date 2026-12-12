"""Pure classifier for the GitHub state machine.

No network or browser imports. Feed a probe dict; get a Decision.
See references/states.md for the table and precedence.

Probe shape (all keys optional):
{
  "auth": {"ok": bool, "account": str|None, "scopes": [str],
           "sudo": bool, "twofa": bool, "captcha": bool},
  "http": {"status": int|None, "error": str|None,
           "scope_hint": str|None, "retry_after": int|None},
  "rate": {"core_remaining": int|None, "search_remaining": int|None,
           "reset": int|None},
  "page": {"url": str|None, "title": str|None, "text": str|None,
           "inputs": list|None, "form_ready": bool|None, "empty": bool|None},
  "repo": {"permissions": dict|None}
}
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlparse

# --- config ---------------------------------------------------------------

NETWORK_RE = re.compile(
    r"operation timed out|dial tcp|connection refused|connection reset|"
    r"temporary failure in name resolution|no such host|proxy|tls handshake",
    re.I,
)
ADMIN_RE = re.compile(r"must have admin|admin rights|resource not accessible|"
                      r"permission denied|forbidden", re.I)
LOGIN_PATH_RE = re.compile(r"^/login(?:/|$)")
SUDO_PATH_RE = re.compile(r"^/sessions/sudo(?:/|$)|^/login/device/authorize$")
TWOFA_PATH_RE = re.compile(r"^/sessions/two-factor(?:/|$)")
EMPTY_TEXT_RE = re.compile(
    r"no results|no issues|no pull requests|nothing to compare|"
    r"there (?:aren'?t|isn'?t) any|no notifications|"
    r"your search did not match", re.I
)
ZERO_RESULTS_RE = re.compile(r"^\s*0\s+results?\b", re.I)
LOAD_ERROR_RE = re.compile(
    r"there was an error while loading|error while loading|failed to load|"
    r"something went wrong|please reload this page", re.I
)
FORM_TITLE_LABELS = ("add a title", "title")
FORM_BODY_LABELS = ("markdown value", "type your description")
LOGIN_INPUT_NAMES = ("login", "password")
TWOFA_INPUT_NAMES = ("otp", "app_otp", "recovery_code")
TWOFA_AUTOCOMPLETE = ("one-time-code",)

REPO_PATTERNS = [
    ("P_DEVICE_FLOW", re.compile(r"^/login/device(?:/|$)")),
    ("P_SUDO", re.compile(r"^/sessions/sudo(?:/|$)")),
    ("P_ACCOUNT_SETTINGS", re.compile(r"^/settings(?:/|$)")),
    ("P_DASHBOARD", re.compile(r"^/dashboard(?:/|$)")),
    ("P_GLOBAL_ISSUES", re.compile(r"^/issues(?:/|$)")),
    ("P_GLOBAL_PULLS", re.compile(r"^/pulls(?:/|$)")),
    ("P_NEW_REPO", re.compile(r"^/new/?$")),
    ("P_NOTIFICATIONS", re.compile(r"^/notifications(?:/|$)")),
    ("P_SEARCH", re.compile(r"^/search(?:/|$)")),
    ("P_SETTINGS", re.compile(r"^/[^/]+/[^/]+/settings(?:/|$)")),
    ("P_ISSUE_FORM", re.compile(r"^/[^/]+/[^/]+/issues/new(?:/|$)")),
    ("P_ISSUE", re.compile(r"^/[^/]+/[^/]+/issues/\d+(?:/|$)")),
    ("P_ISSUE_LIST", re.compile(r"^/[^/]+/[^/]+/issues(?:/|$)")),
    ("P_PULL", re.compile(r"^/[^/]+/[^/]+/pull/\d+(?:/|$)")),
    ("P_PULL_LIST", re.compile(r"^/[^/]+/[^/]+/pulls(?:/|$)")),
    ("P_PR_COMPARE", re.compile(r"^/[^/]+/[^/]+/compare(?:/|$)")),
    ("P_ACTIONS", re.compile(r"^/[^/]+/[^/]+/actions(?:/|$)")),
    ("P_PROJECTS", re.compile(r"^/[^/]+/[^/]+/projects(?:/|$)")),
    ("P_DISCUSSIONS", re.compile(r"^/[^/]+/[^/]+/discussions(?:/|$)")),
    ("P_WIKI", re.compile(r"^/[^/]+/[^/]+/wiki(?:/|$)")),
    ("P_RELEASES", re.compile(r"^/[^/]+/[^/]+/releases(?:/|$)")),
    ("P_PROFILE", re.compile(r"^/[^/]+/?$")),
]

SYSTEM_TWO_SEGMENT = {
    "/sessions", "/login", "/logout", "/signup", "/join", "/organizations",
    "/marketplace", "/codespaces", "/copilot", "/topics", "/trending",
    "/collections", "/events", "/sponsors", "/explore", "/features",
    "/pricing", "/about", "/site", "/contact", "/security", "/apps",
}

# --- decision -------------------------------------------------------------

@dataclass
class Decision:
    session: str
    page: str
    result: str
    action: str
    forbidden: list[str] = field(default_factory=list)
    handoff: bool = False
    retry_after: int | None = None

    def to_dict(self) -> dict:
        return {
            "session": self.session,
            "page": self.page,
            "result": self.result,
            "action": self.action,
            "forbidden": self.forbidden,
            "handoff": self.handoff,
            "retry_after": self.retry_after,
        }


# --- helpers --------------------------------------------------------------

def _get(d: dict | None, *path, default=None):
    cur = d or {}
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def _page_url(probe: dict) -> str:
    return (_get(probe, "page", "url", default="") or "").strip()


def _http_status(probe: dict) -> int | None:
    status = _get(probe, "http", "status")
    if status is None:
        status = _get(probe, "page", "http_status")
    return status


def _page_text(probe: dict) -> str:
    parts = [
        _get(probe, "page", "title", default="") or "",
        _get(probe, "page", "text", default="") or "",
    ]
    return " ".join(parts)


def _page_flags(probe: dict) -> dict:
    page = probe.get("page") or {}
    url = _page_url(probe)
    path = urlparse(url).path
    inputs = page.get("inputs") or []
    names = {str(i.get("name", "")).lower() for i in inputs}
    autocomplete = {str(i.get("autocomplete", "")).lower() for i in inputs}

    def has_input(labels: tuple[str, ...]) -> bool:
        for item in inputs:
            hay = (str(item.get("aria", "")) + " " + str(item.get("placeholder", ""))).lower()
            if any(label in hay for label in labels):
                return True
        return False

    return {
        "login": bool(LOGIN_PATH_RE.search(path))
                 or (bool(set(LOGIN_INPUT_NAMES) & names)
                     and "password" in names),
        "sudo": bool(SUDO_PATH_RE.search(path)),
        "twofa": bool(TWOFA_PATH_RE.search(path))
                 or bool(set(TWOFA_INPUT_NAMES) & names)
                 or bool(set(TWOFA_AUTOCOMPLETE) & autocomplete),
        "captcha": bool(page.get("captcha")),
        "form_ready": (has_input(FORM_TITLE_LABELS) and has_input(FORM_BODY_LABELS))
                      or bool(page.get("form_ready")),
        "empty": bool(page.get("empty"))
                 or (bool(page.get("blankslate"))
                     and bool(EMPTY_TEXT_RE.search(str(page.get("blankslate_text", "")))))
                 or bool(ZERO_RESULTS_RE.search(str(page.get("results_count", "")))),
    }


def classify_page(url: str, title: str = "", empty: bool = False, status: int | None = None) -> str:
    path = urlparse(url).path or url
    for name, pattern in REPO_PATTERNS:
        if pattern.search(path):
            return name
    parts = [p for p in path.split("/") if p]
    if len(parts) == 2 and ("/" + parts[0]) in SYSTEM_TWO_SEGMENT:
        return "P_UNKNOWN"
    if len(parts) >= 2 and parts[0] not in SYSTEM_TWO_SEGMENT:
        if len(parts) == 2:
            return "P_REPO"
    if status == 404:
        return "P_NOT_FOUND"
    if empty:
        return "P_EMPTY"
    if re.search(r"\b404\b|page not found", title, re.I):
        return "P_NOT_FOUND"
    return "P_UNKNOWN"


def classify_session(probe: dict) -> str:
    auth = probe.get("auth") or {}
    http = probe.get("http") or {}
    rate = probe.get("rate") or {}
    flags = _page_flags(probe)

    url = _page_url(probe)
    path = urlparse(url).path

    # A browser navigation failure is a network state, not a GitHub page.
    if url.startswith("chrome-error://"):
        return "A_NETWORK_ERROR"

    # Blocking page states first.
    if auth.get("sudo") or flags["sudo"]:
        return "A_SUDO_REQUIRED"
    if auth.get("twofa") or flags["twofa"]:
        return "A_2FA_REQUIRED"
    if auth.get("captcha") or flags["captcha"]:
        return "A_CAPTCHA"

    # Auth/token.
    if auth.get("ok") is False:
        return "A_NO_AUTH"
    if (LOGIN_PATH_RE.search(path) and not path.startswith("/login/device")) or (flags["login"] and auth.get("ok") is not True):
        return "A_NO_AUTH"
    if auth.get("ok") is None and not (auth.get("account") or auth.get("scopes")):
        return "A_NO_AUTH"

    # Scope hint from gh stderr or probe.
    if http.get("scope_hint"):
        return "A_SCOPE_MISSING"

    # Permission.
    status = _http_status(probe)
    error = http.get("error") or ""
    if status == 403 and ADMIN_RE.search(error):
        return "A_PERMISSION_DENIED"

    # Rate limit.
    retry_after = http.get("retry_after")
    if status == 429 or retry_after:
        return "A_RATE_LIMITED"
    if rate.get("core_remaining") == 0 or rate.get("search_remaining") == 0:
        return "A_RATE_LIMITED"

    # Network.
    if http.get("error") and NETWORK_RE.search(http["error"]):
        return "A_NETWORK_ERROR"

    return "A_OK"


def classify_result(probe: dict, page: str) -> str:
    http = probe.get("http") or {}
    status = _http_status(probe)
    flags = _page_flags(probe)

    if status in (409,):
        return "R_CONFLICT"
    if status in (422,):
        return "R_VALIDATION_ERROR"
    if status == 404:
        return "R_NOT_FOUND"
    if status == 403 and "disabled" in (http.get("error") or "").lower():
        return "R_DISABLED"
    page_info = probe.get("page") or {}
    if LOAD_ERROR_RE.search(str(page_info.get("blankslate_text", ""))):
        return "R_ERROR"
    if flags["empty"]:
        return "R_EMPTY"
    if page == "P_UNKNOWN" and not flags["form_ready"]:
        return "R_UNKNOWN"
    if status is not None and 200 <= status < 300:
        if flags["form_ready"]:
            return "R_READY"
        return "R_SUCCESS"
    if flags["form_ready"]:
        return "R_READY"
    return "R_UNKNOWN"


def _action_for(session: str, page: str, result: str, probe: dict) -> tuple[str, list[str], bool]:
    auth = probe.get("auth") or {}
    http = probe.get("http") or {}
    scope = http.get("scope_hint") or ""

    if session == "A_SUDO_REQUIRED":
        return ("handOff: GitHub requires sudo re-auth (Confirm access); stop", ["any write or scope change"], True)
    if session == "A_NO_AUTH":
        return ("handOff: sign in to the bot account; never guess credentials", ["typing credentials"], True)
    if session == "A_2FA_REQUIRED":
        return ("handOff: complete 2FA/passkey; never guess codes", ["guessing codes"], True)
    if session == "A_CAPTCHA":
        return ("handOff: complete the challenge; do not retry the same URL", ["retrying", "switching accounts/IP"], True)
    if session == "A_SCOPE_MISSING":
        return (f"run `gh auth refresh -h github.com -s {scope or '<scope>'}`, then re-probe; no write yet",
                ["retrying the same call", "adding all scopes blindly"], False)
    if session == "A_PERMISSION_DENIED":
        return ("stop: missing admin role or token permission; report it", ["retrying", "using a human token"], True)
    if session == "A_RATE_LIMITED":
        return ("back off and honor Retry-After/reset; no write",
                ["tight retry loop", "using multiple tokens"], False)
    if session == "A_NETWORK_ERROR":
        return ("check proxy/network, retry once; no write", ["infinite retry"], False)

    # A_OK page actions.
    if result == "R_ERROR":
        return ("partial page load error; reload once, then stop and report", ["blind retry"], False)
    if page == "P_ISSUE_FORM" and result == "R_READY":
        return ("create the issue via API after confirmation", ["submitting empty/duplicate"], False)
    if page == "P_PULL" and result in ("R_READY", "R_SUCCESS"):
        return ("review or merge via API after checks and confirmation", ["merge before checks/approval"], False)
    if page == "P_PR_COMPARE" and result == "R_READY":
        return ("create the pull request via API", ["creating a PR with no commits"], False)
    if page == "P_WIKI" and result == "R_NOT_FOUND":
        return ("wiki git repo is missing; create the first page in the UI, then clone `.wiki.git`",
                ["assuming the welcome page is a git repo"], False)
    if page == "P_DISCUSSIONS" and result == "R_NOT_FOUND":
        return ("Discussions disabled; stop or enable via settings (admin only)", ["treating 404 as auth failure"], False)
    if page == "P_SETTINGS":
        perms = _get(probe, "repo", "permissions") or {}
        if not perms.get("admin"):
            return ("stop: repository settings require admin; the bot is write-only", ["trying admin actions"], True)
        return ("read settings; admin write only after confirmation", ["changing settings without confirmation"], False)
    if page == "P_ACCOUNT_SETTINGS":
        return ("account settings: use API for profile/emails/keys; hand off for security, sessions, billing, or sudo",
                ["automating password/2FA/billing"], True)
    if page == "P_DEVICE_FLOW":
        return ("device authorization: follow the device-flow recipe; hand off at sudo/Confirm access",
                ["guessing credentials"], False)
    if page == "P_SUDO":
        return ("handOff: sudo re-auth required; stop", ["any write or scope change"], True)
    if page == "P_DASHBOARD":
        return ("read-only dashboard; use API for data", ["acting from the feed"], False)
    if page in ("P_GLOBAL_ISSUES", "P_GLOBAL_PULLS"):
        return ("global list: use `gh issue list`/`gh pr list` or search API", ["scraping"], False)
    if result == "R_DISABLED":
        return ("feature disabled; enable it via settings (admin) or stop", ["retrying the same call"], False)
    if page == "P_NOT_FOUND":
        return ("feature absent or no visibility; do not retry the same URL", ["retrying"], False)
    if page == "P_EMPTY":
        return ("confirmed empty; report and stop", ["repeating the same query"], False)
    if page == "P_ACTIONS":
        return ("list/run/rerun Actions; verify the run after dispatch", ["rerunning a failing run blindly"], False)
    if page == "P_ISSUE":
        return ("comment/close/edit the issue; read current state first", ["editing without reading"], False)
    if page == "P_PULL":
        return ("review/comment/merge; read checks first", ["merge before checks"], False)
    if page == "P_ISSUE_LIST":
        return ("list/filter issues; open one", ["scraping virtualized lists"], False)
    if page == "P_REPO":
        return ("read repo; choose the next sub-page", ["treating 404 as a repo"], False)

    return ("re-probe once; stop if still unknown", ["guessing a state"], False)


def classify(probe: dict) -> Decision:
    session = classify_session(probe)
    flags = _page_flags(probe)
    page = classify_page(
        _page_url(probe),
        title=(_get(probe, "page", "title", default="") or ""),
        empty=flags["empty"],
        status=_http_status(probe),
    )
    result = classify_result(probe, page)
    action, forbidden, handoff = _action_for(session, page, result, probe)
    return Decision(
        session=session,
        page=page,
        result=result,
        action=action,
        forbidden=forbidden,
        handoff=handoff,
        retry_after=_get(probe, "http", "retry_after", default=None),
    )


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 classify.py probe.json")
    probe = json.load(open(sys.argv[1]))
    print(json.dumps(classify(probe).to_dict(), indent=2))
