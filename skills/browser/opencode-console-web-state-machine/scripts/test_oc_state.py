import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import oc_state as oc

NOW = 1_796_710_800_000  # 2026-12-08T07:00:00Z


def iso(days: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime((NOW + days * 86400_000) / 1000))


def base_probe(**over):
    session = over.pop("session", {"status": 200, "body": {"expiresAt": iso(25), "user": {"email": "u@example.com"}}})
    orgs = over.pop("orgs", {"status": 200, "body": [{"id": "org_TEST"}]})
    org_current = over.pop("orgCurrent", {"status": 200, "body": {"org": {"id": "org_TEST", "plan": "go-plus"}, "role": "owner",
                                                                  "plan": "go-plus", "hasGoSubscription": True, "isTeam": False}})
    go = over.pop("goStatus", {"status": 200, "body": {
        "product": "go-plus", "termEndsAt": iso(26), "cancelAtPeriodEnd": False, "useBalance": True,
        "access": {"meters": {
            "fiveHour": {"limitMicroCents": 4_800_000_000, "usedMicroCents": 48_000_000, "resetsAt": iso(0.2)},
            "week": {"limitMicroCents": 12_000_000_000, "usedMicroCents": 600_000_000, "resetsAt": iso(5)},
            "month": {"limitMicroCents": 24_000_000_000, "usedMicroCents": 1_200_000_000, "resetsAt": iso(26)},
        }}}})
    billing = over.pop("billingStatus", {"status": 200, "body": {"availableMicroCents": 2_500_000_000}})
    auto = over.pop("autoRecharge", {"status": 200, "body": {"enabled": False}})
    accounts = over.pop("serviceAccounts", {"status": 200, "body": {"items": [
        {"account": {"id": "a1"}, "keys": [
            {"name": "k1", "status": "active", "expiresAt": iso(60), "permissions": "restricted", "scopes": ["models:request"]},
        ]}]}})
    logs = over.pop("requestLogs", {"status": 200, "body": {"items": []}})
    probe = {"checkedAt": NOW, "probeVersion": 1,
             "page": {"url": "https://opencode.ai/console/org_TEST/activity", "title": "Activity"},
             "api": {"session": session, "orgs": orgs, "orgCurrent": org_current, "goStatus": go,
                     "billingStatus": billing, "autoRecharge": auto, "serviceAccounts": accounts,
                     "members": {"status": 200, "body": {"items": []}}, "requestLogs": logs}}
    probe["api"].update(over)
    return probe


def states(res):
    return {f["state"] for f in res["findings"]}


class AuthAndWorkspace(unittest.TestCase):
    def test_healthy(self):
        res = oc.classify(base_probe(), now_ms=NOW)
        self.assertEqual(res["auth"], "AUTH_OK")
        self.assertIn("GO_ACTIVE", states(res))
        self.assertNotIn("CREDITS_ZERO", states(res))

    def test_auth_required(self):
        res = oc.classify(base_probe(session={"status": 401, "body": {"error": "unauthorized"}}), now_ms=NOW)
        self.assertEqual(res["auth"], "AUTH_REQUIRED")
        self.assertEqual(res["findings"][0]["severity"], "critical")

    def test_org_required(self):
        res = oc.classify(base_probe(orgCurrent={"status": 400, "body": {"_tag": "OrgRequired", "message": "x-org-id is required"}}), now_ms=NOW)
        self.assertIn("ORG_REQUIRED", states(res))

    def test_session_expiring(self):
        res = oc.classify(base_probe(session={"status": 200, "body": {"expiresAt": iso(3), "user": {"email": "u@example.com"}}}), now_ms=NOW)
        self.assertIn("AUTH_EXPIRING", states(res))


class PlanAndBilling(unittest.TestCase):
    def test_month_reached(self):
        p = base_probe()
        p["api"]["goStatus"]["body"]["access"]["meters"]["month"]["usedMicroCents"] = 24_000_000_000
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("GO_LIMIT_REACHED", states(res))

    def test_five_hour_warn(self):
        p = base_probe()
        p["api"]["goStatus"]["body"]["access"]["meters"]["fiveHour"]["usedMicroCents"] = 4_000_000_000
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("GO_LIMIT_WARN", states(res))

    def test_expired_session(self):
        res = oc.classify(base_probe(session={"status": 200, "body": {"expiresAt": iso(-1), "user": {"email": "u@example.com"}}}), now_ms=NOW)
        self.assertEqual(res["auth"], "AUTH_EXPIRED")

    def test_session_500(self):
        res = oc.classify(base_probe(session={"status": 500, "body": {"error": "oops"}}), now_ms=NOW)
        self.assertEqual(res["auth"], "AUTH_UNKNOWN")

    def test_empty_orgs(self):
        res = oc.classify(base_probe(orgs={"status": 200, "body": []}), now_ms=NOW)
        self.assertIn("ORG_REQUIRED", states(res))

    def test_past_key_is_expired(self):
        p = base_probe()
        p["api"]["serviceAccounts"]["body"]["items"][0]["keys"][0]["expiresAt"] = iso(-1)
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("KEY_EXPIRED", states(res))
        self.assertNotIn("KEY_EXPIRING", states(res))

    def test_cancel_pending(self):
        p = base_probe()
        p["api"]["goStatus"]["body"]["cancelAtPeriodEnd"] = True
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("CANCEL_PENDING", states(res))

    def test_credits_zero_and_extra_off(self):
        p = base_probe(billingStatus={"status": 200, "body": {"availableMicroCents": 0}})
        p["api"]["goStatus"]["body"]["useBalance"] = False
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("CREDITS_ZERO", states(res))
        self.assertNotIn("EXTRA_USAGE_OFF", states(res))  # no credits to spend anyway

    def test_payment_failed(self):
        p = base_probe(paymentAttempts={"status": 200, "body": [
            {"attemptType": "go_renewal", "status": "failed", "failureReason": "card_declined"}]})
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("PAYMENT_FAILED", states(res))

    def test_billing_overdue(self):
        res = oc.classify(base_probe(billingDrawer={"status": 200, "body": {"overdue": True}}), now_ms=NOW)
        self.assertIn("BILLING_OVERDUE", states(res))

    def test_no_go(self):
        res = oc.classify(base_probe(
            goStatus={"status": 404, "body": {"error": "not found"}},
            orgCurrent={"status": 200, "body": {"org": {"id": "org_TEST"}, "role": "owner", "hasGoSubscription": False}}), now_ms=NOW)
        self.assertIn("GO_NONE", states(res))


class KeysAndLogs(unittest.TestCase):
    def test_key_expiring(self):
        p = base_probe()
        p["api"]["serviceAccounts"]["body"]["items"][0]["keys"][0]["expiresAt"] = iso(3)
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("KEY_EXPIRING", states(res))

    def test_no_active_key(self):
        p = base_probe()
        p["api"]["serviceAccounts"]["body"]["items"][0]["keys"] = [
            {"name": "old", "status": "expired", "expiresAt": iso(-1)}]
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("KEY_MISSING", states(res))

    def test_key_readonly(self):
        p = base_probe()
        k = p["api"]["serviceAccounts"]["body"]["items"][0]["keys"][0]
        k["permissions"] = "read-only"; k["scopes"] = ["models:read"]
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("KEY_READONLY", states(res))

    def test_org_ambiguous(self):
        p = base_probe()
        p["orgAmbiguous"] = True; p["orgId"] = None
        p["api"]["orgs"]["body"] = [{"id": "org_A"}, {"id": "org_B"}]
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("ORG_AMBIGUOUS", states(res))

    def test_probe_stale(self):
        p = base_probe(); p["checkedAt"] = NOW - 6 * 60_000
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("PROBE_STALE", states(res))

    def test_page_account(self):
        self.assertEqual(oc.page_state("https://opencode.ai/console/account"), "PAGE_ACCOUNT")

    def test_err_rate_not_budget(self):
        p = base_probe(requestLogs={"status": 200, "body": {"items": [
            {"requestID": "r", "statusCode": 429, "errorCode": "rate_limit", "errorMessage": "Rate limit policy"},
            {"requestID": "r2", "statusCode": 429, "errorCode": "policy_budget_exceeded", "errorMessage": "Policy budget exceeded"},
        ]}})
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("ERR_429_RATE", states(res))
        self.assertIn("ERR_429_BUDGET", states(res))

    def test_renewal_and_low_credit(self):
        p = base_probe(billingStatus={"status": 200, "body": {"availableMicroCents": 300_000_000}})
        p["api"]["goStatus"]["body"]["termEndsAt"] = iso(2)
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("RENEWAL_SOON", states(res))
        self.assertIn("CREDITS_LOW", states(res))
        self.assertIn("AUTORECHARGE_OFF", states(res))

    def test_autorecharge_failed(self):
        res = oc.classify(base_probe(autoRecharge={"status": 200, "body": {"enabled": False, "failureReason": "card_declined"}}), now_ms=NOW)
        self.assertIn("AUTORECHARGE_FAILED", states(res))

    def test_invoiced_billing(self):
        res = oc.classify(base_probe(billingStatus={"status": 200, "body": {"canPurchaseCredits": False, "billingMode": "invoiced"}}), now_ms=NOW)
        self.assertIn("BILLING_INVOICED", states(res))

    def test_readonly_scopes_superset(self):
        p = base_probe()
        k = p["api"]["serviceAccounts"]["body"]["items"][0]["keys"][0]
        k["permissions"] = "restricted"; k["scopes"] = ["models:read", "usage:read"]
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("KEY_READONLY", states(res))

    def test_meters_missing(self):
        p = base_probe()
        p["api"]["goStatus"]["body"]["access"]["meters"] = {}
        res = oc.classify(p, now_ms=NOW)
        self.assertIn("GO_UNKNOWN", states(res))

    def test_org_forbidden_not_found(self):
        a = oc.classify(base_probe(orgCurrent={"status": 403, "body": {}}), now_ms=NOW)
        self.assertIn("ORG_FORBIDDEN", states(a))
        b = oc.classify(base_probe(orgCurrent={"status": 404, "body": {}}), now_ms=NOW)
        self.assertIn("ORG_NOT_FOUND", states(b))

    def test_err_401_rate_unknown(self):
        p = base_probe(requestLogs={"status": 200, "body": {"items": [
            {"requestID": "a", "statusCode": 401},
            {"requestID": "b", "statusCode": 429, "errorCode": "rate_limit"},
            {"requestID": "c", "statusCode": 418, "errorCode": "teapot"},
        ]}})
        res = oc.classify(p, now_ms=NOW)
        self.assertTrue({"ERR_401", "ERR_429_RATE", "ERR_UNKNOWN"} <= states(res))

    def test_page_unknown_finding(self):
        p = base_probe(); p["page"]["url"] = "https://opencode.ai/console/weird"
        res = oc.classify(p, now_ms=NOW)
        self.assertEqual(res["page"], "PAGE_UNKNOWN")
        self.assertIn("PAGE_UNKNOWN", states(res))

    def test_report_age_line(self):
        p = base_probe(); p["checkedAt"] = NOW - 6 * 60_000
        self.assertIn("checked:", oc.report(p, now_ms=NOW))

    def test_meter_remaining_fields(self):
        m = oc.classify(base_probe(), now_ms=NOW)["facts"]["meters"]["fiveHour"]
        self.assertAlmostEqual(m["remainingUSD"], 47.52)
        self.assertAlmostEqual(m["remainingPct"], 99.0)

    def test_report_shows_left_amount(self):
        text = oc.report(base_probe(), now_ms=NOW)
        self.assertIn("left $47.52 (99.0%)", text)
        self.assertIn("left $114.00 (95.0%)", text)

    def test_quota_view(self):
        text = oc.quota(base_probe(), now_ms=NOW)
        self.assertIn("plan: go-plus", text)
        self.assertIn("5h: left $47.52 / $48.00 (99.0% left)", text)
        self.assertIn("week: left $114.00 / $120.00 (95.0% left)", text)

    def test_quota_missing_meters(self):
        p = base_probe()
        p["api"]["goStatus"]["body"]["access"]["meters"] = {}
        self.assertIn("no Go meters", oc.quota(p, now_ms=NOW))

    def test_log_errors(self):
        p = base_probe(requestLogs={"status": 200, "body": {"items": [
            {"requestID": "r1", "statusCode": 402, "errorCode": "insufficient_funds"},
            {"requestID": "r2", "statusCode": 429, "errorCode": "policy_budget_exceeded"},
            {"requestID": "r3", "statusCode": 500, "errorCode": "upstream_error"},
            {"requestID": "r4", "statusCode": 403, "errorCode": "forbidden"},
        ]}})
        res = oc.classify(p, now_ms=NOW)
        self.assertTrue({"ERR_402", "ERR_429_BUDGET", "ERR_5XX", "ERR_403"} <= states(res))

    def test_pages(self):
        cases = {
            "/console/org_X/go": "PAGE_GO",
            "/console/org_X/settings/billing": "PAGE_BILLING",
            "/console/org_X/settings/service-accounts": "PAGE_KEYS",
            "/console/org_X/activity/logs": "PAGE_LOGS",
            "/docs/console/go": "PAGE_DOCS",
            "/console": "PAGE_ACTIVITY",
        }
        for path, want in cases.items():
            self.assertEqual(oc.page_state("https://opencode.ai" + path), want, path)


class Gates(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def _receipt(self, action, values, user_text=None, ts=None):
        self.ts = int(time.time() * 1000) if ts is None else ts
        p = self.tmp / "r.json"
        p.write_text(json.dumps({"action": action, "values": values, "user_text": user_text,
                                 "preview_ts": self.ts}))
        return p

    def test_money_ok(self):
        v = {"token": oc.credits_token(50, "pm_1")}
        p = self._receipt("credits", v)
        rec = oc.confirm_money("充值 $50.00", 50, "pm_1", p, self.ts)
        self.assertEqual(rec["action"], "credits")

    def test_money_wrong_amount(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
        with self.assertRaises(ValueError):
            oc.confirm_money("充值 $100", 50, "pm_1", p, self.ts)

    def test_money_negation(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
        with self.assertRaises(ValueError):
            oc.confirm_money("先不要充值 50", 50, "pm_1", p, self.ts)

    def test_money_stale(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")}, ts=int(time.time() * 1000) - 601_000)
        with self.assertRaises(ValueError):
            oc.confirm_money("充值 50", 50, "pm_1", p, self.ts)

    def test_key_ok(self):
        tok = oc.key_token("ci", "models", 90, [])
        p = self._receipt("key_create", {"token": tok})
        oc.confirm_key_create(f"创建 key ci #{oc.key_code('ci', 'models', 90, [])}", "ci", "models", 90, [], p, self.ts)

    def test_key_wrong_name(self):
        p = self._receipt("key_create", {"token": oc.key_token("ci", "models", 90, [])})
        with self.assertRaises(ValueError):
            oc.confirm_key_create(f"创建 key prod #{oc.key_code('ci', 'models', 90, [])}", "ci", "models", 90, [], p, self.ts)

    def test_cancel_ok(self):
        tok = __import__("hashlib").sha256(b"go-plus|2027-01-04T03:35:07.000Z").hexdigest()[:12]
        p = self._receipt("subscription_cancel", {"token": tok})
        oc.confirm_cancel_subscription("取消 Go Plus 订阅", "go-plus", "2027-01-04T03:35:07.000Z", p, self.ts)

    def test_money_question(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
        with self.assertRaises(ValueError):
            oc.confirm_money("充值 50 吗？", 50, "pm_1", p, self.ts)

    def test_amount_substring(self):
        p = self._receipt("credits", {"token": oc.credits_token(5, "pm_1")})
        with self.assertRaises(ValueError):
            oc.confirm_money("充值 50", 5, "pm_1", p, self.ts)

    def test_key_negation(self):
        p = self._receipt("key_create", {"token": oc.key_token("ci", "models", 90, [])})
        with self.assertRaises(ValueError):
            oc.confirm_key_create(f"不创建 key ci #{oc.key_code('ci', 'models', 90, [])}", "ci", "models", 90, [], p, self.ts)

    def test_key_prefix(self):
        p = self._receipt("key_create", {"token": oc.key_token("ci", "models", 90, [])})
        with self.assertRaises(ValueError):
            oc.confirm_key_create(f"创建 key ci-prod #{oc.key_code('ci', 'models', 90, [])}", "ci", "models", 90, [], p, self.ts)

    def test_key_question(self):
        p = self._receipt("key_create", {"token": oc.key_token("ci", "models", 90, [])})
        with self.assertRaises(ValueError):
            oc.confirm_key_create(f"创建 key ci #{oc.key_code('ci', 'models', 90, [])} 吗？", "ci", "models", 90, [], p, self.ts)

    def test_cancel_negation(self):
        tok = __import__("hashlib").sha256(b"go-plus|2027-01-04T03:35:07.000Z").hexdigest()[:12]
        p = self._receipt("subscription_cancel", {"token": tok})
        with self.assertRaises(ValueError):
            oc.confirm_cancel_subscription("不取消 Go Plus 订阅", "go-plus", "2027-01-04T03:35:07.000Z", p, self.ts)

    def test_cancel_wrong_plan(self):
        tok = __import__("hashlib").sha256(b"go-plus|2027-01-04T03:35:07.000Z").hexdigest()[:12]
        p = self._receipt("subscription_cancel", {"token": tok})
        with self.assertRaises(ValueError):
            oc.confirm_cancel_subscription("取消 Go 订阅", "go-plus", "2027-01-04T03:35:07.000Z", p, self.ts)

    def test_stale_receipt_fresh_arg(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
        rec = json.loads(p.read_text()); rec["preview_ts"] = int(time.time() * 1000) - 700_000
        p.write_text(json.dumps(rec))
        with self.assertRaises(ValueError):
            oc.confirm_money("充值 50", 50, "pm_1", p, self.ts)

    def test_cancel_english(self):
        tok = __import__("hashlib").sha256(b"go-plus|2027-01-04T03:35:07.000Z").hexdigest()[:12]
        p = self._receipt("subscription_cancel", {"token": tok})
        oc.confirm_cancel_subscription("cancel go plus subscription", "go-plus", "2027-01-04T03:35:07.000Z", p, self.ts)

    def test_cancel_question(self):
        tok = __import__("hashlib").sha256(b"go-plus|2027-01-04T03:35:07.000Z").hexdigest()[:12]
        p = self._receipt("subscription_cancel", {"token": tok})
        with self.assertRaises(ValueError):
            oc.confirm_cancel_subscription("取消 go plus 订阅吗", "go-plus", "2027-01-04T03:35:07.000Z", p, self.ts)

    def test_key_particle_question(self):
        p = self._receipt("key_create", {"token": oc.key_token("ci", "models", 90, [])})
        with self.assertRaises(ValueError):
            oc.confirm_key_create(f"创建 key ci #{oc.key_code('ci', 'models', 90, [])} 吗", "ci", "models", 90, [], p, self.ts)

    def test_money_english_negation(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
        with self.assertRaises(ValueError):
            oc.confirm_money("don't top up 50", 50, "pm_1", p, self.ts)

    def test_money_bare_no(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
        with self.assertRaises(ValueError):
            oc.confirm_money("no top up 50", 50, "pm_1", p, self.ts)

    def test_money_chinese_no(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
        with self.assertRaises(ValueError):
            oc.confirm_money("无需充值 50", 50, "pm_1", p, self.ts)

    def test_report_survives_missing_meters(self):
        p = base_probe()
        p["api"]["goStatus"]["body"]["access"]["meters"] = {"fiveHour": {"usedMicroCents": None, "limitMicroCents": None}}
        text = oc.report(p, now_ms=NOW)
        self.assertIn("5h:", text)

    def test_money_deferral_extra_words(self):
        for text in ("wait, top up 50", "hold on, top up 50", "先看看，充值 50",
                     "充值 50，等你确认", "充值 50 稍等", "充值 50 明天", "充值 50，谢谢"):
            p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
            with self.assertRaises(ValueError, msg=text):
                oc.confirm_money(text, 50, "pm_1", p, self.ts)

    def test_money_currency_suffix(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")})
        oc.confirm_money("充值50美元", 50, "pm_1", p, self.ts)

    def test_credits_total_mismatch(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1"), "total": 60.00})
        with self.assertRaises(ValueError):
            oc.confirm_money("充值 50", 50, "pm_1", p, self.ts)

    def test_key_missing_code(self):
        p = self._receipt("key_create", {"token": oc.key_token("ci", "models", 90, [])})
        with self.assertRaises(ValueError):
            oc.confirm_key_create("创建 key ci", "ci", "models", 90, [], p, self.ts)

    def test_key_code_binds_details(self):
        p = self._receipt("key_create", {"token": oc.key_token("ci", "models", 90, [])})
        wrong = oc.key_code("ci", "full", 365, [])
        with self.assertRaises(ValueError):
            oc.confirm_key_create(f"创建 key ci #{wrong}", "ci", "models", 90, [], p, self.ts)

    def test_receipt_text_binding(self):
        p = self._receipt("credits", {"token": oc.credits_token(50, "pm_1")}, user_text="充值 50")
        with self.assertRaises(ValueError):
            oc.confirm_money("充值 50.00", 50, "pm_1", p, self.ts)

    def test_fee(self):
        self.assertEqual(oc.credits_total(50), {"amount": 50, "fee": 2.61, "total": 52.61})
        self.assertEqual(oc.credits_total(10), {"amount": 10, "fee": 0.77, "total": 10.77})


if __name__ == "__main__":
    unittest.main(verbosity=2)
