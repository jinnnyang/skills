# Known issues

Observed friction only. Keep the symptom, date, environment, and workaround.

## Interface limits

| Symptom | Date | Environment | Workaround | Tested |
|---|---|---|---|---|
| `/aweme/v1/web/aweme/post/` returns no JSON and aborts after ~25 s | 2026-12-14 | Chrome 158 / ego-lite | Collect from the profile DOM; don't retry the API | yes |

## Transport

| Symptom | Date | Environment | Workaround | Tested |
|---|---|---|---|---|
| Network switch produces `ERR_NETWORK_CHANGED`; looks like a limit | 2026-12-14 | macOS 14 | Check `navigator.onLine`, reload once, retry once | yes |

## Environment

| Symptom | Date | Environment | Workaround | Tested |
|---|---|---|---|---|
| `batch_folder.py` reports `ffmpeg` missing | 2026-12-14 | macOS 14 | not a machine-wide gap: `imageio-ffmpeg` in the kernel venv bundles ffmpeg. The CLI auto-detects it and passes `--ffmpeg`; only a bare `/usr/bin/python3` run lacks the module. Do not `brew install ffmpeg` just for this. | yes |

## Transcription and export

| Symptom | Date | Environment | Workaround | Tested |
|---|---|---|---|---|
| One export click with 原文 + 导读 + 脑图 checked downloads only 原文 and 导读 | 2026-12-14 | qianwen audioread | export 原文 + 导读 first, then reopen 导出 and export 脑图 alone as `.md` | yes |
| Export files appear in `~/Downloads` 5–15 s after the click | 2026-12-14 | macOS 14 | wait and re-list the directory; do not assume the export failed | yes |
| `transcribe split` writes 0 rows when `mapping.json` starts at index 18 | fixed 2026-12-14 | douyin-to-wiki | match `row.index` first, fall back to position; keep batch dirs until split finishes | yes |
| Qianwen list shows only the latest 10 records (`最近记录 +N` is not expandable); older uploaded rows disappear from the page | 2026-12-15 | qianwen audioread | upload/export in chunks <=10 (`batch_upload_export.py` default); hidden records can only be recovered by re-upload or a saved detail URL | yes |
| Export toast may never appear while the file already landed in `~/Downloads` | 2026-12-15 | qianwen audioread | poll `~/Downloads` for a new/updated `标题_原文*.md` instead of waiting only on toast; helper does this | yes |
| Export button is enabled right after parsing, but clicking export before the guide/summary finishes produces no file | 2026-12-15 | qianwen audioread | wait in the detail page for `全文概要`/`章节速览` and no 处理中/生成中 text before exporting; helper does this | yes |
| `ego-browser nodejs` task space becomes invalid between separate calls (`task space not found`) | 2026-12-15 | ego-lite | create the task space inside one complete upload+wait+export script per run; do not reuse a named space across calls | yes |
| `ego-browser nodejs` does not pass arbitrary env vars from the parent shell to the script | 2026-12-15 | ego-lite | inject JSON spec into the script text or read a file path from stdin; `batch_upload_export.py` prepends `globalThis.__QWEN_BATCH_SPEC__` | yes |

## Corrections

| Old claim | New evidence | Date | Tested |
|---|---|---|---|
| The profile page's window scroll loads more works | the inner `.route-scroll-container` scrolls; window scroll does nothing | 2026-12-14 | yes |
| 92 links means 92 works | 84 are author cards; the rest are recommendations | 2026-12-14 | yes |
