// OpenCode Console probe. Run with: ego-browser nodejs < scripts/probe.js
// Writes /tmp/oc_probe.json (mode 0600). GET-only; never types a password.
// One space "opencode console", page p1 (or the space's first managed page).
// Explicit workspace: write its id to /tmp/oc_org.txt before running.
const fs = await import("node:fs/promises");
const OUT = "/tmp/oc_probe.json";
const ORG_FILE = "/tmp/oc_org.txt";

const task = await taskSpace("opencode console");
const managed = await task.pages();
let page = managed.find((p) => p.label === "p1");
if (!page) page = await task.newPage();

async function goto(u) {
  await page.goto(u, { waitUntil: "domcontentloaded", timeout: 30000 }).catch(() => {});
  await page.waitForFunction(() => !document.body.innerText.includes("Loading workspace"), undefined, { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(700);
}

async function get(path, headers = {}) {
  return await page.evaluate(async ({ path, headers }) => {
    try {
      const r = await fetch(path, { headers: Object.assign({ accept: "application/json" }, headers), credentials: "include" });
      const text = await r.text();
      let body = null;
      try { body = JSON.parse(text); } catch { body = { raw: text.slice(0, 500) }; }
      return { status: r.status, body };
    } catch (e) { return { error: String(e) }; }
  }, { path, headers });
}

await goto("https://opencode.ai/console");

const api = {};
api.session = await get("/console/auth/session");
api.orgs = await get("/console/api/orgs");

const orgs = Array.isArray(api.orgs.body) ? api.orgs.body : [];
let explicitOrg = null;
try { explicitOrg = (await fs.readFile(ORG_FILE, "utf8")).trim() || null; } catch {}

const currentUrl = await page.url();
const urlMatch = currentUrl.match(/\/console\/(org_[A-Za-z0-9]+)/);
const urlOrg = urlMatch ? urlMatch[1] : null;
const known = new Set(orgs.map((o) => o.id));
const orgId = (explicitOrg && known.has(explicitOrg) ? explicitOrg : null)
  || (urlOrg && known.has(urlOrg) ? urlOrg : null)
  || (orgs.length === 1 ? orgs[0].id : null);
const orgAmbiguous = !orgId && orgs.length > 1;

if (orgId) {
  const h = { "x-org-id": orgId };
  await goto(`https://opencode.ai/console/${orgId}`);
  const paths = {
    orgCurrent: "/console/api/orgs/current",
    goStatus: "/console/api/go/status",
    activityGo: "/console/api/activity/go",
    billingStatus: "/console/api/billing/status",
    billingDrawer: "/console/api/billing/drawer/status",
    autoRecharge: "/console/api/billing/auto-recharge",
    serviceAccounts: "/console/api/service-accounts?page=1&pageSize=100",
    paymentAttempts: "/console/api/billing/payment-attempts",
    requestLogs: "/console/api/request-logs?limit=5&category=inference",
  };
  for (const [k, p] of Object.entries(paths)) api[k] = await get(p, h);
}

const probe = {
  checkedAt: Date.now(),
  probeVersion: 1,
  orgId,
  orgAmbiguous,
  orgs: orgs.map((o) => ({ id: o.id, name: o.name })),
  page: {
    url: await page.url(),
    title: await page.title(),
    text: await page.evaluate(() => document.body.innerText.slice(0, 1200)),
  },
  api,
};
await fs.writeFile(OUT, JSON.stringify(probe, null, 1), { mode: 0o600 });
await fs.chmod(OUT, 0o600);
console.log("probe written", OUT, "auth", api.session && api.session.status, "org", orgId, "ambiguous", orgAmbiguous);
