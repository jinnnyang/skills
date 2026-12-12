// Read-only GitHub page probe for the state machine.
// Usage: ego-browser nodejs < scripts/probe_page.js
// Single URL: <tmp>/github_state_machine/url.txt
// Batch: JSON array in <tmp>/github_state_machine/urls.json
// Writes page_probe.json (single) or page_probes.json (batch) in the same dir.
// This file owns selectors only. URL/text patterns belong to classify.py.

const fs = await import("node:fs");
const os = await import("node:os");
const path = await import("node:path");

const stateDir = path.join(os.tmpdir(), "github_state_machine");
fs.mkdirSync(stateDir, { recursive: true });
const urlPath = path.join(stateDir, "url.txt");
const urlsPath = path.join(stateDir, "urls.json");
const outOne = path.join(stateDir, "page_probe.json");
const outMany = path.join(stateDir, "page_probes.json");

let targets = [];
try {
  const arr = JSON.parse(fs.readFileSync(urlsPath, "utf8"));
  if (Array.isArray(arr)) targets = arr;
} catch {}
if (!targets.length) {
  try {
    const one = fs.readFileSync(urlPath, "utf8").trim();
    if (one) targets = [one];
  } catch {}
}
if (!targets.length) targets = [null];

const entry = (await listTaskSpaces()).find((s) => s.name === "GitHub state machine");
const task = entry ? await taskSpace(entry.id) : await taskSpace("GitHub state machine");
const labelPath = path.join(stateDir, "page_label.txt");
let wantedLabel = null;
try { wantedLabel = fs.readFileSync(labelPath, "utf8").trim() || null; } catch {}
const pages = await task.pages();
const page = (wantedLabel && pages.find((p) => p.label === wantedLabel))
  || pages[pages.length - 1]
  || task.page("p1");

async function snapshot(page) {
  return page.evaluate(() => {
    const txt = (el) => (el.innerText || el.getAttribute("aria-label") || el.getAttribute("title") || "").trim().replace(/\s+/g, " ").slice(0, 200);
    const vis = (el) => {
      const r = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none";
    };
    const body = document.body.innerText || "";
    const inputs = [...document.querySelectorAll("input,textarea,select")].filter(vis).map((e) => ({
      tag: e.tagName.toLowerCase(), type: e.type || "", name: e.name || "",
      placeholder: e.placeholder || "", aria: e.getAttribute("aria-label") || "",
      autocomplete: e.getAttribute("autocomplete") || "",
      value: e.value ? String(e.value).slice(0, 80) : ""
    }));
    const buttons = [...document.querySelectorAll("button,[role=button]")].filter(vis).map((b) => ({
      text: txt(b), disabled: !!b.disabled, aria: b.getAttribute("aria-label") || ""
    })).slice(0, 100);
    const headings = [...document.querySelectorAll("h1,h2,h3")].filter(vis).map((h) => txt(h)).filter(Boolean).slice(0, 30);
    const links = [...document.querySelectorAll("a[href]")].filter(vis).map((a) => ({ text: txt(a), href: a.href })).slice(0, 150);
    const blanks = [...document.querySelectorAll('[class*="Blankslate"], .blankslate, [data-testid="blankslate"]')].filter(vis);
    const blankslateText = blanks.map((el) => (el.innerText || "").trim().replace(/\s+/g, " ")).filter(Boolean).join(" ").slice(0, 500);
    return {
      probe_version: 1,
      url: location.href,
      title: document.title,
      text: body.trim().replace(/\s+/g, " ").slice(0, 6000),
      headings,
      buttons,
      inputs,
      links,
      captcha: !!document.querySelector('iframe[src*="captcha"], #captcha, [data-testid*="captcha"]'),
      blankslate: blanks.length > 0,
      blankslate_text: blankslateText,
      results_count: (document.querySelector('[data-testid="results-count"], [data-testid="search-sub-header"]')?.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 120)
    };
  });
}

const results = [];
for (const target of targets) {
  let httpStatus = null;
  let navigationError = null;
  if (target) {
    try {
      const resp = await page.goto(target, { timeout: 20000, waitUntil: "domcontentloaded" });
      httpStatus = resp && (typeof resp.status === "function" ? resp.status() : resp.status);
      if (httpStatus === undefined) httpStatus = null;
      await page.waitForLoadState("domcontentloaded", { timeout: 8000 }).catch(() => {});
      await page.waitForTimeout(500);
    } catch (e) {
      navigationError = String(e);
    }
  }
  let data;
  try {
    data = await snapshot(page);
  } catch (e) {
    data = { probe_version: 1, url: null, title: null, text: "", headings: [], buttons: [], inputs: [], links: [], captcha: false, blankslate: false };
  }
  data.requested_url = target;
  data.http_status = httpStatus;
  data.navigation_error = navigationError;
  results.push(data);
}

const out = results.length === 1 ? results[0] : results;
fs.writeFileSync(results.length === 1 ? outOne : outMany, JSON.stringify(out, null, 2));
console.log(JSON.stringify(out, null, 2));
