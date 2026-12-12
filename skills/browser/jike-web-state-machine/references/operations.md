# Verified operations (2026-12-12)

All reads use the page context, so cookies and CORS behave like the app. Token:
`localStorage.getItem("JK_ACCESS_TOKEN")`; send as header `x-jike-access-token`.

## Check session

```js
const token = await page.evaluate(() => localStorage.getItem("JK_ACCESS_TOKEN"));
```

`has_token` is the primary login signal. The URL leaving `/login` after a QR confirm is the second.

## Collections (favorites) — verified

```js
POST https://api.ruguoapp.com/1.0/collections/list
headers: { "x-jike-access-token": token, "content-type": "application/json" }
body: { "limit": 20, "loadMoreKey": <from previous response, optional> }
```

- 200 returns `{ data: [...], loadMoreKey: {...} | null }`.
- Loop until `loadMoreKey` is null. 584 items took 30 pages at limit 20.
- Item fields used: `id, type, content, createdAt, collectTime, likeCount, commentCount,
  user.screenName, topic.content, urlsInText`.
- `collected` is boolean; `collectTime` is when the user saved it.
- GET or `Authorization: Bearer` returns 401; POST + `x-jike-access-token` is required.

## Unread notifications — verified

```js
GET https://api.ruguoapp.com/1.0/notifications/unread
headers: { "x-jike-access-token": token }
```

Returns `{"unreadCount": 0}`. `1.0/notifications/list` is 404; the notification list itself is only in the DOM.

## Subscribed topics

The SPA calls `1.0/topics/listSubscribed`; a direct GET returned 404 in our test (needs the app's exact query/body). Read joined circles from `/u/<id>/topic` text instead, or capture the request with CDP and replay it.

## QR login relay

1. Open `https://web.okjike.com/login?redirectURL=%2F`; wait 2-3 s.
2. Decode the QR from the canvas with the browser's `BarcodeDetector` (`qr_code`).
   Payload: `jike://page.jk/web?url=https%3A%2F%2Fwww.okjike.com%2Faccount%2Fscan%3Fuuid%3D<uuid>...`
3. Re-render as text with `qr-login-relay/scripts/text_qr.py` (`theme="dark"` for dark terminals) and send it.
4. Watch the login with `qr-login-relay/scripts/watch_login.mjs`; it records the uuid and stops when the URL leaves `/login`.
5. A QR is valid for minutes. Do not reload the page after sending one.

## DOM notes

- Collection/profile scroll container: `.mantine-ScrollArea-viewport` (window does not scroll).
- Post cards: `._post_160sp_5`; only a few are in the DOM at once (virtualized).
- Composer: home page shows "分享你的想法..." and a 发送 button.
- Rate-limit toast observed: "操作过于频繁" (notification page, 2026-12-12).

## Posting (not yet verified)

Posting was not executed. Treat it as UI-only until a real run is recorded:

- Compose on `/following`, attach images, select the circle, screenshot, get explicit approval.
- Click 发送 once; on unknown outcome, do not retry; check the profile feed for the new post.
- Update this file with the date and result after the first successful post.
