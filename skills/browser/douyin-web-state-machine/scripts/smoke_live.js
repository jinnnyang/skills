// Manual live smoke test for the Douyin skill. Not part of the unit suite.
//
// Run:
//   ./scripts/smoke_live.sh [aweme_id]
//
// It opens one video page, probes it, fetches detail, fetches one comment
// page, and checks a 2 KB media range. It does not download a full video and
// does not write to Douyin.

import { probe } from "./probe.js";
import { checkMedia, fetchComments, fetchDetail, pickPlayUrl } from "./media.js";
import { classifyTarget, resolveTarget } from "./resolve.js";

const DEFAULT_VIDEO_ID = "7656072534882065875";

export async function runSmoke(page, { videoId = DEFAULT_VIDEO_ID, shortUrl = "", timeout = 30000 } = {}) {
  const checks = {};
  let target;
  try {
    target = shortUrl
      ? await resolveTarget(page, shortUrl, { timeout })
      : classifyTarget(videoId);
    checks.resolve = {
      ok: Boolean(target.aweme_id),
      kind: target.kind,
      aweme_id: target.aweme_id,
      resolved: target.resolved,
      final_url: target.final_url || "",
    };
    if (!target.aweme_id) return { ok: false, checks, error: "target did not resolve to an aweme id" };
  } catch (error) {
    return { ok: false, checks, error: `resolve: ${String(error)}` };
  }

  const id = target.aweme_id;
  try {
    await page.goto(`https://www.douyin.com/video/${id}`, {
      waitUntil: "domcontentloaded",
      timeout,
    });
    await page.waitForSelector('[data-e2e="video-detail"]', { timeout: 25000 }).catch(() => {});
    const facts = await probe(page);
    checks.page = {
      ok: Boolean(facts.video.detail || facts.video.player),
      url: facts.url,
      detail: facts.video.detail,
      player: facts.video.player,
      login: facts.has_user_login,
    };
    if (!checks.page.ok) return { ok: false, checks, error: "video page did not render" };
  } catch (error) {
    return { ok: false, checks, error: `page: ${String(error)}` };
  }

  try {
    const detailResult = await fetchDetail(page, id);
    checks.detail = {
      ok: Boolean(detailResult.detail),
      status: detailResult.res?.status ?? null,
      error: detailResult.error || null,
      desc: detailResult.detail?.desc?.slice(0, 60) || "",
    };
    if (!detailResult.detail) return { ok: false, checks, error: `detail: ${detailResult.error}` };

    const commentsResult = await fetchComments(page, id, 0, 5);
    checks.comments = {
      ok: !commentsResult.error,
      count: commentsResult.comments?.length ?? 0,
      error: commentsResult.error || null,
    };

    const mediaResult = await checkMedia(pickPlayUrl(detailResult.detail));
    checks.media = mediaResult;
  } catch (error) {
    return { ok: false, checks, error: `detail/comments/media: ${String(error)}` };
  }

  const ok = checks.resolve.ok && checks.page.ok && checks.detail.ok && checks.comments.ok && checks.media.ok;
  return { ok, checks, error: ok ? null : "one or more checks failed" };
}
