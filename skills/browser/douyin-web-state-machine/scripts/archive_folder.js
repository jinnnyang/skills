// Folder archive helpers used by scripts/archive_folder.py.
// Collection and download are separate entry points so Python can compute the
// missing-id set between them.

import { collectFolderReport } from "./collect.js";
import { fetchDetail, downloadVideo, pickPlayUrl } from "./media.js";

const FAVORITES_URL =
  "https://www.douyin.com/user/self?showTab=favorite_collection&showSubTab=favorite_folder";

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function randomDwell() {
  return 1600 + Math.floor(Math.random() * 2200);
}

export async function collectToSnapshot(page, { root, folderName, url = FAVORITES_URL }) {
  const fs = await import("node:fs/promises");
  const path = await import("node:path");
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForFunction(() => document.body.innerText.includes("新建收藏夹"), undefined, {
    timeout: 30000,
    polling: 500,
  });
  const report = await collectFolderReport(page, folderName);
  if (!report.ok) return { ok: false, reason: report.reason || "folder_not_found" };

  const snapshot = {
    folderId: report.folder.id,
    folderName: report.folder.name,
    declared_total: report.folder.total_number,
    pages: report.pages,
    total: report.total,
    counts: report.counts,
    reconciliation: report.reconciliation,
    items: report.items,
  };
  const snapshotPath = path.join(root, "metadata", "folder-snapshot.json");
  await fs.mkdir(path.dirname(snapshotPath), { recursive: true });
  await fs.writeFile(snapshotPath, JSON.stringify(snapshot, null, 1));
  return { ok: true, snapshotPath, total: report.total, counts: report.counts, reconciliation: report.reconciliation };
}

export async function downloadMissing(page, { root, ids, limit = 0, seedId = "" }) {
  const fs = await import("node:fs/promises");
  const path = await import("node:path");
  const zlib = await import("node:zlib");

  const requested = limit > 0 ? ids.slice(0, limit) : ids.slice();
  const result = {
    ok: true,
    requested: requested.length,
    downloaded: [],
    skipped_existing: [],
    unavailable: [],
    notes: [],
    failed: [],
    stopped: false,
    error: null,
  };
  if (!requested.length) return result;

  const seed = seedId || requested[0];
  let seedError = null;
  const alreadyHealthy = await page
    .evaluate(() => !!document.querySelector('[data-e2e="video-detail"]'))
    .catch(() => false);
  if (!alreadyHealthy) {
    for (let attempt = 1; attempt <= 2; attempt += 1) {
      try {
        await page.goto(`https://www.douyin.com/video/${seed}`, {
          waitUntil: "commit",
          timeout: 90000,
        });
        await page.waitForSelector('[data-e2e="video-detail"]', { timeout: 45000 });
        seedError = null;
        break;
      } catch (error) {
        seedError = error;
        if (attempt === 1) {
          await sleep(2000);
        }
      }
    }
  }
  if (seedError) {
    result.ok = false;
    result.error = `seed video page failed after 2 attempts: ${String(seedError)}`;
    return result;
  }

  await fs.mkdir(path.join(root, "raw"), { recursive: true });
  await fs.mkdir(path.join(root, "metadata"), { recursive: true });
  const progressPath = path.join(root, "metadata", "download-progress.jsonl");
  let transportFailures = 0;

  for (const rawId of requested) {
    const id = String(rawId || "").trim();
    if (!id) continue;
    const dest = path.join(root, "media", id, "video.mp4");
    if (await fs.stat(dest).then(() => true).catch(() => false)) {
      result.skipped_existing.push(id);
      continue;
    }

    let detailResult;
    try {
      detailResult = await fetchDetail(page, id);
    } catch (error) {
      detailResult = { error: String(error) };
    }
    if (detailResult.error) {
      transportFailures += 1;
      result.failed.push({ id, stage: "detail", error: detailResult.error });
      await fs.appendFile(
        progressPath,
        JSON.stringify({ id, stage: "detail", ok: false, error: detailResult.error, at: new Date().toISOString() }) + "\n"
      );
      if (/403|429/.test(detailResult.error) || transportFailures >= 2) {
        result.stopped = true;
        result.error = "stopped on transport failures";
        break;
      }
      await sleep(randomDwell());
      continue;
    }
    transportFailures = 0;

    if (!detailResult.detail) {
      result.unavailable.push(id);
      await fs.appendFile(
        progressPath,
        JSON.stringify({ id, stage: "detail", ok: false, error: "unavailable", at: new Date().toISOString() }) + "\n"
      );
      await sleep(randomDwell());
      continue;
    }
    if ((detailResult.detail.images || []).length) {
      result.notes.push(id);
      await fs.appendFile(
        progressPath,
        JSON.stringify({ id, stage: "detail", ok: false, error: "image_post", at: new Date().toISOString() }) + "\n"
      );
      await sleep(randomDwell());
      continue;
    }

    const playUrl = pickPlayUrl(detailResult.detail);
    if (!playUrl) {
      result.failed.push({ id, stage: "media_url", error: "empty play url" });
      await sleep(randomDwell());
      continue;
    }

    try {
      const media = await downloadVideo(playUrl, dest);
      const rawPath = path.join(root, "raw", `${id}.json.gz`);
      await fs.writeFile(rawPath, zlib.gzipSync(JSON.stringify(detailResult.json)));
      result.downloaded.push({ id, bytes: media.bytes });
      await fs.appendFile(
        progressPath,
        JSON.stringify({ id, stage: "download", ok: true, bytes: media.bytes, at: new Date().toISOString() }) + "\n"
      );
    } catch (error) {
      result.failed.push({ id, stage: "download", error: String(error) });
      await fs.appendFile(
        progressPath,
        JSON.stringify({ id, stage: "download", ok: false, error: String(error), at: new Date().toISOString() }) + "\n"
      );
    }
    await sleep(randomDwell());
  }

  return result;
}
