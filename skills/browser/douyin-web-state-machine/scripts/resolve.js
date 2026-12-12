// Resolve a user-supplied Douyin target.
//
// v.douyin.com links need a real browser redirect; this helper follows one
// and returns the final /video/ or /note/ identity. Full URLs and bare IDs are
// returned without navigation. Keep this in sync with classify_target() in
// scripts/douyin_state.py (Python is the source of truth).

const VIDEO_RE = /^https?:\/\/(?:www\.)?douyin\.com\/video\/(\d+)/i;
const NOTE_RE = /^https?:\/\/(?:www\.)?douyin\.com\/note\/(\d+)/i;
const SHARE_VIDEO_RE = /^https?:\/\/(?:www\.|m\.)?(?:douyin\.com|iesdouyin\.com)\/share\/video\/(\d+)/i;
const SHARE_NOTE_RE = /^https?:\/\/(?:www\.|m\.)?(?:douyin\.com|iesdouyin\.com)\/share\/note\/(\d+)/i;
const SHARE_FORWARD_RE = /^https?:\/\/(?:www\.)?douyin\.com\/share\/forward\/(\d+)/i;
const SHORT_RE = /^https?:\/\/v\.douyin\.com\/([A-Za-z0-9_-]+)(?:[/?#]|$)/i;
const MODAL_ID_RE = /[?&]modal_id=(\d+)/;


// kind: video | note | forward | short | favorites | search | invalid
// forward = /share/forward/<id>; the id is known, video vs note is not.
export function classifyTarget(value) {
  const raw = String(value || "").trim();
  const out = { input: raw, kind: "invalid", aweme_id: "", short_code: "", url: "" };
  if (!raw) return out;

  if (/^\d{10,}$/.test(raw)) {
    out.kind = "video";
    out.aweme_id = raw;
    out.url = `https://www.douyin.com/video/${raw}`;
    return out;
  }

  let m = raw.match(SHORT_RE);
  if (m) {
    out.kind = "short";
    out.short_code = m[1];
    out.url = raw;
    return out;
  }

  if (/^https?:\/\/(?:www\.)?douyin\.com\/user\/self/i.test(raw)) {
    out.kind = "favorites";
    out.url = raw;
    return out;
  }
  if (/^https?:\/\/(?:www\.)?douyin\.com\/search\//i.test(raw)) {
    out.kind = "search";
    out.url = raw;
    return out;
  }

  for (const [re, kind] of [
    [VIDEO_RE, "video"],
    [NOTE_RE, "note"],
    [SHARE_VIDEO_RE, "video"],
    [SHARE_NOTE_RE, "note"],
    [SHARE_FORWARD_RE, "forward"],
  ]) {
    m = raw.match(re);
    if (m) {
      out.kind = kind;
      out.aweme_id = m[1];
      out.url = `https://www.douyin.com/${kind === "note" ? "note" : "video"}/${m[1]}`;
      return out;
    }
  }

  m = raw.match(MODAL_ID_RE);
  if (m) {
    out.kind = "video";
    out.aweme_id = m[1];
    out.url = `https://www.douyin.com/video/${m[1]}`;
  }
  return out;
}


export async function resolveTarget(page, input, { timeout = 45000, settleMs = 2000 } = {}) {
  const target = classifyTarget(input);
  if (target.kind !== "short") {
    return {
      ...target,
      resolved: target.kind === "video" || target.kind === "note" || target.kind === "forward"
    };
  }

  await page.goto(target.url, { waitUntil: "domcontentloaded", timeout });
  await page.waitForTimeout(settleMs);

  let finalUrl = "";
  try {
    finalUrl = await page.evaluate(() => location.href);
  } catch (e) {
    finalUrl = String(await page.url());
  }

  let finalTarget = classifyTarget(finalUrl);
  if (finalTarget.kind === "invalid") {
    try {
      const canonical = await page.evaluate(
        () => document.querySelector('link[rel="canonical"]')?.href || ""
      );
      if (canonical) finalTarget = classifyTarget(canonical);
    } catch (e) {}
  }

  return {
    ...finalTarget,
    input: target.input,
    short_url: target.url,
    short_code: target.short_code,
    final_url: finalUrl,
    resolved:
      finalTarget.kind === "video" ||
      finalTarget.kind === "note" ||
      finalTarget.kind === "forward"
  };
}


export async function resolveToAwemeId(page, input, options = {}) {
  const target = await resolveTarget(page, input, options);
  return target.aweme_id || "";
}
