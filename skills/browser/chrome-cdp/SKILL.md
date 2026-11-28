---
name: chrome-cdp
description: Interact with local Chrome browser session (only on explicit user approval after being asked to inspect, debug, or interact with a page open in Chrome)
---

# Chrome CDP

Lightweight Chrome DevTools Protocol CLI. Connects directly via WebSocket — no Puppeteer, works with 100+ tabs, instant connection.

Connection failing (`WebSocket error` despite curl showing the port alive)? See `references/connection-troubleshooting.md` — covers DevToolsActivePort file format, `CDP_PORT_FILE` path quirks, Chromium-shell apps (custom debug-port launch, custom schemes like `doubao://`), PowerShell-from-bash pitfalls, and capturing real network requests (POST bodies) via the Network domain (`scripts/capture-network.mjs`).

## Prerequisites

- Chrome (or Chromium, Brave, Edge, Vivaldi) with remote debugging enabled: open `chrome://inspect/#remote-debugging` and toggle the switch
- Node.js 22+ (uses built-in WebSocket)
- If your browser's `DevToolsActivePort` is in a non-standard location, set `CDP_PORT_FILE` to its full path

## Commands

All commands use `scripts/cdp.mjs`. The `<target>` is a **unique** targetId prefix from `list`; copy the full prefix shown in the `list` output (for example `6BE827FA`). The CLI rejects ambiguous prefixes.

### List open pages

```bash
scripts/cdp.mjs list
```

### Take a screenshot

```bash
scripts/cdp.mjs shot <target> [file]    # default: screenshot-<target>.png in runtime dir
```

Captures the **viewport only**. Scroll first with `eval` if you need content below the fold. Output includes the page's DPR and coordinate conversion hint (see **Coordinates** below).

### Extract content — verify before presenting

`eval`-based extraction picks up UI chrome: avatar/thumbnail/logo images share the same CDN host as content images, and sidebar cards duplicate entry titles into `innerText`. Before showing the user an extracted artifact:

- Filter images by **content-area ancestor or `naturalWidth`**: `[...document.querySelectorAll('img')].filter(i => i.naturalWidth > 1000)` separates real content from `size-20 rounded-full` sidebar thumbnails at the same CDN domain.
- Locate the actual session/detail view first (click the matching list item, confirm `location.href` changed), then extract — extracting from a landing/aggregate view returns icons and nav thumbnails, not the content.
- Download and sanity-check (`file`, dimensions) the extracted URL, then visually match it against what the user asked for. A URL that loads is not proof it is the requested artifact — an app logo loads too.

### Inject text into rich-text editors

ProseMirror/Tiptap editors (`[contenteditable=true]`) reject direct value writes. Use `el.focus(); document.execCommand('insertText', false, text)`, then find the send button by walking up from the editor (`parentElement` a bounded number of levels) and taking the last enabled `<button>` — such apps rarely label it.

### Accessibility tree snapshot

```bash
scripts/cdp.mjs snap <target>
```

### Evaluate JavaScript

```bash
scripts/cdp.mjs eval <target> <expr>
```

> **Watch out:** avoid index-based selection (`querySelectorAll(...)[i]`) across multiple `eval` calls when the DOM can change between them (e.g. after clicking Ignore, card indices shift). Collect all data in one `eval` or use stable selectors.

### Other commands

```bash
scripts/cdp.mjs html    <target> [selector]   # full page or element HTML
scripts/cdp.mjs nav     <target> <url>         # navigate and wait for load
scripts/cdp.mjs net     <target>               # resource timing entries
scripts/cdp.mjs click   <target> <selector>    # click element by CSS selector
scripts/cdp.mjs clickxy <target> <x> <y>       # click at CSS pixel coords
scripts/cdp.mjs type    <target> <text>         # Input.insertText at current focus; works in cross-origin iframes unlike eval
scripts/cdp.mjs loadall <target> <selector> [ms]  # click "load more" until gone (default 1500ms between clicks)
scripts/cdp.mjs evalraw <target> <method> [json]  # raw CDP command passthrough
scripts/cdp.mjs open    [url]                  # open new tab (each triggers Allow prompt)
scripts/cdp.mjs stop    [target]               # stop daemon(s)
```

## Coordinates

`shot` saves an image at native resolution: image pixels = CSS pixels × DPR. CDP Input events (`clickxy` etc.) take **CSS pixels**.

```
CSS px = screenshot image px / DPR
```

`shot` prints the DPR for the current page. Typical Retina (DPR=2): divide screenshot coords by 2.

## Tips

- Prefer `snap --compact` over `html` for page structure.
- Use `type` (not eval) to enter text in cross-origin iframes — `click`/`clickxy` to focus first, then `type`.
- Chrome shows an "Allow debugging" modal once per tab on first access. A background daemon keeps the session alive so subsequent commands need no further approval. Daemons auto-exit after 20 minutes of inactivity.
