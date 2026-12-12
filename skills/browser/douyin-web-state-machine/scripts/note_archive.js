// Note (图文) archive helpers for douyin-web-state-machine.
// The browser stays on one healthy /note/<seed> page; each note is fetched by
// aweme_id through the detail API and its images are downloaded immediately.

import * as fs from "node:fs/promises";
import * as path from "node:path";
import * as zlib from "node:zlib";
import { createHash } from "node:crypto";
import { fetchDetail } from "./media.js";

const IMAGE_HEADERS = {
  Referer: "https://www.douyin.com/",
  "User-Agent":
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) " +
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
  Accept: "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
};

const IMAGE_NAME = /^\d{3}\.(jpg|jpeg|png|webp|gif|avif|heic)$/i;

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function gaussian() {
  const u1 = Math.max(Math.random(), 1e-12);
  const u2 = Math.random();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Real viewing time is right-skewed: many quick skips, fewer long reads.
// A single uniform or normal draw is a poor fit, so use a small mixture of
// truncated normals: quick skim, normal read, interested read.
function randomDwell(minMs = 2000, maxMs = 45000) {
  const low = Math.max(0, Number(minMs) || 0);
  const high = Math.max(low, Number(maxMs) || low);
  const r = Math.random();
  const mean = r < 0.35 ? 3000 : (r < 0.85 ? 9000 : 18000);
  const sd = r < 0.35 ? 800 : (r < 0.85 ? 3000 : 5000);
  for (let i = 0; i < 8; i++) {
    const value = mean + sd * gaussian();
    if (value >= low && value <= high) return Math.round(value);
  }
  return Math.min(high, Math.max(low, Math.round(mean)));
}

function nowIso() {
  return new Date().toISOString();
}

function uidHash(value) {
  return createHash("sha256").update(String(value || "")).digest("hex").slice(0, 16);
}

function detectImageExt(buf) {
  if (buf.length >= 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return "jpg";
  if (buf.length >= 8 && buf.slice(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))) return "png";
  if (buf.length >= 6 && buf.slice(0, 6).toString("ascii") === "GIF87a") return "gif";
  if (buf.length >= 6 && buf.slice(0, 6).toString("ascii") === "GIF89a") return "gif";
  if (buf.length >= 12 && buf.slice(0, 4).toString("ascii") === "RIFF" && buf.slice(8, 12).toString("ascii") === "WEBP") return "webp";
  if (buf.length >= 12 && buf.slice(4, 8).toString("ascii") === "ftyp") {
    const brand = buf.slice(8, 12).toString("ascii").toLowerCase();
    if (brand.includes("avif")) return "avif";
    if (brand.includes("heic") || brand.includes("heix") || brand.includes("mif1")) return "heic";
  }
  return "";
}

function pickImageUrl(image) {
  // `download_url_list` is the watermarked "save" variant. Prefer `url_list`,
  // which is the clean viewer image; fall back to the download list only when
  // the viewer list is empty.
  const lists = [image && image.url_list, image && image.download_url_list]
    .filter((list) => Array.isArray(list) && list.length);
  for (const list of lists) {
    const urls = list.map(String).filter((url) => /^https?:\/\//.test(url));
    const jpeg = urls.find((url) => /\.jpe?g(\?|$)/i.test(url) && !/:q75\.webp/i.test(url));
    if (jpeg) return jpeg;
    const original = urls.find((url) => !/:q75\.webp/i.test(url) && !/\.webp(\?|$)/i.test(url));
    if (original) return original;
    if (urls.length) return urls[urls.length - 1];
  }
  return "";
}

function pickCover(detail) {
  const video = (detail && detail.video) || {};
  for (const key of ["raw_cover", "origin_cover", "cover", "dynamic_cover"]) {
    const urls = ((video[key] || {}).url_list || []).filter((url) => /^https?:\/\//.test(String(url)));
    if (urls.length) return String(urls[urls.length - 1]);
  }
  return "";
}

function compactAuthor(author) {
  author = author || {};
  return {
    nickname: String(author.nickname || ""),
    unique_id: String(author.unique_id || ""),
    uid_hash: uidHash(author.uid || author.sec_uid || ""),
  };
}

function compactStats(stats) {
  stats = stats || {};
  return {
    digg_count: stats.digg_count ?? null,
    collect_count: stats.collect_count ?? null,
    comment_count: stats.comment_count ?? null,
    share_count: stats.share_count ?? null,
  };
}

function noteTitle(detail) {
  return String((detail && detail.desc) || "").replace(/\s+/g, " ").trim() || "(无标题图文)";
}

function noteMarkdown(detail, record) {
  const lines = [
    `# ${noteTitle(detail)}`,
    "",
    `- 作者：${record.author.nickname || "(未知作者)"}`,
    `- 原链接：${record.url}`,
    `- 发布时间：${record.create_time ? new Date(record.create_time * 1000).toISOString() : ""}`,
    `- 图片：${record.image_count} 张（已下载 ${record.downloaded_count} 张）`,
    `- 状态：${record.status}`,
    "",
    "## 正文",
    "",
    String(record.desc || "").trim() || "（正文为空）",
    "",
    "## 图片",
    "",
  ];
  for (const image of record.images) {
    const label = String(image.index).padStart(3, "0");
    if (image.file) {
      lines.push(`![${label}](${image.file})`);
    } else {
      lines.push(`- ${label}：未下载${image.error ? `（${image.error}）` : ""}`);
    }
  }
  lines.push("");
  return lines.join("\n");
}

async function readJson(file) {
  try {
    return JSON.parse(await fs.readFile(file, "utf8"));
  } catch (error) {
    return null;
  }
}

async function writeJson(file, value) {
  await fs.mkdir(path.dirname(file), { recursive: true });
  const tmp = `${file}.tmp`;
  await fs.writeFile(tmp, JSON.stringify(value, null, 2));
  await fs.rename(tmp, file);
}

async function exists(file) {
  try {
    await fs.access(file);
    return true;
  } catch (error) {
    return false;
  }
}

async function downloadImage(url, noteDir, index) {
  if (!url) throw new Error("empty image url");
  const res = await fetch(url, { headers: IMAGE_HEADERS, signal: AbortSignal.timeout(45000) });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const buf = Buffer.from(await res.arrayBuffer());
  if (buf.length < 1024) throw new Error(`image too small: ${buf.length}`);
  const ext = detectImageExt(buf);
  if (!ext) throw new Error(`not an image: ${res.headers.get("content-type") || "unknown"}`);
  const name = `${String(index).padStart(3, "0")}.${ext}`;
  const file = path.join(noteDir, "images", name);
  const rel = path.join("images", name).split(path.sep).join("/");
  await fs.mkdir(path.dirname(file), { recursive: true });
  const tmp = `${file}.part`;
  await fs.writeFile(tmp, buf);
  await fs.rename(tmp, file);
  return {
    file: rel,
    bytes: buf.length,
    sha256: createHash("sha256").update(buf).digest("hex"),
    content_type: res.headers.get("content-type") || "",
  };
}

async function noteRecord(detail, noteDir, old, noImages = false) {
  const awemeId = String(detail.aweme_id || "");
  const images = Array.isArray(detail.images) ? detail.images : [];
  const oldByIndex = new Map(((old && old.images) || []).map((image) => [Number(image.index), image]));
  const records = [];
  for (let i = 0; i < images.length; i++) {
    const image = images[i] || {};
    const index = i + 1;
    const oldImage = oldByIndex.get(index) || {};
    const existingFile = oldImage.file ? path.join(noteDir, oldImage.file) : "";
    if (existingFile && await exists(existingFile) && !old?.refresh_images) {
      records.push({ ...oldImage, index, source_url: pickImageUrl(image), uri: String(image.uri || oldImage.uri || "") });
      continue;
    }
    let downloaded = null;
    let error = "";
    const url = pickImageUrl(image);
    if (!noImages) {
      try {
        downloaded = await downloadImage(url, noteDir, index);
      } catch (e) {
        error = String(e);
      }
    }
    records.push({
      index,
      source_url: url,
      uri: String(image.uri || ""),
      width: image.width ?? null,
      height: image.height ?? null,
      file: downloaded?.file || "",
      bytes: downloaded?.bytes ?? null,
      sha256: downloaded?.sha256 || "",
      content_type: downloaded?.content_type || "",
      status: noImages ? "metadata_only" : (downloaded ? "downloaded" : "failed"),
      error,
    });
  }
  // Remove numbered images that are no longer referenced.
  const keep = new Set(records.map((image) => image.file).filter(Boolean).map((file) => path.basename(file)));
  try {
    for (const name of await fs.readdir(path.join(noteDir, "images"))) {
      if (IMAGE_NAME.test(name) && !keep.has(name)) await fs.unlink(path.join(noteDir, "images", name));
    }
  } catch (e) {}

  const downloadedCount = records.filter((image) => image.file).length;
  const status = downloadedCount === images.length && images.length > 0 ? "complete" : (downloadedCount ? "partial" : "failed");
  return {
    schema_version: 1,
    aweme_id: awemeId,
    type: "note",
    url: `https://www.douyin.com/note/${awemeId}`,
    title: noteTitle(detail),
    desc: String(detail.desc || ""),
    create_time: detail.create_time ?? null,
    author: compactAuthor(detail.author),
    stats: compactStats(detail.statistics),
    width: detail.width ?? null,
    height: detail.height ?? null,
    cover_url: pickCover(detail),
    image_count: images.length,
    downloaded_count: downloadedCount,
    bytes: records.reduce((sum, image) => sum + (image.bytes || 0), 0),
    images: records,
    status,
    summary_status: "pending",
    raw_file: `raw/${awemeId}.json.gz`,
    updated_at: nowIso(),
  };
}

export async function downloadNote(page, id, { root, refresh = false, noImages = false, refreshImages = false } = {}) {
  const awemeId = String(id || "").trim();
  if (!awemeId) return { ok: false, id: awemeId, error: "empty id" };
  const noteDir = path.join(root, "notes", awemeId);
  const jsonPath = path.join(noteDir, "note.json");
  const old = await readJson(jsonPath);
  if (!refresh && old && old.status === "complete" && old.images?.every((image) => image.file && !image.file.includes(".."))) {
    const allExist = await Promise.all(old.images.map((image) => exists(path.join(noteDir, image.file))));
    if (allExist.every(Boolean)) return { ok: true, id: awemeId, skipped: true, status: "complete" };
  }

  const detailResult = await fetchDetail(page, awemeId, { originType: "note_page", timeout: 25000 });
  if (detailResult.error) return { ok: false, id: awemeId, stage: "detail", error: detailResult.error };
  const detail = detailResult.detail;
  if (!detail) return { ok: false, id: awemeId, stage: "unavailable", error: "unavailable" };
  if (!(detail.images || []).length) return { ok: false, id: awemeId, stage: "type", error: "not_a_note" };

  await fs.mkdir(noteDir, { recursive: true });
  const rawPath = path.join(root, "raw", `${awemeId}.json.gz`);
  await fs.mkdir(path.dirname(rawPath), { recursive: true });
  await fs.writeFile(rawPath, zlib.gzipSync(JSON.stringify(detailResult.json)));

  const record = await noteRecord(detail, noteDir, { ...old, refresh_images: refreshImages }, noImages);
  if (noImages) {
    record.images = record.images.map((image) => ({ ...image, file: "", status: "metadata_only", error: "" }));
    record.downloaded_count = 0;
    record.status = "metadata_only";
  }
  await writeJson(jsonPath, record);
  await fs.writeFile(path.join(noteDir, "note.md"), noteMarkdown(detail, record));
  return { ok: true, id: awemeId, status: record.status, image_count: record.image_count, downloaded_count: record.downloaded_count };
}

export async function downloadNotes(page, { root, ids, limit = 0, refresh = false, noImages = false, refreshImages = false, seedId = "", delayMin = 8000, delayMax = 15000 } = {}) {
  const requested = (limit > 0 ? ids.slice(0, limit) : ids.slice()).map(String).filter(Boolean);
  const result = {
    ok: true, requested: requested.length, downloaded: [], skipped: [],
    failed: [], stopped: false, error: null,
  };
  if (!requested.length) return result;
  const seed = String(seedId || requested[0]);
  try {
    await page.goto(`https://www.douyin.com/note/${seed}`, { waitUntil: "domcontentloaded", timeout: 60000 });
    await page.waitForTimeout(1800);
  } catch (error) {
    result.ok = false;
    result.error = `seed note page failed: ${String(error)}`;
    return result;
  }

  await fs.mkdir(path.join(root, "metadata"), { recursive: true });
  const progressPath = path.join(root, "metadata", "note-progress.jsonl");
  let transportFailures = 0;
  for (const id of requested) {
    let one;
    try {
      one = await downloadNote(page, id, { root, refresh, noImages, refreshImages });
    } catch (error) {
      one = { ok: false, id, stage: "unknown", error: String(error) };
    }
    await fs.appendFile(progressPath, JSON.stringify({ id, ...one, at: nowIso() }) + "\n");
    if (one.ok && one.skipped) result.skipped.push(id);
    else if (one.ok) result.downloaded.push(one);
    else {
      result.failed.push(one);
      if (/403|429/i.test(String(one.error || ""))) {
        result.stopped = true;
        result.error = "stopped on 403/429";
        break;
      }
      if (one.stage === "detail" && one.error !== "unavailable") transportFailures += 1;
      if (transportFailures >= 2) {
        result.stopped = true;
        result.error = "stopped after two detail failures";
        break;
      }
    }
    if (one.ok) transportFailures = 0;
    await sleep(randomDwell(delayMin, delayMax));
  }
  return result;
}
