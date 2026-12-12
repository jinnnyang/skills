// Favorites folder collection through Douyin's own JSON endpoints.
// Verified 2026-12-10: 14 pages x 20 = 262 items (172 video + 90 note),
// matching the rendered folder exactly. No DOM scrolling needed.
// fetchJson is shared with probe.js; collectFolderReport adds the
// declared-vs-collected reconciliation.

import { fetchJson } from "./probe.js";

function qs(params) {
  return new URLSearchParams(params).toString();
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchApi(page, path, { timeout = 25000, retries = 1 } = {}) {
  let res = await fetchJson(page, path, { timeout });
  for (let attempt = 0; attempt < retries && !res.json; attempt++) {
    await sleep(1500);
    res = await fetchJson(page, path, { timeout });
  }
  return res;
}

function compactAweme(d) {
  const video = d.video || {};
  const author = d.author || {};
  const stats = d.statistics || {};
  const cover = (video.raw_cover || video.origin_cover || video.cover || {}).url_list || [];
  return {
    id: String(d.aweme_id || ""),
    type: (d.images && d.images.length) ? "note" : "video",
    desc: d.desc || "",
    create_time: d.create_time || null,
    duration_ms: video.duration ?? null,
    width: video.width ?? null,
    height: video.height ?? null,
    cover_url: cover.length ? cover[cover.length - 1] : "",
    author: { nickname: author.nickname || "", unique_id: author.unique_id || "" },
    stats: {
      digg_count: stats.digg_count ?? null,
      collect_count: stats.collect_count ?? null,
      comment_count: stats.comment_count ?? null,
      share_count: stats.share_count ?? null
    }
  };
}

export async function listFolders(page, { maxPages = 20, count = 20, timeout = 25000 } = {}) {
  const folders = [];
  let cursor = 0;
  let hasMore = true;
  for (let pageNo = 0; hasMore && pageNo < maxPages; pageNo++) {
    const path = "/aweme/v1/web/collects/list/?" + qs({
      device_platform: "webapp", aid: "6383", channel: "channel_pc_web",
      cursor: String(cursor), count: String(count), update_version_code: "170400"
    });
    const res = await fetchApi(page, path, { timeout });
    if (!res || !res.json) throw new Error(`collects/list failed: ${res && (res.error || res.status)}`);
    for (const item of res.json.collects_list || []) {
      folders.push({
        id: String(item.collects_id_str || item.collects_id || ""),
        name: item.collects_name || "",
        total_number: item.total_number ?? null,
        item_type: item.item_type ?? null
      });
    }
    hasMore = !!res.json.has_more;
    const next = Number(res.json.cursor);
    cursor = Number.isFinite(next) ? next : cursor + count;
  }
  return folders;
}

export async function resolveFolder(page, name, options = {}) {
  const folders = await listFolders(page, options);
  return folders.find((f) => f.name === name) || null;
}

export async function collectFolder(page, collectsId, { maxPages = 100, count = 20, sleepMs = 500, timeout = 25000 } = {}) {
  const items = new Map();
  let cursor = 0;
  let hasMore = true;
  let pages = 0;
  for (; hasMore && pages < maxPages; pages++) {
    const path = "/aweme/v1/web/collects/video/list/?" + qs({
      device_platform: "webapp", aid: "6383", channel: "channel_pc_web",
      collects_id: String(collectsId), cursor: String(cursor), count: String(count),
      update_version_code: "170400"
    });
    const res = await fetchApi(page, path, { timeout });
    if (!res || !res.json || res.json.status_code !== 0) {
      throw new Error(`collects/video/list failed at cursor ${cursor}: ${res && (res.error || res.status || "bad json")}`);
    }
    const list = res.json.aweme_list || [];
    for (const detail of list) {
      const item = compactAweme(detail);
      if (item.id) items.set(item.id, item);
    }
    hasMore = !!res.json.has_more;
    const next = Number(res.json.cursor);
    cursor = Number.isFinite(next) && next > cursor ? next : cursor + count;
    if (hasMore && sleepMs) await new Promise((r) => setTimeout(r, sleepMs + Math.random() * sleepMs));
  }
  const arr = [...items.values()];
  const counts = arr.reduce((acc, item) => {
    acc[item.type] = (acc[item.type] || 0) + 1;
    return acc;
  }, {});
  return { folderId: String(collectsId), pages, total: arr.length, counts, items: arr };
}


export async function collectFolderReport(page, name, options = {}) {
  const folder = await resolveFolder(page, name, options);
  if (!folder) {
    return { ok: false, reason: "folder_not_found", name };
  }
  const result = await collectFolder(page, folder.id, options);
  const declared = Number(folder.total_number);
  const collected = result.total;
  const hasDeclared = Number.isFinite(declared);
  return {
    ok: true,
    folder,
    ...result,
    reconciliation: {
      declared_total: hasDeclared ? declared : null,
      collected_total: collected,
      missing_count: hasDeclared ? Math.max(declared - collected, 0) : null,
      surplus_count: hasDeclared ? Math.max(collected - declared, 0) : null,
      by_type: result.counts,
      note: "declared_total can include deleted or private items; the API list is authoritative for collectable items."
    }
  };
}
