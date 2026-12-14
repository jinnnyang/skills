
// Collect a Douyin creator's works as a source snapshot.
// Run with: ego-browser nodejs < <file>  (PARAMS is replaced by douyin_to_wiki.py)
const PARAMS = __PARAMS__;

const task = await taskSpace(PARAMS.spaceName);
const page = task.page("p1");
await page.goto(PARAMS.url, { timeout: 45000 });
await page.waitForTimeout(PARAMS.initialWaitMs || 3500);

const extract = () => {
  const bodyText = document.body.innerText || "";
  const declaredMatch = bodyText.match(/作品\s*(\d+)/);
  const declared = declaredMatch ? Number(declaredMatch[1]) : null;

  const groups = new Map();
  for (const a of document.querySelectorAll('a[href*="/video/"], a[href*="/note/"]')) {
    const li = a.closest("li");
    if (!li) continue;
    const cls = String(li.className || "");
    if (!groups.has(cls)) groups.set(cls, []);
    groups.get(cls).push({ a, li });
  }

  let best = null;
  for (const rows of groups.values()) {
    const head = (rows[0].li.innerText || "").trim();
    if (/^(热门|广告|直播)/.test(head)) continue;
    if (!best || rows.length > best.length) best = rows;
  }
  if (!best) return { ok: false, error: "no author cards", declared };

  const seen = new Set();
  const items = [];
  for (const { a, li } of best) {
    const href = a.href.split("?")[0];
    if (seen.has(href)) continue;
    seen.add(href);
    const idMatch = href.match(/\/(?:video|note)\/(\d+)/);
    if (!idMatch) continue;
    let text = (li.innerText || "").replace(/\s+/g, " ").trim();
    const pinned = text.startsWith("置顶");
    if (pinned) text = text.slice(2).trim();
    text = text.replace(/^[\d.]+\s*万?\s+/, "").trim();
    items.push({
      id: idMatch[1],
      type: href.includes("/note/") ? "note" : "video",
      url: href,
      desc: text.slice(0, 300),
      pinned,
    });
  }
  const nameMatch = (document.title || "").match(/^(.*?)的抖音/);
  return { ok: true, name: nameMatch ? nameMatch[1].trim() : "", declared, items };
};

let stable = 0;
let last = 0;
const declaredTarget = await page.evaluate(() => {
  const m = (document.body.innerText || "").match(/作品\s*(\d+)/);
  return m ? Number(m[1]) : null;
});
for (let i = 0; i < (PARAMS.maxScrolls || 100) && stable < (PARAMS.stableRounds || 8); i++) {
  const n = await page.evaluate(() => {
    const el = document.querySelector(".route-scroll-container");
    if (el) {
      el.scrollBy(0, 500);
      if (el.scrollTop + el.clientHeight >= el.scrollHeight - 4) {
        el.scrollTop = el.scrollHeight;
        el.dispatchEvent(new Event("scroll", { bubbles: true }));
      }
    }
    const groups = new Map();
    for (const a of document.querySelectorAll('a[href*="/video/"], a[href*="/note/"]')) {
      const li = a.closest("li");
      if (!li) continue;
      const cls = String(li.className || "");
      if (!groups.has(cls)) groups.set(cls, []);
      groups.get(cls).push(li);
    }
    let best = 0;
    for (const rows of groups.values()) {
      const head = (rows[0].innerText || "").trim();
      if (/^(热门|广告|直播)/.test(head)) continue;
      best = Math.max(best, rows.length);
    }
    return best;
  });
  if (n === last) stable++; else { stable = 0; last = n; }
  if (declaredTarget) {
    if (n >= declaredTarget) break;
    stable = 0; // do not stop early while below the declared work count
  }
  await page.waitForTimeout(PARAMS.scrollWaitMs || 1600);
}

const result = await page.evaluate(extract);
if (result.ok) {
  result.url = PARAMS.url;
  result.collected_at = new Date().toISOString();
  result.declared = result.declared ?? null;
  result.items = result.items || [];
}
console.log("RESULT " + JSON.stringify(result));
