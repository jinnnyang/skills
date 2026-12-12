// Continuous QR-login watcher for ego-browser.
// Usage: set SPACE_ID / LOGIN_URL / STATE_PATH, then run in the background:
//   ego-browser nodejs < watch_login.mjs > /tmp/watch.out 2>&1
const SPACE_ID = null;            // reuse the goal's TaskSpace; null creates one
const LOGIN_URL = "https://example.com/login";
const STATE_PATH = "/tmp/login_state.json";
const UUID_RE = /uuid%3D([0-9a-f-]+)/i; // adapt to the site's payload

const task = SPACE_ID === null ? await taskSpace("qr login relay") : await taskSpace(SPACE_ID);
const page = (await task.pages())[0] ?? await task.newPage();
const fs = await import("node:fs/promises");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function qrUuid() {
  try {
    return await page.evaluate(async (reSource) => {
      const c = document.querySelector("canvas");
      if (!c) return null;
      const det = new BarcodeDetector({ formats: ["qr_code"] });
      const codes = await det.detect(c);
      if (!codes.length) return null;
      const m = codes[0].rawValue.match(new RegExp(reSource, "i"));
      return m ? m[1] : codes[0].rawValue;
    }, UUID_RE.source);
  } catch {
    return null;
  }
}

async function save(state) {
  await fs.writeFile(STATE_PATH, JSON.stringify({ ...state, ts: Date.now() }));
}

await page.goto(LOGIN_URL, { timeout: 30000 });
await page.waitForTimeout(2500);

let uuid = await qrUuid();
await save({ status: "waiting", url: await page.url(), uuid });

const deadline = Date.now() + 12 * 60 * 1000;
let logged = false;
while (Date.now() < deadline) {
  await sleep(2000);
  let url = "";
  try {
    url = await page.url();
  } catch {
    continue;
  }
  if (!/login/i.test(url)) {
    logged = true;
    break;
  }
  const cur = await qrUuid();
  if (cur && cur !== uuid) {
    uuid = cur;
    await save({ status: "waiting", url, uuid, refreshed: true });
  }
}

const url = await page.url();
if (logged) {
  await save({ status: "logged_in", url, uuid });
  console.log("LOGGED IN", url);
} else {
  await save({ status: "timeout", url, uuid });
  console.log("TIMEOUT", url);
}
