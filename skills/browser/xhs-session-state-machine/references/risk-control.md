# Why these rules exist

Sources: three practitioner write-ups on Playwright + Xiaohongshu (a CSDN overview, a first-hand CDP debugging log, an MCP tutorial) plus field tests in this workspace. Treat vendor claims and self-reported success rates as C-level evidence.

## What platforms check

1. **Fingerprint**: `navigator.webdriver`, UA with `HeadlessChrome`, WebGL/Canvas differences, screen size, fonts, timezone.
2. **Protocol**: Playwright/Puppeteer emit CDP commands (`Runtime.enable`, `Console.enable`) that detection scripts can observe.
3. **Environment**: a fresh browser has no history, bookmarks, extensions, or cookies from other sites — "factory phone".
4. **Behavior**: perfectly even click intervals, constant typing speed, instant scrolling, no reading pauses.

Single differences are weak; combinations are a signal.

## Playwright countermeasures (what the write-ups did)

- Prefer `connect_over_cdp()` to a real Chrome over `launch()` of a new Chromium.
- Patchright removes `Runtime.enable` / `Console.enable` leaks at the protocol layer.
- Reuse `storage_state`; login once, keep 3–5 days.
- Use headed mode; headless is easier to flag.
- Humanize: multi-step scrolling, random distances, 300–800ms pauses, clicks at 30–70% of the element, typing with delay.
- Limit concurrency and rate: single account 3–5 pages, 2–5s between pages, ≤20 requests/min per IP.
- Captcha: manual; slider scripts are unreliable and raise risk.

## The CDP pitfalls that generalize

- `new_context()` over CDP creates an isolated, incomplete network stack → `ERR_CONNECTION_CLOSED`. Use the existing context.
- `add_init_script()` over CDP silently breaks later navigations. Do not inject JS into a real browser.
- Overriding UA creates a mismatch with Client Hints and JS-visible values. Do not spoof.
- Localhost debugging can be hijacked by a system proxy; `urllib` may return 502 while `curl` works. Use a direct HTTP client or `no_proxy`.

The lesson: **"be real" beats "look real"**. ego-browser is already a real Chromium with the user's profile, so do not add spoofing layers; they create inconsistencies.

## What actually triggers risk control in this workspace

- Nine parallel searches on the same `p1`: results cross-contaminated and all files ended up identical. Concurrency is both a correctness bug and a behavioral signal.
- Direct `goto` to deep search/note URLs with no referer chain.
- A 2026-12-07 field note said "comments do not lazy-load"; re-tested 2026-12-08, the note page **does** lazy-load 10 root comments per scroll page inside `.note-scroller`. The old note was wrong for the current build. Budget these loads instead of looping.
- Repeating near-identical keyword searches in a short window.
- Rapid retry after an empty result or a warning.

## Conservative operating envelope

| Item | Write-ups | This skill |
|---|---|---|
| Concurrent pages | 3–5 | **1** |
| Navigation per session | not specified | ≤6 |
| Note details | not specified | ≤3 |
| Comment expansion clicks | not specified | ≤2 per session, ≥20s apart (≈5 replies each) |
| Comment pages | not specified | ≤2 per session (10 roots each) |
| Search gap | not specified | 60–120s random (sampled) |
| Note gap | 2–5s between pages | 20–60s random |
| Requests/min per IP | ≤20 | **not used as a safety claim** |
| Session length | not specified | ≤15 min |
| Retry after warning | not specified | **none** |

The "≤20 req/min" figure is not a reliable safety line. A single note detail fires detail, first-screen comments and recommendations; each comment page (10 more roots) and each reply-expansion click adds requests. That can approach or exceed 20 while searches are comparatively cheap. Budget the expensive operations (note details, comment pages, expansion clicks), not just search count.

## Recovery tiers

| Tier | Signal | Action |
|---|---|---|
| L0 | Soft notice, one failed load | 30–60s pause; one re-probe |
| L1 | Single-page "操作频繁" | 30 min pause; one read-only probe |
| L2 | Site-wide "访问频繁/访问频次异常" | End session ≥6h; next-day single probe |
| L3 | "账号异常/账号受限", 3rd captcha in 24h | Stop all automation ≥7 days; manual use only |

Captcha escalation: 1st in 24h → human solves; 2nd → stop for the day; 3rd → L3. Track with `CaptchaLog`.

Forbidden "recovery" actions: clearing cookies, changing IP/proxy/VPN, restarting the router, switching Wi-Fi/cellular, toggling airplane mode, clearing cache or reinstalling the app, switching browser profile or device, switching account, changing UA, deleting local storage, using the mobile app on the same account during cooldown, deleting and reposting a note. Each turns a recoverable soft limit into a harder penalty.

Cooldown starts from the **last** observed signal, not the first. After recovery, keep the first 24h read-only: no publish, no draft deletion.

## Debugging "silent failures"

When an action returns success but the result is wrong, bisect: comment out half the steps, rerun, narrow to the line. Logs, guesses and StackOverflow are weaker than a controlled bisect.

## Publishing observations (field test, 2026-12-08)

- A DOM click on 发布 hit a hidden duplicate and did nothing; a snapshot-ref click worked.
- 8 seconds is not a success criterion. Verify `published=true` or a note-manager entry, then check for duplicates before any retry.
- The publish form can keep a draft copy; deleting drafts is destructive and needs a named target, not the first "删除" text on the page.

## Compliance

- Public content only; no private messages, phone numbers, or non-public collections.
- Do not automate login, captcha, or bulk engagement.
- Do not use multiple accounts to evade limits.
- Publishing is a user-visible action: preview and confirm before clicking 发布.
- The gate writes a receipt; the click script recomputes the live title/body and refuses a missing, expired (>10 min), or changed receipt. A confirmation cannot be replayed in a new process.
- The receipt is an audit trail, not a security boundary: the operator can write the file. It stops accidental replay and title drift, not a deliberately bypassing agent.
