// Shared Douyin detail/comment/media helpers.
// Uses fetchJson from probe.js for page-context APIs, and Node fetch for CDN.

import { fetchJson } from "./probe.js";

export const MEDIA_HEADERS = {
  Referer: "https://www.douyin.com/",
  "User-Agent":
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) " +
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
};

const DETAIL_COMMON = {
  device_platform: "webapp",
  aid: "6383",
  channel: "channel_pc_web",
  request_source: "600",
  origin_type: "video_page",
  update_version_code: "1704",
};

export function detailUrl(awemeId, originType = "video_page") {
  const qs = new URLSearchParams({
    ...DETAIL_COMMON,
    aweme_id: String(awemeId),
    origin_type: originType,
  });
  return `/aweme/v1/web/aweme/detail/?${qs}`;
}

export function commentUrl(awemeId, cursor = 0, count = 20) {
  const qs = new URLSearchParams({
    ...DETAIL_COMMON,
    aweme_id: String(awemeId),
    cursor: String(cursor),
    count: String(count),
    item_type: "0",
  });
  return `/aweme/v1/web/comment/list/?${qs}`;
}

export function pickPlayUrl(detail) {
  const video = (detail || {}).video || {};
  for (const key of ["play_addr_h264", "play_addr_256", "play_addr"]) {
    const urls = ((video[key] || {}).url_list || []);
    if (urls.length) return String(urls[urls.length - 1]);
  }
  return "";
}

export async function fetchDetail(page, awemeId, { timeout = 20000, originType = "video_page" } = {}) {
  const res = await fetchJson(page, detailUrl(awemeId, originType), { timeout });
  if (res.error) return { error: res.error, res };
  if (!res.json) {
    return { error: `non-json ${res.status} ${res.ctype || ""}`, res };
  }
  if (res.json.status_code !== 0) {
    return { error: `status_code=${res.json.status_code}`, res, json: res.json };
  }
  return { res, json: res.json, detail: res.json.aweme_detail || null };
}

export async function fetchComments(page, awemeId, cursor = 0, count = 20, { timeout = 20000 } = {}) {
  const res = await fetchJson(page, commentUrl(awemeId, cursor, count), { timeout });
  if (res.error) return { error: res.error, res };
  if (!res.json) return { error: `non-json ${res.status} ${res.ctype || ""}`, res };
  if (res.json.status_code !== 0) return { error: `status_code=${res.json.status_code}`, res, json: res.json };
  return { res, json: res.json, comments: res.json.comments || [] };
}

export async function checkMedia(url, { timeout = 15000 } = {}) {
  if (!url) return { ok: false, error: "empty media url" };
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const res = await fetch(url, {
      headers: { ...MEDIA_HEADERS, Range: "bytes=0-2047" },
      signal: controller.signal,
    });
    const buf = Buffer.from(await res.arrayBuffer());
    const ftyp = buf.length >= 12 && buf.slice(4, 8).toString() === "ftyp";
    return { ok: res.ok && ftyp, status: res.status, ctype: res.headers.get("content-type") || "", bytes: buf.length, ftyp };
  } catch (error) {
    return { ok: false, error: String(error) };
  } finally {
    clearTimeout(timer);
  }
}

export async function downloadVideo(url, dest, { timeout = 10 * 60 * 1000 } = {}) {
  if (!url) throw new Error("empty media url");
  const fs = await import("node:fs/promises");
  const path = await import("node:path");
  const { Readable } = await import("node:stream");
  const { pipeline } = await import("node:stream/promises");
  const { createWriteStream } = await import("node:fs");

  await fs.mkdir(path.dirname(dest), { recursive: true });
  const tmp = `${dest}.part`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const res = await fetch(url, { headers: MEDIA_HEADERS, signal: controller.signal });
    if (!res.ok || !res.body) throw new Error(`media HTTP ${res.status}`);
    await pipeline(Readable.fromWeb(res.body), createWriteStream(tmp));

    const stat = await fs.stat(tmp);
    if (stat.size <= 100 * 1024) throw new Error(`media too small: ${stat.size}`);
    const handle = await fs.open(tmp, "r");
    const head = Buffer.alloc(12);
    try { await handle.read(head, 0, 12, 0); } finally { await handle.close(); }
    if (head.slice(4, 8).toString() !== "ftyp") throw new Error("missing ftyp");

    await fs.rename(tmp, dest);
    return { bytes: stat.size, status: res.status };
  } catch (error) {
    await fs.rm(tmp, { force: true }).catch(() => {});
    throw error;
  } finally {
    clearTimeout(timer);
  }
}
