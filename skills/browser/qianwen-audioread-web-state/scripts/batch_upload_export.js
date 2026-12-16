import fs from "node:fs";
import path from "node:path";
import os from "node:os";

const embeddedSpec = globalThis.__QWEN_BATCH_SPEC__ || null;
const specPath = process.env.QWEN_BATCH_SPEC || "";
if (!embeddedSpec && !specPath) throw new Error("QWEN_BATCH_SPEC is required");
const spec = embeddedSpec || JSON.parse(fs.readFileSync(specPath, "utf8"));
const items = spec.items || [];
const outDir = spec.outDir;
const chunkSize = Math.max(1, Math.min(10, Number(spec.chunkSize || 10)));
const uploadTimeoutMs = Number(spec.uploadTimeoutSec || 1800) * 1000;
const exportReadyTimeoutMs = Number(spec.exportReadyTimeoutSec || 1200) * 1000;
const exportTimeoutMs = Number(spec.exportTimeoutSec || 120) * 1000;
const downloadsDir = path.join(os.homedir(), "Downloads");

function logJson(obj) {
  console.log(JSON.stringify(obj));
}
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }
function escapeRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

const task = await taskSpace("qwen batch run " + Date.now());
const page = task.page("p1");

async function gotoList() {
  await page.goto("https://www.qianwen.com/discover/audioread", { timeout: 45000 });
  await page.waitForTimeout(3500);
}

async function rowState(title) {
  return await page.evaluate((t) => {
    const rows = [...document.querySelectorAll(".row-box-line")];
    const cands = rows.filter(r => ((r.querySelector(".titleContent")?.innerText || "").trim() === t));
    if (!cands.length) return "missing";
    let sawBusy = false;
    let sawFailed = false;
    for (const r of cands) {
      const x = r.innerText || "";
      if (/上传失败|生成失败|转写失败/.test(x)) { sawFailed = true; continue; }
      if (/上传中|解析中|转写中|处理中|生成中|排队中|等待中/.test(x)) { sawBusy = true; continue; }
      if (/\d{1,3}:\d{2}(?::\d{2})?/.test(x) && !/00:00/.test(x)) return "ready";
    }
    if (sawBusy) return "busy";
    if (sawFailed) return "failed";
    return "unknown";
  }, title);
}

async function waitUploadChunk(titles) {
  const deadline = Date.now() + uploadTimeoutMs;
  let last = "";
  while (Date.now() < deadline) {
    const states = {};
    for (const t of titles) states[t] = await rowState(t);
    last = JSON.stringify(states);
    logJson({ event: "upload_status", states });
    if (Object.values(states).every(s => s === "ready" || s === "failed")) return states;
    await sleep(5000);
  }
  throw new Error("upload/processing timed out: " + last);
}

async function uploadChunk(chunk) {
  await gotoList();
  const existing = {};
  for (const it of chunk) existing[it.title] = await rowState(it.title);
  const toUpload = chunk.filter(it => existing[it.title] === "missing" || existing[it.title] === "failed");
  if (!toUpload.length) {
    logJson({ event: "upload_reused", states: existing });
    return await waitUploadChunk(chunk.map(it => it.title));
  }
  const uploadDir = fs.mkdtempSync(path.join(os.tmpdir(), "qwen-upload-"));
  const files = toUpload.map(it => {
    const ext = path.extname(it.file) || ".m4a";
    const dst = path.join(uploadDir, it.title + ext);
    fs.copyFileSync(path.resolve(it.file), dst);
    return dst;
  });
  try {
    await page.setInputFiles("input[type=file]", files);
    await page.waitForFunction(
      (n) => new RegExp("文件数量：\\s*" + n + "\\s*/\\s*50").test(document.body.innerText),
      files.length,
      { timeout: 60000, polling: 500 }
    );
    await page.waitForTimeout(800);
    const pos = await page.evaluate(() => {
      const b = [...document.querySelectorAll("button")].find(x => (x.innerText || "").replace(/\s/g, "") === "确认");
      if (!b) return null;
      const r = b.getBoundingClientRect();
      return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), disabled: b.disabled };
    });
    if (!pos || pos.disabled) throw new Error("confirm button not ready");
    await page.mouse.click(pos.x, pos.y, { label: "confirm batch upload" });
    logJson({ event: "upload_confirmed", count: files.length });
    return await waitUploadChunk(chunk.map(it => it.title));
  } finally {
    try { fs.rmSync(uploadDir, { recursive: true, force: true }); } catch {}
  }
}

async function exportOne(item) {
  const title = item.title;
  const targetDir = path.join(outDir, title);
  const target = path.join(targetDir, "原文.md");
  if (fs.existsSync(target) && fs.statSync(target).size > 0) {
    logJson({ event: "export_skipped", title, path: target });
    return { title, status: "skipped", path: target };
  }
  await gotoList();
  const clicked = await page.evaluate((t) => {
    const rows = [...document.querySelectorAll(".row-box-line")];
    const cand = rows.find(r => {
      const tt = (r.querySelector(".titleContent")?.innerText || "").trim();
      const x = r.innerText || "";
      return tt === t && !/上传失败|生成失败|转写失败/.test(x) &&
        /\d{1,3}:\d{2}(?::\d{2})?/.test(x) && !/00:00/.test(x);
    });
    if (!cand) return false;
    cand.querySelector(".titleContent")?.click();
    return true;
  }, title);
  if (!clicked) {
    logJson({ event: "export_error", title, error: "row not visible in recent 10 records" });
    return { title, status: "error", error: "row not visible in recent 10 records" };
  }
  await page.waitForFunction(() => /efficiency\/doc\/transcripts\//.test(location.href), undefined, { timeout: 25000 });
  await page.waitForTimeout(1000);
  const contentReady = await page.waitForFunction(() => {
    const t = document.body.innerText || "";
    if (/关键词处理中|回顾处理中|生成中|解析中|转写中/.test(t)) return false;
    return (t.includes("全文概要") || t.includes("章节速览")) && t.length > 500;
  }, undefined, { timeout: exportReadyTimeoutMs, polling: 4000 }).then(() => true).catch(() => false);
  if (!contentReady) {
    logJson({ event: "export_error", title, error: "guide/summary did not finish generating" });
    return { title, status: "error", error: "guide/summary did not finish generating" };
  }
  const ready = await page.waitForFunction(() => {
    const b = [...document.querySelectorAll("button")].find(x => (x.innerText || "").trim() === "导出");
    return !!b && !b.disabled;
  }, undefined, { timeout: 60000, polling: 2000 }).then(() => true).catch(() => false);
  if (!ready) {
    logJson({ event: "export_error", title, error: "export button did not become ready" });
    return { title, status: "error", error: "export button did not become ready" };
  }
  const ex = await page.evaluate(() => {
    const b = [...document.querySelectorAll("button")].find(x => (x.innerText || "").trim() === "导出");
    if (!b) return null;
    b.scrollIntoView({ block: "center", inline: "center" });
    const r = b.getBoundingClientRect();
    return { x: Math.min(Math.round(r.x + r.width / 2), window.innerWidth - 4), y: Math.round(r.y + r.height / 2) };
  });
  if (!ex) return { title, status: "error", error: "export button missing" };
  await page.mouse.click(ex.x, ex.y, { label: "open export " + title });
  await page.waitForTimeout(700);

  async function toggleItem(label, want) {
    const p = await page.evaluate((tt) => {
      const it = [...document.querySelectorAll(".PanelBodyCompo__Item")].find(i => i.querySelector(".PanelBodyCompo__Title")?.innerText.trim() === tt);
      const cb = it?.querySelector("[role=checkbox]");
      if (!cb) return null;
      cb.scrollIntoView({ block: "center", inline: "center" });
      const r = cb.getBoundingClientRect();
      return { x: Math.min(Math.round(r.x + r.width / 2), window.innerWidth - 4), y: Math.round(r.y + r.height / 2), checked: cb.getAttribute("aria-checked") === "true" };
    }, label);
    if (!p || p.checked === want) return;
    await page.mouse.click(p.x, p.y, { label: "toggle " + label });
    await page.waitForTimeout(350);
  }
  for (const label of ["导读", "脑图", "音视频", "笔记"]) await toggleItem(label, false);
  await toggleItem("原文", true);

  const formatPos = await page.evaluate(() => {
    const it = [...document.querySelectorAll(".PanelBodyCompo__Item")].find(i => i.querySelector(".PanelBodyCompo__Title")?.innerText.trim() === "原文");
    const sel = it?.querySelector(".PanelBodyCompo__SelectSingle");
    if (!sel) return null;
    sel.scrollIntoView({ block: "center", inline: "center" });
    const r = sel.getBoundingClientRect();
    return { x: Math.min(Math.round(r.x + r.width / 2), window.innerWidth - 4), y: Math.round(r.y + r.height / 2), current: sel.innerText.trim().split("\n")[0] };
  });
  if (!formatPos) return { title, status: "error", error: "format selector missing" };
  if (formatPos.current !== ".md") {
    await page.mouse.click(formatPos.x, formatPos.y, { label: "open format" });
    await page.waitForTimeout(350);
    const opt = await page.evaluate(() => {
      const d = [...document.querySelectorAll(".ant-select-dropdown")].find(x => getComputedStyle(x).display !== "none");
      if (!d) return null;
      const opts = [...d.querySelectorAll("*")].filter(x => (x.textContent || "").trim() === ".md");
      const o = opts[opts.length - 1];
      if (!o) return null;
      const r = o.getBoundingClientRect();
      return { x: Math.min(Math.round(r.x + r.width / 2), window.innerWidth - 4), y: Math.round(r.y + r.height / 2) };
    });
    if (!opt) return { title, status: "error", error: "format option .md missing" };
    await page.mouse.click(opt.x, opt.y, { label: "choose md" });
    await page.waitForTimeout(350);
  }

  const re = new RegExp("^" + escapeRe(title) + "_原文.*\\.md$");
  const baseline = new Map();
  for (const f of fs.readdirSync(downloadsDir)) {
    if (re.test(f)) {
      const st = fs.statSync(path.join(downloadsDir, f));
      baseline.set(f, st.mtimeMs);
    }
  }

  const go = await page.evaluate(() => {
    const pop = [...document.querySelectorAll(".ant-popover")].find(p => (p.innerText || "").includes("文档格式"));
    if (!pop) return null;
    const b = [...pop.querySelectorAll("button")].find(x => (x.innerText || "").trim() === "导出");
    if (!b) return null;
    const r = b.getBoundingClientRect();
    return { x: Math.min(Math.round(r.x + r.width / 2), window.innerWidth - 4), y: Math.round(r.y + r.height / 2) };
  });
  if (!go) return { title, status: "error", error: "export popover button missing" };
  await page.mouse.click(go.x, go.y, { label: "export " + title });
  const deadline = Date.now() + exportTimeoutMs;
  let picked = null;
  while (Date.now() < deadline) {
    await sleep(1000);
    let best = null;
    for (const f of fs.readdirSync(downloadsDir)) {
      if (!re.test(f)) continue;
      const full = path.join(downloadsDir, f);
      let st;
      try { st = fs.statSync(full); } catch { continue; }
      if (st.size <= 0) continue;
      const oldMtime = baseline.get(f);
      if (oldMtime !== undefined && st.mtimeMs <= oldMtime) continue;
      if (!best || st.mtimeMs > best.mtimeMs) best = { full, mtimeMs: st.mtimeMs };
    }
    if (best) { picked = best.full; break; }
  }
  if (!picked) {
    logJson({ event: "export_error", title, error: "downloaded file did not appear" });
    return { title, status: "error", error: "downloaded file did not appear" };
  }
  fs.mkdirSync(targetDir, { recursive: true });
  try { fs.renameSync(picked, target); }
  catch { fs.copyFileSync(picked, target); fs.unlinkSync(picked); }
  logJson({ event: "export_done", title, path: target });
  return { title, status: "done", path: target };
}

const results = [];
const activeItems = [];
for (const it of items) {
  const target = path.join(outDir, it.title, "原文.md");
  if (fs.existsSync(target) && fs.statSync(target).size > 0) {
    logJson({ event: "export_skipped", title: it.title, path: target });
    results.push({ title: it.title, status: "skipped", path: target });
  } else {
    activeItems.push(it);
  }
}
for (let start = 0; start < activeItems.length; start += chunkSize) {
  const chunk = activeItems.slice(start, start + chunkSize);
  logJson({ event: "chunk_start", titles: chunk.map(i => i.title) });
  let uploadStates = {};
  try {
    uploadStates = await uploadChunk(chunk);
  } catch (e) {
    logJson({ event: "chunk_error", error: String(e).slice(0, 300) });
    for (const it of chunk) results.push({ title: it.title, status: "error", error: String(e).slice(0, 300) });
    continue;
  }
  for (const it of chunk) {
    const st = uploadStates[it.title];
    if (st === "failed") {
      logJson({ event: "upload_failed", title: it.title });
      results.push({ title: it.title, status: "failed", error: "upload failed in qwen list" });
      continue;
    }
    if (st !== "ready") {
      results.push({ title: it.title, status: "error", error: "not ready: " + st });
      continue;
    }
    try {
      results.push(await exportOne(it));
    } catch (e) {
      logJson({ event: "export_error", title: it.title, error: String(e).slice(0, 300) });
      results.push({ title: it.title, status: "error", error: String(e).slice(0, 300) });
    }
  }
}

fs.mkdirSync(outDir, { recursive: true });
const report = { ok: results.every(r => r.status === "done" || r.status === "skipped"), results };
const reportPath = path.join(outDir, "qwen-batch-report.json");
fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
logJson({ event: "report", path: reportPath, ok: report.ok, results });
if (!report.ok) process.exitCode = 1;
