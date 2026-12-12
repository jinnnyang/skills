---
name: qr-login-relay
description: Relay a website QR-code login into a text-only chat and keep it alive until the user scans. Extracts the QR payload from the site's canvas in ego-browser, re-renders it as scannable terminal text (dark and light themes), then runs a background watcher that polls until login and continues the task. Use when a site requires scanning a QR with a phone app, the user cannot see images in the chat, or a QR keeps expiring between messages.
---

# QR Login Relay

The user sees only text. Deliver the QR as terminal text, not as an image attachment, and keep a browser-side watcher running so the session survives between turns.

## 1. Get the QR payload

Open the login page in ego-browser (one TaskSpace per goal). Read the QR from the page with the browser's own decoder; do not install image libraries:

```js
const payload = await page.evaluate(async () => {
  const c = document.querySelector('canvas');
  if (!c) return null;
  const det = new BarcodeDetector({ formats: ['qr_code'] });
  const codes = await det.detect(c);
  return codes[0]?.rawValue ?? null;
});
```

- The QR may be an `<img>` with a data URL; `img.decode()` plus the same detector works.
- If the canvas is empty on first paint, wait 2-3 s and retry.
- Keep the payload verbatim. Do not shorten or unwrap deep links.

## 2. Render text QR

Use `scripts/text_qr.py`:

```python
import sys; sys.path.insert(0, "<skill-dir>/scripts")
from text_qr import qr_text, qr_png, verify_png
text = qr_text(payload, theme="dark")   # dark terminal: light modules are white ink
open("/tmp/qr.txt", "w").write(text)
```

Rules:

- Always include the quiet zone (`border=4`). With `qrcode`, `make_image()` includes the border but `QRCode.modules` does not; sample the rendered PNG if you need the matrix.
- One character cell must be one module wide. Half-block characters (`█ ▀ ▄`) give square modules in 2-module-tall cells.
- **Theme polarity matters.** On a dark terminal, dark modules must be the background: print white ink for *light* modules. On a light terminal, print black ink for *dark* modules. Ask or infer from the complaint "camera can't read it".
- Width: a 45-module QR with a 4-module border is 53 columns; a version 9 QR is 61 columns. Wider than the client wraps means broken. If it wraps, say so and offer the image instead.
- Verify once: write the same payload with `qr_png()` and decode the PNG in the page with `BarcodeDetector` before sending.

## 3. Deliver fast

The QR uuid expires in a few minutes. In the reply that carries the code:

- Put the code in one fenced block, nothing inside it.
- Say it is freshly generated and must be scanned now.
- Offer an immediate re-send ("say 'again'") instead of re-explaining.

Never reload the login page after sending a code unless the user asks for a new one; a reload invalidates the uuid they are about to scan.

## 4. Watch continuously

Run `scripts/watch_login.mjs` in the background with `bash("ego-browser nodejs < /tmp/watch_login.mjs > /tmp/watch.out 2>&1")`. It:

- opens the login URL,
- writes `/tmp/<site>_state.json` with `{status, url, uuid, ts}` every 2 s,
- detects a new uuid (page auto-refresh) and records it,
- stops when the URL leaves the login path and writes a logged-in marker.

Then read the state file in the next turn; if the user asks for a new code, render `/tmp/<site>_state.json`'s latest uuid immediately — no browser round trip needed.

When the watcher exits, continue the original task (open the target page, scroll, extract) in the same TaskSpace.

## 5. Collecting content after login

For lazy-loaded SPA lists, scroll the real scroll container, not `window`:

```js
const vp = document.querySelector('.mantine-ScrollArea-viewport');
vp.scrollBy(0, 500); // then wait ~700 ms, collect cards, dedupe by text prefix
```

Stop after 3 rounds with an unchanged `scrollHeight` at the bottom.

## Pitfalls

- Image attachments may never reach the user's screen. Text is the reliable channel.
- Do not reload the page between reading the uuid and sending it.
- Do not install opencv/pyzbar just to decode; `BarcodeDetector` is in Chromium.
- A "扫码登录已过期" error means the uuid rotated, not that the code was mis-rendered.
