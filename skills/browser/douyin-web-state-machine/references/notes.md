# 图文（note）抓取与归档

图文和视频共用收藏夹 API，但落盘分开、详情 API 的 `origin_type` 不同。

## 入口

先有图文清单：

```bash
python3 scripts/archive_folder.py "怎么装修" --no-download
```

然后处理图文：

```bash
python3 scripts/note_archive.py "怎么装修" --limit 3
python3 scripts/note_archive.py "怎么装修" --ids 7709465917747531625
python3 scripts/note_archive.py "怎么装修" --no-images
python3 scripts/note_archive.py "怎么装修" --refresh --refresh-images
python3 scripts/note_archive.py "怎么装修" --ids <id> --seed-id <known-good-note>
```

默认根目录：`data/抖音收藏_<folder>/`。默认一次只处理 5 条；笔记之间用右偏的混合分布随机停留，约 35% 快速扫过 2–4 秒、50% 正常阅读 6–12 秒、15% 较长阅读 13–25 秒，硬上限 45 秒。`--limit 0` 才处理全部待办。

## 抓取路径

1. 打开一个健康的 `/note/<seed_id>` 页面。
2. 在同一页面内按 `aweme_id` 调详情 API，不要逐条导航。
3. `origin_type=note_page`。
4. `aweme_detail.images[]` 非空才是图文。
5. 取到详情后立即下载图片；CDN URL 会过期。

```text
/aweme/v1/web/aweme/detail/?device_platform=webapp&aid=6383&channel=channel_pc_web&aweme_id=<id>&request_source=600&origin_type=note_page&update_version_code=1704
```

用 `scripts/probe.js` 的 `fetchJson`（start-and-poll），不要用一次 `page.evaluate` 等完整响应。

## 图片 URL

每个 image 常见两组：

| 字段 | 用途 |
|---|---|
| `url_list` | 观看图，干净、无水印；优先选 JPEG |
| `download_url_list` | “保存”图，带 `dy-water-v2` 水印；只作兜底 |

选择顺序：

1. `url_list` 里的 `.jpeg` / `.jpg`；
2. `url_list` 里非 WebP 的项；
3. `url_list` 最后一项；
4. 只有 `url_list` 为空时才用 `download_url_list`。

不要用 `download_url_list` 作为默认，否则会存下水印图。

## 目录

```text
notes/<aweme_id>/
  note.md          # 人读：标题、作者、正文、按顺序的图片
  note.json        # 机器读：完整元数据、图片清单、hash、状态
  images/001.jpg   # API 顺序，零填充
  images/002.jpg
```

索引：

```text
metadata/notes.jsonl   # 一行一条笔记的索引
metadata/notes.csv     # 同上，Excel 可读
notes/by-title/        # 指向 ../<id>/note.md 的符号链接
notes/report.md        # 状态统计、失败列表
MANIFEST.csv           # 视频 + 图文总索引
```

`note.json` 是单条笔记的权威记录；`metadata/notes.jsonl` 是从 `note.json` + 库存生成的索引。

## `note.json` 关键字段

```json
{
  "schema_version": 1,
  "aweme_id": "...",
  "type": "note",
  "url": "https://www.douyin.com/note/...",
  "title": "完整标题，不截断",
  "desc": "完整正文",
  "create_time": 0,
  "author": {"nickname": "", "unique_id": "", "uid_hash": ""},
  "stats": {},
  "image_count": 3,
  "downloaded_count": 3,
  "bytes": 0,
  "images": [
    {
      "index": 1,
      "source_url": "...",
      "uri": "...",
      "width": 1242,
      "height": 1656,
      "file": "images/001.jpg",
      "bytes": 0,
      "sha256": "...",
      "content_type": "image/jpeg",
      "status": "downloaded",
      "error": ""
    }
  ],
  "status": "complete",
  "summary_status": "pending",
  "raw_file": "raw/<id>.json.gz",
  "updated_at": "..."
}
```

`status`：

- `complete`：所有图片已下载。
- `partial`：部分图片失败。
- `failed`：详情成功但没有图片下载成功。
- `metadata_only`：`--no-images`，只抓正文和图片 URL。
- `note_skipped`：库存里还没处理的图文。

## 幂等与断点

- `complete` 且所有图片存在 → 默认跳过。
- `partial` / `failed` → 重跑只补缺失图片。
- `--refresh` → 重新取详情；已有图片默认复用。
- `--refresh-images` → 配合 `--refresh`，重新下载图片。
- `raw/<id>.json.gz` 保留原始详情，便于回溯。
- `metadata/note-progress.jsonl` 记录每次处理结果。
- `notes/report.md` 列出需要补跑的 ID。

## 下游摘要

抖音技能只做到“正文 + 图片 + 元数据”。图片识别和内容摘要不在本技能内：

```text
notes/<id>/note.json + images/*.jpg
  -> 下游视觉/文本摘要
  -> notes/<id>/summary.md
```

这样换 OCR、换视觉模型、换摘要格式，都不需要改抓取技能。

## 常见问题

- 详情 API 返回 HTML：确认当前页是 `/note/<id>`，并带 `Accept: application/json`。
- `page.evaluate` 超时：用 `fetchJson` 的 start-and-poll，不要一次 evaluate 等完整 JSON。
- 图片是水印图：用了 `download_url_list`；改用 `url_list` 的 JPEG。
- 图片下载失败：检查是否 403/429、URL 是否过期、Content-Type 是否 HTML。
- 处理 `--ids` 后索引变少：`note_archive.py` 应始终用完整库存重建索引，`--ids` 只限制本次请求。
