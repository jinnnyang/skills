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

## Corrections

| Old claim | New evidence | Date | Tested |
|---|---|---|---|
| The profile page's window scroll loads more works | the inner `.route-scroll-container` scrolls; window scroll does nothing | 2026-12-14 | yes |
| 92 links means 92 works | 84 are author cards; the rest are recommendations | 2026-12-14 | yes |
