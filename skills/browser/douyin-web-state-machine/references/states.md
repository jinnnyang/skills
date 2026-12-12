# Douyin page states

`classify()` in `scripts/douyin_state.py` is the single source of truth. This file explains the table; if the two disagree, fix the code first.

## Precedence

1. Captcha (real challenge, not the always-present `rmc-nocaptcha` iframe)
2. Rate-limit notice
3. Login required
4. Unavailable / loading / load error on a video page
5. Video page OK (a rendered /video page outranks its inline comments)
6. Comments open (modal surface)
7. Video modal
8. Self pages (favorites folders, favorites videos, folder open)
9. Search
10. Home
11. Unknown

Card titles and video descriptions are content, not platform chrome. Never infer a penalty from them.

## Table

| State | Signal (structural first) | Allowed action | Forbidden |
|---|---|---|---|
| S0_LOGIN_REQUIRED | `has_user_login == false`; or 登录/注册 labels with unknown login state | `handOff()` and stop | Typing credentials, automating QR/phone login |
| S1_HOME_OK | `/jingxuan` or `/?recommend=1`; `data-aweme-id` count > 0 | Read IDs, or search | Bulk clicking without a budget |
| S2_SEARCH_OK | `/search/<kw>`; 综合/视频/用户/直播 tabs, or result text | Open one card | Scraping the virtualized card list; reading card titles as notices |
| S3_SEARCH_EMPTY | 暂无搜索结果 / 没有找到相关 | Change keyword once, then stop | Repeating the same search |
| S4_VIDEO_LOADING | `/video/<id>`; “视频数据加载中”; no `video-detail` | Bounded wait, re-probe once | Treating it as unavailable; immediate reload |
| S5_VIDEO_PAGE_OK | `/video/<id>`; `[data-e2e=video-detail]` or `player-container` | `fetchJson` detail, then download | Calling the API from a search/modal page |
| S6_VIDEO_MODAL_OK | `modal_id` in URL; `[data-e2e=modal-video-container]` | Extract id, `goto /video/<id>`, then read | Calling the API while still on the modal |
| S7_COMMENTS_OPEN | `[data-e2e=comment-list]`; visible `comment-item` > 0, usually on a modal | Cursor loop; download still allowed | Scrolling comments forever |
| S8_RATE_LIMITED | Page notice: 访问频繁/操作频繁/请稍后再试 | Stop; tell the user | Retrying, switching cookies/IP/account |
| S9_CAPTCHA | Visible challenge container or challenge text | `handOff()` and stop | Retrying the same URL; solving it yourself |
| S10_VIDEO_UNAVAILABLE | Video page says 不存在/已删除/无法播放 | Record and skip | Retrying |
| S11_FAVORITES_FOLDERS | `/user/self?...showSubTab=favorite_folder`; 新建收藏夹 | `resolveFolder` (API) | Opening folders without a request |
| S12_FAVORITES_VIDEOS | `/user/self?...showTab=favorite_collection` | Collect `/video/<id>` and `/note/<id>` links | Downloading everything without a type split |
| S13_FOLDER_OPEN | Same folder route; toolbar has 添加视频 and 返回 | `collectFolder` (API); DOM scroll only if API fails | Assuming the sidebar count equals rendered cards |
| S14_LOAD_ERROR | Video/search page with no content and 加载失败/网络错误 | Re-probe once, then stop | Treating it as empty |
| S15_NOTE_DETAIL_OK | `/note/<id>`; detail API returns non-empty `images[]` | Fetch note detail, download images to `notes/<id>/` | Calling the video download path |
| S16_NOTE_UNAVAILABLE | Empty detail / deleted / private note | Record and skip | Retrying the same note |
| S_UNKNOWN | Anything else | Viewport screenshot, stop | Guessing a state to keep moving |

## Edge cases

- **`rmc-nocaptcha` iframe is always present.** It appears on normal pages. Only `captcha.container` or challenge text is decisive.
- **Home feed uses `data-aweme-id`.** Search results do not; they are div cards with no id until clicked. Clicking changes the URL to `?modal_id=<id>`.
- **The detail page renders late.** The first paint can show “视频数据加载中” for several seconds. Wait for `video-detail`; do not call it unavailable.
- **Second `<video>` can report a format error.** The first player element is the real one; `ready_state >= 2` on any video is enough.
- **Search modal API reads return HTML.** This is not a captcha; it is the wrong page context. Navigate to `/video/<id>`.
- **Favorites count drift.** Sidebar said 267; the rendered list had 262 cards (172 video + 90 note) and ended with “暂时没有更多了”. Report both.
- **Folder scrolling is inside a div.** `window.scrollTo` does nothing; use `.route-scroll-container`.
