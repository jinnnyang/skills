"""Pure helpers for the OpenCode Console session state machine.

No browser calls here. Feed in a probe JSON produced by scripts/probe.js
(ego-browser reads the console API with the user's session cookie), plus a
page URL/title and the time of the check. Everything is derived from the
probe; the classifier never talks to the network.

Amounts returned by the console API use micro-cents: 1 USD = 100_000_000.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

MICRO_PER_USD = 100_000_000
ORG_RE = re.compile(r"/console/(org_[A-Za-z0-9]+)")

SEVERITY = {"info": 0, "warn": 1, "critical": 2}

STATES: dict[str, dict[str, str]] = {
    # --- authentication / workspace ---
    "AUTH_OK": {"sev": "info", "action": "Proceed with the requested read operation."},
    "AUTH_REQUIRED": {"sev": "critical", "action": "Stop. task.handOff() and ask the user to sign in; never type credentials."},
    "AUTH_EXPIRING": {"sev": "warn", "action": "Session ends soon. Tell the user; finish read-only work first."},
    "AUTH_UNKNOWN": {"sev": "warn", "action": "Console API failed (5xx). Re-probe once; do not assume the session is invalid."},
    "AUTH_EXPIRED": {"sev": "critical", "action": "Session expired. Hand off; the console cannot refresh it for you."},
    "PROBE_STALE": {"sev": "warn", "action": "Probe older than 5 minutes. Re-run scripts/probe.js before answering."},
    "ORG_AMBIGUOUS": {"sev": "warn", "action": "Account has multiple workspaces. Re-probe with /tmp/oc_org.txt or the target URL; never assume the first."},
    "ORG_REQUIRED": {"sev": "critical", "action": "Stop. Open /console and let the user pick or create a workspace."},
    "ORG_FORBIDDEN": {"sev": "critical", "action": "Stop. The session cannot see this workspace; hand off to the user."},
    "ORG_NOT_FOUND": {"sev": "critical", "action": "Stop. The org id in the URL is wrong or inaccessible; open /console/api/orgs and pick one."},
    # --- Go plan ---
    "GO_ACTIVE": {"sev": "info", "action": "Report meters. No action unless the user asks."},
    "GO_NONE": {"sev": "info", "action": "No Go subscription. Report; only open subscribe flow on explicit request."},
    "GO_UNKNOWN": {"sev": "warn", "action": "Plan fields missing. Take a page snapshot before concluding anything."},
    "GO_LIMIT_WARN": {"sev": "warn", "action": "Meter >=80%. Report which window and its reset; do not retry blocked requests."},
    "GO_LIMIT_REACHED": {"sev": "critical", "action": "Meter exhausted. Stop paid requests for that window; wait for reset or use free models. Extra usage needs both credits and the toggle on."},
    "CANCEL_PENDING": {"sev": "warn", "action": "Subscription set to not renew. Report end date; resuming needs an explicit request."},
    "RENEWAL_SOON": {"sev": "info", "action": "Renewal within 3 days. Report amount/date if known; do not change payment methods."},
    # --- balance / billing ---
    "CREDITS_ZERO": {"sev": "warn", "action": "Balance is $0. Paid non-Go requests fail with 402; Go requests still draw on Go limits."},
    "CREDITS_LOW": {"sev": "info", "action": "Balance below $5. Report; top up only on explicit request."},
    "EXTRA_USAGE_OFF": {"sev": "info", "action": "Credits will not be used when Go limits are reached. Report; never toggle without an explicit request."},
    "AUTORECHARGE_OFF": {"sev": "info", "action": "Auto-recharge off. This is a financial control; report only."},
    "AUTORECHARGE_FAILED": {"sev": "warn", "action": "Auto-recharge failed and stays off until reset. Report the failure; hand off to fix the payment method."},
    "BILLING_INVOICED": {"sev": "info", "action": "Invoiced billing / credits cannot be purchased here. Do not run the add-credits flow; hand off."},
    "PAYMENT_FAILED": {"sev": "critical", "action": "A recent payment failed. Do not retry the charge; hand off so the user fixes the payment method."},
    "BILLING_OVERDUE": {"sev": "critical", "action": "Workspace billing is overdue. Stop paid requests and hand off; do not change payment methods."},
    # --- credentials ---
    "KEY_MISSING": {"sev": "warn", "action": "No active service-account key. Create only on explicit request; write the secret to a 0600 file."},
    "KEY_EXPIRING": {"sev": "warn", "action": "A key expires within 7 days. Report name/date; rotate only on explicit request."},
    "KEY_EXPIRED": {"sev": "info", "action": "An expired key is listed. Ignore unless the user asks to clean up; never delete without confirmation."},
    "KEY_READONLY": {"sev": "warn", "action": "The only active key is read-only. It can list models but not call them; create a request-scoped key on request."},
    # --- pages ---
    "PAGE_ACTIVITY": {"sev": "info", "action": "Read usage, models, recent logs, balance card."},
    "PAGE_GO": {"sev": "info", "action": "Read plan, meters, per-model limits; subscription changes are gated."},
    "PAGE_BILLING": {"sev": "info", "action": "Read credits, auto-recharge, payment methods, invoices."},
    "PAGE_KEYS": {"sev": "info", "action": "Read service accounts and key status; create/rotate/delete are gated."},
    "PAGE_MODELS": {"sev": "info", "action": "Read model catalog and enabled state; toggles are gated."},
    "PAGE_LOGS": {"sev": "info", "action": "Read request logs for diagnosis; filters are read-only."},
    "PAGE_AUDIT": {"sev": "info", "action": "Read the audit trail; never edit it."},
    "PAGE_CONTROLS": {"sev": "info", "action": "Read policies/reservations; changes are gated."},
    "PAGE_SLACK": {"sev": "info", "action": "Read Slack integration state."},
    "PAGE_MCP": {"sev": "info", "action": "Read MCP servers."},
    "PAGE_BYOK": {"sev": "info", "action": "Read BYOK providers; never paste provider keys without explicit instruction."},
    "PAGE_SETTINGS": {"sev": "info", "action": "Read workspace settings; writes are gated."},
    "PAGE_DOCS": {"sev": "info", "action": "Public docs; read freely."},
    "PAGE_UNKNOWN": {"sev": "warn", "action": "Take a page snapshot and classify from visible text before acting."},
    "PAGE_ACCOUNT": {"sev": "info", "action": "Account page: profile, theme, connected workspaces, personal keys."},
    # --- request errors seen in logs/API ---
    "ERR_401": {"sev": "critical", "action": "Invalid or revoked key. Do not retry; check key status or hand off."},
    "ERR_403": {"sev": "warn", "action": "Forbidden. Read the error: free-tier model outside OpenCode, key missing a scope, or Go entitlement. Do not retry unchanged."},
    "ERR_402": {"sev": "critical", "action": "Insufficient funds (or an invoiced limit/overdue balance). Top up or switch to Go/free models; do not retry the same request."},
    "ERR_429_BUDGET": {"sev": "critical", "action": "Policy budget exceeded. Stop; an owner must raise the limit (resets on the 1st UTC)."},
    "ERR_429_RATE": {"sev": "warn", "action": "Rate limited. Back off; respect limitRpm from the log entry."},
    "ERR_5XX": {"sev": "warn", "action": "Upstream failure. Retry at most once, then stop and report."},
    "ERR_UNKNOWN": {"sev": "warn", "action": "Unknown error. Read the request log entry before retrying."},
}


def dollars(micro: Any) -> Optional[float]:
    try:
        return round(float(micro) / MICRO_PER_USD, 4)
    except (TypeError, ValueError):
        return None


def pct(used: Any, limit: Any) -> Optional[float]:
    try:
        limit = float(limit)
        if limit <= 0:
            return None
        return round(float(used) / limit * 100, 1)
    except (TypeError, ValueError):
        return None


def _body(api: dict, key: str) -> Any:
    entry = (api or {}).get(key) or {}
    if not isinstance(entry, dict):
        return None
    if entry.get("error"):
        return None
    return entry.get("body")


def _status(api: dict, key: str) -> Optional[int]:
    entry = (api or {}).get(key) or {}
    if not isinstance(entry, dict):
        return None
    st = entry.get("status")
    return st if isinstance(st, int) else None


def org_id_from_probe(probe: dict) -> Optional[str]:
    if probe.get("orgId"):
        return probe["orgId"]
    if probe.get("orgAmbiguous"):
        return None
    body = _body(probe.get("api", {}), "orgCurrent")
    if isinstance(body, dict):
        org = body.get("org") or {}
        if org.get("id"):
            return org["id"]
    orgs = _body(probe.get("api", {}), "orgs")
    if isinstance(orgs, list) and orgs and orgs[0].get("id"):
        return orgs[0]["id"]
    m = ORG_RE.search((probe.get("page") or {}).get("url") or "")
    return m.group(1) if m else None


def page_state(url: str) -> str:
    path = re.sub(r"^https?://[^/]+", "", url or "")
    if path.startswith("/docs/"):
        return "PAGE_DOCS"
    if path.startswith("/console/account"):
        return "PAGE_ACCOUNT"
    table = [
        (r"/settings/service-accounts", "PAGE_KEYS"),
        (r"/settings/billing", "PAGE_BILLING"),
        (r"/settings", "PAGE_SETTINGS"),
        (r"/go(?:\b|$)", "PAGE_GO"),
        (r"/models", "PAGE_MODELS"),
        (r"/providers", "PAGE_BYOK"),
        (r"/controls", "PAGE_CONTROLS"),
        (r"/mcp", "PAGE_MCP"),
        (r"/slack", "PAGE_SLACK"),
        (r"/activity/logs", "PAGE_LOGS"),
        (r"/activity/audit", "PAGE_AUDIT"),
        (r"/activity", "PAGE_ACTIVITY"),
    ]
    for pat, state in table:
        if re.search(pat, path):
            return state
    if re.match(r"^/console(?:/org_[A-Za-z0-9]+)?/?$", path):
        return "PAGE_ACTIVITY"
    return "PAGE_UNKNOWN"


@dataclass
class Finding:
    state: str
    detail: str = ""
    evidence: dict = field(default_factory=dict)

    @property
    def severity(self) -> str:
        return STATES.get(self.state, {}).get("sev", "warn")

    @property
    def action(self) -> str:
        return STATES.get(self.state, {}).get("action", "Inspect the page before acting.")

    def as_dict(self) -> dict:
        return {"state": self.state, "severity": self.severity, "detail": self.detail,
                "action": self.action, "evidence": self.evidence}


def classify(probe: dict, now_ms: int | None = None) -> dict:
    """Return {auth, page, findings, errors, summary_facts} for one probe."""
    now = time.time() * 1000 if now_ms is None else now_ms
    api = probe.get("api") or {}
    page = probe.get("page") or {}
    url = page.get("url") or ""
    findings: list[Finding] = []

    def add(state: str, detail: str = "", **evidence):
        findings.append(Finding(state, detail, evidence))

    # ---------- auth / workspace ----------
    sess_status = _status(api, "session")
    sess = _body(api, "session")
    if sess_status and sess_status >= 500:
        auth = "AUTH_UNKNOWN"
        add("AUTH_UNKNOWN", f"session returned {sess_status}")
    elif sess_status in (401, 403) or sess_status is None and not sess:
        auth = "AUTH_REQUIRED"
        add("AUTH_REQUIRED", f"session returned {sess_status if sess_status is not None else 'no response'}")
    elif sess_status and sess_status >= 400:
        auth = "AUTH_REQUIRED"
        add("AUTH_REQUIRED", f"session returned {sess_status}")
    else:
        auth = "AUTH_OK"
        expires = (sess or {}).get("expiresAt")
        if expires:
            exp = _parse_iso(expires)
            if exp and exp <= now:
                auth = "AUTH_EXPIRED"
                add("AUTH_EXPIRED", f"session expired at {expires}")
            elif exp and exp - now <= 7 * 86400_000:
                add("AUTH_EXPIRING", f"session ends {expires}", expiresAt=expires)

    org_current_status = _status(api, "orgCurrent")
    org_current = _body(api, "orgCurrent")
    if auth == "AUTH_OK":
        orgs_body = _body(api, "orgs")
        if probe.get("orgAmbiguous"):
            add("ORG_AMBIGUOUS", f"{len(orgs_body or [])} workspaces; none selected")
        if isinstance(orgs_body, list) and not orgs_body:
            add("ORG_REQUIRED", "no workspaces for this account")
        elif org_current_status == 400 or _has_tag(org_current, "OrgRequired"):
            add("ORG_REQUIRED", "API says x-org-id is required")
        elif org_current_status == 403:
            add("ORG_FORBIDDEN", "org current returned 403")
        elif org_current_status == 401:
            add("AUTH_EXPIRED", "org current returned 401")
        elif org_current_status == 404:
            add("ORG_NOT_FOUND", "org current returned 404")
        elif org_current is None and org_current_status not in (None, 200):
            add("ORG_REQUIRED", f"org current returned {org_current_status}")

    # ---------- plan and meters ----------
    go = _body(api, "goStatus")
    if isinstance(go, dict) and go.get("product"):
        if go.get("cancelAtPeriodEnd"):
            add("CANCEL_PENDING", f"ends {go.get('termEndsAt')}", termEndsAt=go.get("termEndsAt"))
        term = go.get("termEndsAt")
        if term:
            t = _parse_iso(term)
            if t and 0 <= t - now <= 3 * 86400_000:
                add("RENEWAL_SOON", f"renews/ends {term}", termEndsAt=term)
        meters = ((go.get("access") or {}).get("meters") or {})
        for name in ("fiveHour", "week", "month"):
            m = meters.get(name) or {}
            p = pct(m.get("usedMicroCents"), m.get("limitMicroCents"))
            if p is None:
                continue
            if p >= 100:
                add("GO_LIMIT_REACHED", f"{name} {p}% used", meter=name, pct=p, resetsAt=m.get("resetsAt"))
            elif p >= 80:
                add("GO_LIMIT_WARN", f"{name} {p}% used", meter=name, pct=p, resetsAt=m.get("resetsAt"))
        if not any(f.state in ("GO_LIMIT_REACHED", "GO_LIMIT_WARN") for f in findings):
            parts = []
            for name in ("fiveHour", "week", "month"):
                m = meters.get(name) or {}
                p = pct(m.get("usedMicroCents"), m.get("limitMicroCents"))
                if p is not None:
                    parts.append(f"{name} {p}%")
            if parts:
                add("GO_ACTIVE", ", ".join(parts))
            else:
                add("GO_UNKNOWN", "go status has no readable meters")
    else:
        org = org_current if isinstance(org_current, dict) else {}
        if org.get("hasGoSubscription") is False:
            add("GO_NONE", "hasGoSubscription=false")
        elif org_current is not None:
            add("GO_UNKNOWN", "go status missing")

    # ---------- billing ----------
    billing = _body(api, "billingStatus")
    if isinstance(billing, dict):
        avail = billing.get("availableMicroCents")
        d = dollars(avail)
        if d is not None:
            if d <= 0:
                add("CREDITS_ZERO", "available $0.00", available=d)
            elif d < 5:
                add("CREDITS_LOW", f"available ${d:.2f}", available=d)
    auto = _body(api, "autoRecharge")
    if isinstance(auto, dict) and auto.get("enabled") is False:
        add("AUTORECHARGE_OFF", "auto-recharge disabled")
    if isinstance(auto, dict) and auto.get("failureReason"):
        add("AUTORECHARGE_FAILED", str(auto.get("failureReason")), **auto)
    if isinstance(billing, dict) and billing.get("canPurchaseCredits") is False:
        add("BILLING_INVOICED", f"billingMode={billing.get('billingMode')}")
    drawer = _body(api, "billingDrawer")
    if isinstance(drawer, dict) and drawer.get("overdue"):
        add("BILLING_OVERDUE", "billing drawer reports overdue")
    attempts = _body(api, "paymentAttempts")
    if isinstance(attempts, list):
        attempts = [a for a in attempts if _recent(a.get("updatedAt") or a.get("createdAt"), now, 45)]
        bad = [a for a in attempts if a.get("status") in ("failed", "requires_action", "canceled")]
        if bad:
            a = bad[0]
            add("PAYMENT_FAILED", f"{a.get('attemptType')} {a.get('status')} {a.get('failureReason') or ''}".strip(),
                attemptId=a.get("id"), status=a.get("status"))
    available = dollars((billing or {}).get("availableMicroCents")) if isinstance(billing, dict) else None
    if isinstance(go, dict) and go.get("useBalance") is False and (available or 0) > 0:
        add("EXTRA_USAGE_OFF", "Go does not use credits after limits")

    # ---------- keys ----------
    accounts = _body(api, "serviceAccounts")
    keys: list[dict] = []
    if isinstance(accounts, dict):
        for item in accounts.get("items") or []:
            for k in (item.get("keys") or []):
                keys.append(k)
    if keys:
        active = [k for k in keys if k.get("status") == "active" and not _is_past(k.get("expiresAt"), now)]
        past = [k for k in keys if k.get("status") == "active" and _is_past(k.get("expiresAt"), now)]
        expiring = [k for k in active if _expires_soon(k.get("expiresAt"), now, 7)]
        expired = [k for k in keys if k.get("status") == "expired"] + past
        if expiring:
            add("KEY_EXPIRING", ", ".join(k.get("name", "?") for k in expiring),
                keys=[{"name": k.get("name"), "expiresAt": k.get("expiresAt")} for k in expiring])
        if expired:
            add("KEY_EXPIRED", ", ".join(k.get("name", "?") for k in expired))
        if not active:
            add("KEY_MISSING", "no active key")
        else:
            def _is_readonly_key(k):
                if str(k.get("permissions") or "").lower().replace(" ", "-") in ("read-only", "readonly", "read"):
                    return True
                scopes = k.get("scopes") or []
                return bool(scopes) and all(str(sc).endswith(":read") for sc in scopes)
            ro = [k for k in active if _is_readonly_key(k)]
            if len(ro) == len(active):
                add("KEY_READONLY", ", ".join(k.get("name", "?") for k in ro))
    elif isinstance(accounts, dict):
        add("KEY_MISSING", "service accounts exist but have no keys")

    # ---------- request errors ----------
    logs = _body(api, "requestLogs")
    if isinstance(logs, dict):
        for item in (logs.get("items") or [])[:10]:
            code = item.get("statusCode")
            err = (item.get("errorCode") or "") + " " + (item.get("errorMessage") or "")
            if code == 401:
                add("ERR_401", f"{item.get('requestID')}")
            elif code == 403:
                add("ERR_403", f"{item.get('requestID')} {err.strip()}".strip())
            elif code == 402:
                add("ERR_402", f"{item.get('requestID')}")
            elif code == 429:
                low = err.lower()
                add("ERR_429_BUDGET" if ("budget" in low or "allowance" in low or "spend" in low) else "ERR_429_RATE",
                    f"{item.get('requestID')}")
            elif isinstance(code, int) and code >= 500:
                add("ERR_5XX", f"{item.get('requestID')}")
            elif item.get("errorCode"):
                add("ERR_UNKNOWN", f"{item.get('requestID')} {item.get('errorCode')}")

    checked = probe.get("checkedAt")
    if isinstance(checked, (int, float)) and now - checked > 5 * 60_000:
        add("PROBE_STALE", f"probe is {(now - checked) / 60000:.0f} min old", checkedAt=checked)
    page_st = page_state(url)
    if page_st == "PAGE_UNKNOWN":
        add("PAGE_UNKNOWN", url)
    facts = {
        "orgId": org_id_from_probe(probe),
        "email": ((sess or {}).get("user") or {}).get("email"),
        "plan": (org_current or {}).get("plan") if isinstance(org_current, dict) else None,
        "role": (org_current or {}).get("role") if isinstance(org_current, dict) else None,
        "team": (org_current or {}).get("isTeam") if isinstance(org_current, dict) else None,
        "goProduct": (go or {}).get("product") if isinstance(go, dict) else None,
        "termEndsAt": (go or {}).get("termEndsAt") if isinstance(go, dict) else None,
        "cancelAtPeriodEnd": (go or {}).get("cancelAtPeriodEnd") if isinstance(go, dict) else None,
        "availableUSD": dollars((billing or {}).get("availableMicroCents")) if isinstance(billing, dict) else None,
        "meters": _meters(go) if isinstance(go, dict) else {},
        "useBalance": (go or {}).get("useBalance") if isinstance(go, dict) else None,
        "autoRecharge": (auto or {}).get("enabled") if isinstance(auto, dict) else None,
        "autoRechargeDetail": ({k: auto.get(k) for k in ("thresholdDollars", "rechargeAmountDollars", "pending", "failureReason")}
                               if isinstance(auto, dict) else None),
        "keys": [{"name": k.get("name"), "status": k.get("status"), "expiresAt": k.get("expiresAt"),
                  "permissions": k.get("permissions"), "scopes": k.get("scopes")} for k in keys],
        "sessionExpiresAt": (sess or {}).get("expiresAt") if isinstance(sess, dict) else None,
        "paymentAttempts": [{"type": a.get("attemptType"), "status": a.get("status"), "amountUSD": dollars(a.get("amountMicroCents"))}
                            for a in (attempts if isinstance(attempts, list) else [])],
        "activityGo": _activity_summary(_body(api, "activityGo")),
        "budgets": ((_body(api, "billingDrawer") or {}).get("budgets")
                    if isinstance(_body(api, "billingDrawer"), dict) else None),
        "checkedAt": probe.get("checkedAt") or now,
    }
    findings.sort(key=lambda f: -SEVERITY.get(f.severity, 1))
    return {"auth": auth, "page": page_st, "findings": [f.as_dict() for f in findings], "facts": facts}


def _has_tag(body: Any, tag: str) -> bool:
    return isinstance(body, dict) and body.get("_tag") == tag


def _parse_iso(s: str) -> Optional[float]:
    from datetime import datetime
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000
    except Exception:
        return None


def _recent(iso: Any, now_ms: float, days: int) -> bool:
    if not iso:
        return True
    t = _parse_iso(str(iso))
    return bool(t and now_ms - t <= days * 86400_000)


def _is_past(iso: Any, now_ms: float) -> bool:
    if not iso:
        return False
    t = _parse_iso(str(iso))
    return bool(t and t <= now_ms)


def _expires_soon(iso: Any, now_ms: float, days: int) -> bool:
    if not iso:
        return False
    t = _parse_iso(str(iso))
    return bool(t and 0 <= t - now_ms <= days * 86400_000)


def _activity_summary(body: Any) -> dict:
    if not isinstance(body, dict):
        return {}
    daily = body.get("daily") or []
    total = sum(int(d.get("totalCostMicroCents") or 0) for d in daily)
    today = daily[-1] if daily else {}
    return {"days": len(daily), "totalUSD": dollars(total),
            "lastDate": today.get("date"), "lastUSD": dollars(today.get("totalCostMicroCents")),
            "lastRequests": today.get("totalRequests")}


def _meters(go: dict) -> dict:
    out = {}
    meters = ((go.get("access") or {}).get("meters") or {})
    for name, m in meters.items():
        used = dollars(m.get("usedMicroCents"))
        limit = dollars(m.get("limitMicroCents"))
        p = pct(m.get("usedMicroCents"), m.get("limitMicroCents"))
        out[name] = {
            "usedUSD": used,
            "limitUSD": limit,
            "percent": p,
            "remainingUSD": (round(limit - used, 4)
                             if used is not None and limit is not None else None),
            "remainingPct": (round(100 - p, 1) if p is not None else None),
            "resetsAt": m.get("resetsAt"),
        }
    return out


# ---------------------------------------------------------------- receipts
# Write actions are gated by a receipt that binds the user's exact consent to
# the live values shown in the preview. The click script recomputes the token
# and refuses a missing, stale, or mismatched receipt.

MONEY_ACTION_RE = r"(?:充值|top\s?up|add credits|buy credits)"
KEY_ACTION_RE = r"(?:创建|新建|create|new)\s+key"
CANCEL_ACTION_RE = r"(?:取消|cancel)"
FULLMATCH_TAIL = r"[。.!！]?"
CANCEL_PHRASE = {"go": "go", "go-plus": "go plus", "go-teams": "go teams"}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _amount_atom(amount_usd: float) -> str:
    a = float(amount_usd)
    if a.is_integer():
        return rf"(?:{int(a)}|{a:.2f})"
    return rf"{a:.2f}"


def _amount_in(text: str, amount_usd: float) -> bool:
    return re.search(rf"(?<![\d.]){_amount_atom(amount_usd)}(?![\d.])", text) is not None


def _name_in(text: str, name: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(_norm(name))}(?![\w-])", text) is not None


def _load_receipt(path: str | Path, action: str, preview_ts_ms: int,
                  max_age_s: int, user_text: str | None = None) -> dict:
    rec = json.loads(Path(path).read_text())
    if rec.get("action") != action:
        raise ValueError(f"wrong receipt action: {rec.get('action')}")
    ts = rec.get("preview_ts")
    if not isinstance(ts, int):
        raise ValueError("receipt has no preview timestamp")
    if abs(time.time() * 1000 - ts) > max_age_s * 1000:
        raise ValueError("receipt older than 10 minutes")
    if preview_ts_ms is not None and ts != preview_ts_ms:
        raise ValueError("receipt timestamp does not match the preview")
    if user_text is not None and rec.get("user_text") is not None:
        if _norm(rec["user_text"]) != _norm(user_text):
            raise ValueError("receipt text does not match the confirmation")
    return rec


def credits_token(amount_usd: float, method_id: str) -> str:
    return hashlib.sha256(f"{amount_usd:.2f}|{method_id}".encode()).hexdigest()[:12]


def credits_total(amount_usd: float) -> dict:
    fee = round(amount_usd * 0.046 + 0.31, 2)
    return {"amount": round(amount_usd, 2), "fee": fee, "total": round(amount_usd + fee, 2)}


def write_receipt(path: str | Path, action: str, values: dict, user_text: str,
                  preview_ts_ms: int | None = None, preview_seen: bool = False) -> dict:
    if not preview_seen:
        raise ValueError("preview_seen must be True: show the dialog to the user first")
    rec = {"action": action, "values": values, "user_text": user_text,
           "preview_ts": int(time.time() * 1000) if preview_ts_ms is None else int(preview_ts_ms)}
    Path(path).write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    try:
        Path(path).chmod(0o600)
    except OSError:
        pass
    return rec


def confirm_money(user_text: str, amount_usd: float, method_id: str, receipt_path: str | Path,
                  preview_ts_ms: int, max_age_s: int = 600) -> dict:
    """Allowlist: the whole message must be the documented charge phrase."""
    text = _norm(user_text)
    pattern = rf"{MONEY_ACTION_RE}\s*\$?\s*{_amount_atom(amount_usd)}\s*(?:美元|元|usd|dollars)?{FULLMATCH_TAIL}"
    if not re.fullmatch(pattern, text):
        raise ValueError("confirmation must be exactly 充值 <amount> / top up <amount>")
    rec = _load_receipt(receipt_path, "credits", preview_ts_ms, max_age_s, user_text=user_text)
    if rec.get("values", {}).get("token") != credits_token(amount_usd, method_id):
        raise ValueError("receipt token mismatch")
    shown = rec.get("values", {}).get("total")
    if shown is not None and round(float(shown), 2) != credits_total(amount_usd)["total"]:
        raise ValueError("receipt total does not match the current fee")
    return rec


def _norm_ips(ips: list[str]) -> list[str]:
    return sorted({str(ip).strip().lower() for ip in (ips or []) if str(ip).strip()})


def key_token(name: str, permissions: str, expiry_days: int, ips: list[str]) -> str:
    """expiry_days=0 means Never; IPs are stripped, lower-cased and sorted."""
    raw = f"{name}|{permissions}|{int(expiry_days)}|{','.join(_norm_ips(ips))}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


def key_code(name: str, permissions: str, expiry_days: int, ips: list[str]) -> str:
    return key_token(name, permissions, expiry_days, ips)[:6]


def confirm_key_create(user_text: str, name: str, permissions: str, expiry_days: int,
                       ips: list[str], receipt_path: str | Path,
                       preview_ts_ms: int, max_age_s: int = 600) -> dict:
    text = _norm(user_text)
    code = key_code(name, permissions, expiry_days, ips)
    pattern = rf"{KEY_ACTION_RE}\s+{re.escape(_norm(name))}\s+#?{code}{FULLMATCH_TAIL}"
    if not re.fullmatch(pattern, text):
        raise ValueError(f"confirmation must be exactly 创建 key {name} #{code}")
    rec = _load_receipt(receipt_path, "key_create", preview_ts_ms, max_age_s, user_text=user_text)
    if rec.get("values", {}).get("token") != key_token(name, permissions, expiry_days, ips):
        raise ValueError("receipt token mismatch")
    return rec


def confirm_cancel_subscription(user_text: str, product: str, term_ends_at: str,
                                receipt_path: str | Path, preview_ts_ms: int,
                                max_age_s: int = 600) -> dict:
    text = _norm(user_text)
    phrase = CANCEL_PHRASE.get(product, product.lower())
    pattern = rf"{CANCEL_ACTION_RE}\s+{re.escape(phrase)}\s*(?:订阅|subscription){FULLMATCH_TAIL}"
    if not re.fullmatch(pattern, text):
        raise ValueError("confirmation must be exactly 取消 <plan> 订阅 / cancel <plan> subscription")
    rec = _load_receipt(receipt_path, "subscription_cancel", preview_ts_ms, max_age_s, user_text=user_text)
    want = hashlib.sha256(f"{product}|{term_ends_at}".encode()).hexdigest()[:12]
    if rec.get("values", {}).get("token") != want:
        raise ValueError("receipt token mismatch")
    return rec


def confirm_phrase(user_text: str, phrase: str, receipt_path: str | Path,
                   preview_ts_ms: int, action: str = "phrase", max_age_s: int = 600) -> dict:
    """Generic gate for money/security changes without a dedicated confirm_*.

    The agent shows the exact phrase and values, writes a receipt with that
    phrase, and requires the user to echo the phrase verbatim.
    """
    if _norm(user_text) != _norm(phrase):
        raise ValueError(f"confirmation must be exactly: {phrase}")
    return _load_receipt(receipt_path, action, preview_ts_ms, max_age_s, user_text=user_text)


# ---------------------------------------------------------------- report
def _fmt_usd(x: Any) -> str:
    return "?" if x is None else f"${float(x):.2f}"


def _fmt_pct(x: Any) -> str:
    return "?" if x is None else f"{float(x)}%"


def _fmt_bool(x: Any) -> str:
    return "?" if x is None else str(x).lower()


def quota(probe: dict, now_ms: int | None = None) -> str:
    """Compact remaining-quota view for Go plan meters."""
    res = classify(probe, now_ms)
    f = res["facts"]
    plan = f.get("plan") or "?"
    product = f.get("goProduct") or "none"
    plan_s = plan if product in (None, plan) else f"{plan} ({product})"
    credits = f.get("availableUSD")
    credits_s = "?" if credits is None else f"${credits:.2f}"
    lines = [f"plan: {plan_s} | credits: {credits_s} | extra-usage: {_fmt_bool(f.get('useBalance'))}"]
    meters = f.get("meters") or {}
    shown = False
    for name, label in (("fiveHour", "5h"), ("week", "week"), ("month", "month")):
        m = meters.get(name)
        if not m:
            continue
        shown = True
        if m.get("remainingUSD") is None:
            lines.append(f"{label}: ? (used {_fmt_pct(m.get('percent'))}, limit {_fmt_usd(m.get('limitUSD'))})")
        else:
            lines.append(f"{label}: left {_fmt_usd(m['remainingUSD'])} / {_fmt_usd(m.get('limitUSD'))} "
                         f"({m['remainingPct']}% left), used {_fmt_pct(m.get('percent'))}, "
                         f"resets {m.get('resetsAt')}")
    if not shown:
        states = {x["state"] for x in res["findings"]}
        lines.append("no Go meters" + (" (no subscription)" if "GO_NONE" in states else ""))
    return "\n".join(lines)


def report(probe: dict, now_ms: int | None = None) -> str:
    res = classify(probe, now_ms)
    f = res["facts"]
    lines = [f"url: {((probe.get('page') or {}).get('url'))}", f"page: {res['page']}"]
    checked = f.get("checkedAt")
    if isinstance(checked, (int, float)):
        age = max(0, (time.time() * 1000 - checked) / 60000)
        lines.append(f"checked: {checked} ({age:.0f} min ago)")
    plan = f.get("plan") or "?"
    product = f.get("goProduct") or "none"
    plan_s = plan if product in (None, plan) else f"{plan} ({product})"
    lines.append(f"account: {f.get('email')} | workspace: {f.get('orgId')} | plan: {plan_s} | role: {f.get('role')}")
    meters = f.get("meters") or {}
    for name, label in (("fiveHour", "5h"), ("week", "week"), ("month", "month")):
        m = meters.get(name)
        if m:
            line = f"{label}: {_fmt_pct(m.get('percent'))} ({_fmt_usd(m.get('usedUSD'))}/{_fmt_usd(m.get('limitUSD'))})"
            if m.get("remainingUSD") is not None:
                line += f", left {_fmt_usd(m['remainingUSD'])} ({m['remainingPct']}%)"
            lines.append(f"{line} resets {m.get('resetsAt')}")
    credits = f.get("availableUSD")
    credits_s = "?" if credits is None else f"${credits:.2f}"
    auto = f.get("autoRechargeDetail") or {}
    auto_s = _fmt_bool(f.get("autoRecharge"))
    if auto.get("failureReason"):
        auto_s += f" (failed: {auto['failureReason']})"
    elif auto.get("thresholdDollars") is not None:
        auto_s += f" (threshold ${auto['thresholdDollars']}, +${auto.get('rechargeAmountDollars')})"
    lines.append(f"credits: {credits_s} | extra-usage: {_fmt_bool(f.get('useBalance'))} | auto-recharge: {auto_s}")
    if f.get("termEndsAt"):
        lines.append(f"term ends: {f.get('termEndsAt')} | cancelAtPeriodEnd: {f.get('cancelAtPeriodEnd')}")
    budgets = f.get("budgets")
    if budgets:
        ws, personal = budgets.get("workspace"), budgets.get("personal")
        label = "none (unlimited)" if not ws and not personal else f"workspace={ws} personal={personal}"
        lines.append(f"budgets: {label}")
    act = f.get("activityGo") or {}
    if act:
        lines.append(f"activity: {act.get('days')} days, ${act.get('totalUSD')} total; "
                     f"{act.get('lastDate')} ${act.get('lastUSD')} / {act.get('lastRequests')} requests")
    keys = f.get("keys") or []
    if keys:
        lines.append("keys: " + "; ".join(f"{k['name']}={k['status']} (exp {k['expiresAt']})" for k in keys))
    health = [x for x in res["findings"] if not (x["state"].startswith("PAGE_") and x["state"] != "PAGE_UNKNOWN")]
    if health:
        lines.append("findings:")
        for x in health:
            lines.append(f"  [{x['severity']}] {x['state']} {x['detail']} -> {x['action']}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    import sys
    if len(argv) < 3 or argv[1] not in ("report", "json", "quota"):
        print("usage: oc_state.py report|json|quota PROBE.json")
        return 2
    cmd, path = argv[1], argv[2]
    try:
        probe = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read probe {path}: {exc}")
        return 2
    if cmd == "report":
        print(report(probe))
    elif cmd == "quota":
        print(quota(probe))
    else:
        print(json.dumps(classify(probe), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv))
