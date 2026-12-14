# Sources

## Favorites

- Input: `favorites:<folder name>`.
- Uses the existing archive snapshot at
  `douyin-web-state-machine/data/抖音收藏_<folder>/metadata/folder-snapshot.json`.
- If the snapshot is missing, run the douyin skill's folder archive first; this skill does not
  duplicate the favorites collector.
- Items already carry `id` and `type` (`video`/`note`).

## Creator

- Input: `creator:<https://www.douyin.com/user/...>` or a bare `sec_uid` (`MS4w...`).
- Name resolution is manual: search Douyin once, then use the profile URL. Do not guess a sec_uid.
- The page renders works in an inner scroller (`.route-scroll-container`), not the window.
- Scroll incrementally (about 500 px) and jump to the bottom at the end; wait ~1.5 s per step.
  A large account takes minutes. Do not stop early while the collected count is below the
  declared work count.
- The page also renders a "热门/推荐" section; its links are not the creator's works. Group links
  by their closest `li` class and keep the largest group whose text does not start with
  `热门/广告/直播`. That group should match the declared `作品 N` count.
- Card text starts with `置顶` for pinned items and then a play count; strip both for `desc`.
- The `/aweme/v1/web/aweme/post/` endpoint may hang without a valid signature; do not depend on it.
  The DOM collection is the v1 path.

## Declared vs collected

- Report both. A gap is usually deleted/private/pinned handling, not a collector failure.
- `collected > declared` means the grouping leaked recommendations; tighten the group filter.
