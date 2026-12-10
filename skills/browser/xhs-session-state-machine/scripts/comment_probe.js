// Read-only comment probe. Run from the skill dir: ego-browser nodejs < scripts/comment_probe.js
// Writes /tmp/xhs_comments.json (mode 0600) and prints a short digest.
// It does NOT scroll, click, like, reply, or call the comment API.
const fs = await import("node:fs/promises");
const OUT = "/tmp/xhs_comments.json";

let space = process.env.XHS_SPACE || "xhs research";
try { space = (await fs.readFile("/tmp/xhs_space.txt", "utf8")).trim() || space; } catch {}
const task = await taskSpace(/^\d+$/.test(space) ? Number(space) : space);
let page;
try { page = task.page("p1"); } catch { page = await task.newPage(); }

const data = await page.evaluate(() => {
  const clean = (s) => (s || "").replace(/\s+/g, " ").trim();
  const num = (s) => {
    s = clean(s);
    if (!s || s === "赞") return 0;
    const m = s.match(/^([\d.]+)(万|w)?\+?$/i);
    return m ? Math.round(parseFloat(m[1]) * (m[2] ? 10000 : 1)) : null;
  };
  const visible = (e) => {
    const r = e.getBoundingClientRect();
    const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.display !== "none" && s.visibility !== "hidden";
  };
  const one = (el) => {
    if (!el) return null;
    const q = (s) => el.querySelector(s);
    const authorEl = q(".author .name");
    const content = clean(q(".content .note-text")?.innerText);
    const images = el.querySelectorAll(".content img").length;
    return {
      id: (el.id || "").replace(/^comment-/, "") || null,
      author: clean(authorEl?.innerText),
      author_id: authorEl?.getAttribute("data-user-id") || null,
      content: content || (images ? "[图片评论]" : ""),
      images,
      date: clean(q(".info .date span:first-child")?.innerText),
      location: clean(q(".info .date .location")?.innerText),
      likes: num(q(".interactions .like .count")?.innerText),
      reply_count: num(q(".reply .count")?.innerText) || 0,
      is_author: /作者/.test(clean(q(".author")?.innerText)),
    };
  };
  const threads = [...document.querySelectorAll(".parent-comment")].map((w) => {
    const rootEl = w.querySelector(".comment-item:not(.comment-item-sub)");
    const root = one(rootEl);
    if (!root) return null;
    return Object.assign(root, {
      rendered_replies: [...w.querySelectorAll(".reply-container .comment-item-sub")].map(one).filter(Boolean),
      show_more: clean(w.querySelector(".show-more")?.innerText) || null,
    });
  }).filter(Boolean);

  const sc = document.querySelector(".note-scroller");
  const alert = [...document.querySelectorAll(".reds-alert-wrapper")].find((e) => /我要申诉/.test(e.textContent || ""));
  const loading = [...document.querySelectorAll(".comments-container *")]
    .some((e) => e.childElementCount === 0 && /^(加载中|加载更多)/.test(clean(e.textContent)) && visible(e));
  const totalText = clean(document.querySelector(".comments-container .total")?.textContent);
  const totalMatch = totalText.match(/(\d[\d,]*)\s*条评论/);

  return {
    checkedAt: Date.now(),
    url: location.href,
    noteId: (location.pathname.match(/\/explore\/([0-9a-f]+)/) || [])[1] || null,
    title: document.title,
    commentTotal: totalMatch ? Number(totalMatch[1].replace(/,/g, "")) : null,
    commentRoots: threads.length,
    renderedItems: document.querySelectorAll(".comment-item").length,
    scroll: sc ? { top: sc.scrollTop, height: sc.scrollHeight, client: sc.clientHeight } : null,
    loading,
    hasMoreReplies: threads.some((t) => t.show_more),
    hiddenAlertVisible: !!alert && visible(alert),
    threads,
  };
});

await fs.writeFile(OUT, JSON.stringify(data, null, 1), { mode: 0o600 });
await fs.chmod(OUT, 0o600);
console.log("comments", data.commentRoots, "roots /", data.renderedItems, "items / total", data.commentTotal,
            "| more replies", data.hasMoreReplies, "| loading", data.loading, "| ->", OUT);
