"""Optional classifier skeleton. NOT runnable and NOT normative.

Copy the shape, not the code. A generated skill owns its classifier and its
site/app facts; this file only shows:

- the `StateResult` shape,
- a pure `classify()` with ordered checks (first match wins),
- a small record-completeness check.

Budgets, single-flight locks, captcha logs, write receipts, and persistence
are production concerns. Their required behavior is in `SKILL.md` and
`references/recipes.md`; implement them in the generated skill.

Production-only, intentionally omitted:
    Budget(...), SingleFlight(...), CaptchaLog(...), StateStore(...)
    write_receipt(...), verify_receipt(...), publish_ready(...)
"""

from dataclasses import dataclass


@dataclass
class StateResult:
    state: str
    confidence: str          # high | medium | low
    signals: list[str]
    action: str


def classify(facts: dict, *, prior_state: str | None = None) -> StateResult:
    """Pure: facts in, state out. No browser calls, sleeps, or writes.

    Replace the EXAMPLE_* markers and URL hints with your own facts. Keep the
    order: transport -> hard blockers -> login -> write -> detail/search/entry
    -> unknown.
    """
    notice = str(facts.get("notice") or "")
    url = str(facts.get("url") or "")

    # 0. Environment/transport before any platform state.
    if facts.get("online") is False or facts.get("load_error"):
        return StateResult("S_TRANSPORT", "high", ["offline or navigation error"],
                           "pause; check connectivity, reload once, retry once")

    # 1. Hard blockers: structural facts or a full-page notice.
    if facts.get("captcha"):
        return StateResult("S_CAPTCHA", "high", ["captcha structure"],
                           "hand off; do not script the challenge")
    if "EXAMPLE_ACCOUNT_NOTICE" in notice:
        return StateResult("S_ACCOUNT_PENALTY", "high", ["account notice"],
                           "stop; manual review")
    if "EXAMPLE_RATE_NOTICE" in notice:
        return StateResult("S_RATE_LIMIT", "high", ["rate notice"],
                           "stop; back off")

    # 2. Login.
    if "/login" in url or facts.get("login_labels"):
        return StateResult("S_LOGIN", "high", ["login marker"],
                           "hand off; wait for the user")

    # 3. Write states before detail: a write URL may also contain a detail.
    if facts.get("write_form"):
        missing = [k for k in ("title", "body", "images") if not facts.get(k)]
        if missing:
            return StateResult("S_WRITE_FORM", "high", [f"missing={missing}"],
                               "fill; do not submit")
        return StateResult("S_WRITE_READY", "high", ["required facts present"],
                           "preview + explicit confirmation + write receipt")

    # 4. Detail, search, entry.
    if facts.get("note_container") or "/detail" in url:
        return StateResult("S_DETAIL", "high", ["detail container"],
                           "snapshot; read")
    if "/search" in url:
        cards = int(facts.get("cards") or 0)
        if cards:
            return StateResult("S_SEARCH", "high" if cards >= 6 else "medium",
                               [f"cards={cards}"], "open a bounded number")
        return StateResult("S_EMPTY_OR_LOAD_ERROR", "medium", ["no cards"],
                           "re-probe once; do not retry a write")
    if facts.get("home"):
        return StateResult("S_ENTRY", "high", ["home marker"],
                           "warm up, then search")

    return StateResult("S_UNKNOWN", "low", ["no known state"],
                       "full snapshot; ask or stop; no write")


def check_record(body: str, *, page_text: str | None = None,
                 cap: int | None = None, marker: str = "") -> tuple[str, list[str]]:
    """Shape only: empty, marked, or shorter than the page is partial."""
    body = (body or "").strip()
    evidence = [f"len={len(body)}"]
    if not body:
        return "R_PARTIAL", evidence + ["empty"]
    if marker and marker in body:
        return "R_PARTIAL", evidence + [f"marker={marker!r}"]
    if page_text is not None and len(body) + 10 < len((page_text or "").strip()):
        return "R_PARTIAL", evidence + ["shorter than rendered page"]
    if cap is not None and len(body) >= cap:
        return "R_PARTIAL", evidence + [f"at cap={cap}"]
    return "R_COMPLETE", evidence
