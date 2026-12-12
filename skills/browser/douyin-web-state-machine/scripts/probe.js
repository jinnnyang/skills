// Douyin page probe for ego-browser.
// Selectors live here; text/URL decisions live in scripts/douyin_state.py.
//
// Usage from an `ego-browser nodejs` script:
//   const { probe } = await import("file:///<SKILL_DIR>/scripts/probe.js");
//   console.log(JSON.stringify(await probe(page), null, 2));

export async function probe(page) {
  return await page.evaluate(() => {
    const text = (el) => (el && el.textContent ? el.textContent.trim() : "");
    const visible = (el) => !!(el && (el.offsetWidth || el.offsetHeight || el.getClientRects().length));
    const e2e = (name) => document.querySelector(`[data-e2e="${name}"]`);
    const e2eCount = (name) => document.querySelectorAll(`[data-e2e="${name}"]`).length;

    let hasUserLogin = null;
    try {
      const value = localStorage.getItem("HasUserLogin");
      hasUserLogin = value === null ? null : value === "1";
    } catch (e) {}

    const buttons = [...document.querySelectorAll("button, [role=button], a")]
      .filter(visible)
      .map(text)
      .filter(Boolean)
      .slice(0, 80);

    const dialogText = [
      ...document.querySelectorAll('[role="dialog"], [class*="captcha"], [class*="verify"], [class*="toast"], [role="alert"]')
    ]
      .filter(visible)
      .map(text)
      .filter(Boolean)
      .join("\n")
      .slice(0, 800);

    const videos = [...document.querySelectorAll("video")];
    const readyState = videos.reduce((m, v) => Math.max(m, Number(v.readyState) || 0), 0);

    const videoLinks = [...document.querySelectorAll('a[href*="/video/"]')]
      .map((a) => a.href)
      .filter((href) => !/Baiduspider/.test(href));
    const noteLinks = [...document.querySelectorAll('a[href*="/note/"]')]
      .map((a) => a.href)
      .filter((href) => !/Baiduspider/.test(href));

    return {
      probe_version: 1,
      url: location.href,
      title: document.title,
      body_text: (document.body && document.body.innerText ? document.body.innerText : "").slice(0, 5000),
      has_user_login: hasUserLogin,
      buttons,
      notice_text: dialogText,
      captcha: {
        container: !!document.querySelector(
          "#captcha_container, .captcha_verify_container, #captcha-verify-image, [class*='captcha_verify']"
        ),
        dialog_text: dialogText
      },
      video: {
        count: videos.length,
        ready_state: readyState,
        detail: !!e2e("video-detail"),
        player: !!e2e("player-container"),
        unavailable: false
      },
      modal: !!e2e("modal-video-container") || !!e2e("feed-active-video"),
      comments: (() => {
        const list = e2e("comment-list");
        const items = [...document.querySelectorAll('[data-e2e="comment-item"]')].filter(visible).length;
        return { open: items > 0 && !!list && visible(list), items };
      })(),
      search_tabs: [...document.querySelectorAll('[role="tab"]')].map(text).filter(Boolean),
      feed_id_count: document.querySelectorAll("[data-aweme-id]").length,
      favorites: {
        video_links: videoLinks.length,
        note_links: noteLinks.length,
        folder_cards: document.querySelectorAll('[data-e2e="user-favorite-list"] li').length
      }
    };
  });
}


// Fetch a same-origin JSON API from inside the page. page.fetch() hung
// repeatedly on douyin.com (2026-12-10). page.evaluate has a hard ~15s
// limit, so start the fetch, return immediately, then poll a window slot.
// Returns {status, ctype, text, json, error}; json is null on non-JSON.
export async function fetchJson(page, url, { timeout = 25000, pollMs = 250 } = {}) {
  const key = `__dy_fetch_${Date.now()}_${Math.random().toString(36).slice(2)}`;
  try {
    await page.evaluate(
      ({ url, timeout, key }) => {
        window[key] = { state: "pending" };
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), timeout);
        fetch(url, {
          credentials: "include",
          signal: controller.signal,
          headers: { Accept: "application/json, text/plain, */*" }
        })
          .then(async (response) => {
            const text = await response.text();
            let json = null;
            try { json = JSON.parse(text); } catch (e) {}
            window[key] = {
              state: "done",
              status: response.status,
              ctype: response.headers.get("content-type") || "",
              text,
              json
            };
          })
          .catch((error) => {
            window[key] = { state: "error", error: String(error) };
          })
          .finally(() => clearTimeout(timer));
        return key;
      },
      { url, timeout, key }
    );
  } catch (error) {
    return { error: String(error) };
  }

  const deadline = Date.now() + timeout + 2000;
  while (Date.now() < deadline) {
    await new Promise((resolve) => setTimeout(resolve, pollMs));
    let state;
    try {
      state = await page.evaluate((k) => {
        const value = window[k];
        if (!value) return { state: "missing" };
        if (value.state !== "pending") delete window[k];
        return value;
      }, key);
    } catch (error) {
      return { error: String(error) };
    }
    if (!state || state.state === "missing") return { error: "fetch state lost" };
    if (state.state === "done") {
      return {
        status: state.status,
        ctype: state.ctype,
        text: state.text,
        json: state.json
      };
    }
    if (state.state === "error") return { error: state.error };
  }

  try {
    await page.evaluate((k) => { delete window[k]; }, key);
  } catch (e) {}
  return { error: "timeout" };
}
