# 目录批处理与逐文件拆分

目标是处理“一个文件夹里很多零碎录音”的情况：**默认合并，不逐条上传**。合并后只占一条千问记录，总结和清理都简单；精确的逐文件边界由本地 mapping 保证，不依赖千问章节。

## 0. ffmpeg 解析

`batch_folder.py` 先找 PATH 上的 `ffmpeg`，再找 `imageio_ffmpeg.get_ffmpeg_exe()`（该 pip 包自带二进制），都找不到才报错，可用 `--ffmpeg /path/to/ffmpeg` 覆盖。macOS 的 `/usr/bin/python3` 通常没有 `imageio-ffmpeg`；用装了这个包的 Python 运行，或显式传 `--ffmpeg`。

## 1. 输入

```bash
python3 <SKILL PATH>/scripts/batch_folder.py "/path/to/folder" --out-dir /tmp/qwen-batch
```

- 默认目录顶层；`--recursive` 递归。
- 支持常见音频和视频；视频只抽取音轨，画面不参与转写。
- 文件顺序按文件名自然排序（`1, 2, 10`，不是 `1, 10, 2`）。
- 标题默认取文件名 stem；要保留完整标题/`aweme_id` 时用 `--manifest`，每项 `{file,title,aweme_id}`。
- 源文件绝对路径写进 mapping。
- 目标批次大小 `--max-minutes 60`；低于 `--min-minutes 40` 只警告，不强行补内容。
- 如果单个文件本身超过上限，它单独成批并保留警告。

## 2. 段结构与非词标记

每段音频：

```text
短静音 -> 非词标记 -> 短静音 -> 原音 -> 短静音
```

默认标记 `哔啵`。它是一个非词双音节，TTS 短、可听、在原文里相对好找；不要用“第N段 + 完整标题”，零碎片段里标题播报可能比内容还长。

```bash
--marker "哔啵"          # 可改成其他非词标记
--voice Tingting
--say-rate 190
```

标记只解决“分段可听、可搜”。**不把 ASR 是否写对标记当作成功条件**；边界以 `mapping.json` 的 `content_start/content_end` 为准。ASR 可能把 `哔啵` 写成 `比波`、`逼波` 或直接吞掉，这不会改变拆分结果。

## 3. 输出

```text
/tmp/qwen-batch/
  batches.json
  batch-01/
    batch-01.m4a
    mapping.json
    mapping.csv
    manifest.json
    batch.md
```

`mapping.json` 是关键字段：

```json
{
  "batch": "batch-01",
  "index": 1,
  "title": "01_开场",
  "source_file": "/abs/01_开场.m4a",
  "duration_s": 42.3,
  "audio_start": 0.0,
  "audio_end": 43.5,
  "marker_start": 0.2,
  "marker_end": 0.59,
  "content_start": 0.89,
  "content_end": 43.19
}
```

- `audio_start/end`：该段在长音频里的完整范围（含标记和静音）。
- `content_start/end`：原音范围，拆分时用它。
- `mapping_last_end` 与音频实际时长只应差编码器尾部的小量；差超过 1 秒要检查。

## 4. 上传

一次只上传一个 `batch-01.m4a`。先看：

```bash
python3 - <<'PY'
import json
s=json.load(open('/tmp/qwen-batch/batches.json'))
print(s['content_minutes'], s['planned_batches'], s['warnings'])
for b in s['batches']:
    print(b['batch'], b['items'], b['minutes'], b['mb'])
PY
```

千问页面限制：一次最多 50 个文件；单文件音频 ≤500MB、视频 ≤6GB、时长 ≤6 小时。合并后的 40–60 分钟批次通常远低于这些上限。

## 5. 拆分

千问导出 `原文.md` 后：

```bash
python3 <SKILL PATH>/scripts/split_transcript.py \
  --mapping /tmp/qwen-batch/batch-01/mapping.json \
  --transcript "/path/to/原文.md" \
  --out-dir /tmp/qwen-batch/batch-01/transcripts
```

输出：

```text
transcripts/
  001_01_开场.md
  002_02_...
  split-report.json
  README.md
```

每个文件包含源路径、长音频区间、覆盖率和原文段落。拆分按时间重叠分配；一个原文段落跨两个短文件时，会同时出现在两个文件里并标“（跨段）”。这不是错误，短片段本来就可能共享同一段。

`split-report.json`：

- `uncovered`：完全没分到原文的源文件；必须处理。
- `low_coverage`：覆盖率低于 50%；通常是片段太短或 ASR 段落太粗，人工看。
- `shared_blocks`：跨段段落数；高是正常现象。
- `nearest_blocks`：没有时间重叠、按最近片段兜底的段落；高说明 mapping 或转写时间有问题。

## 6. 边界与坑

- **不要逐条上传零碎录音**：记录数、等待时间、清理成本都会膨胀；默认合并。
- **不要用标题当唯一分隔**：标题可能很长、重复、含符号；非词标记 + mapping 更稳。
- **不要用千问章节当逐文件边界**：章节是语义分段，可能跨多个文件。
- **不要静默丢未覆盖文件**：`uncovered` 非空就停，检查 mapping 或原文时间。
- **标记识别失败不是失败**：以时间为准；标记只用于人读和粗分。
- **原始文件不改**：只生成新批次、mapping 和拆分文本。


## 7. 千问等待与导出（实测）

- **列表只有最近 10 条**：一次上传/导出不要超过 10 条。超过 10 条时较早的记录会从页面消失，即使云端还在也点不到；用 `scripts/batch_upload_export.py --chunk-size 10` 分批处理，或保留已有详情 URL。
- **批量 helper**：`python3 <SKILL PATH>/scripts/batch_upload_export.py --manifest <batches.json> --out-dir <out>` 完成上传、等待、逐条导出 `原文.md`。manifest 项为 `{title, file}`。
- **导出成功看文件**：点导出后轮询 `~/Downloads` 的 `标题_原文*.md` 新文件/更新时间，不要只等「导出成功」toast；toast 可能不出现但文件已经落盘。重名文件可能是 `标题_原文 (1).md`。
- **task space 会过期**：跨 `ego-browser nodejs` 调用不要复用命名 space；批量 helper 在单次调用内创建 space 并完成全流程。
- 列表行 `ready` 只代表上传/转写完成，不代表导读/原文已生成；导出前等在详情页看到 `全文概要`/`章节速览` 且无处理中状态，并确认「导出」按钮可用。刚解析完就点导出可能静默不落盘。
- 不要只等「回顾处理中」消失；要等到导读文本真正有内容：`guide_text` 长度 >800，且不再包含「关键词处理中 / 回顾处理中」。
- 导出时如果同名文件已存在，浏览器会生成 `导读 (1).md`、`原文 (1).md`；取匹配前缀中**最新修改时间**的文件，不能拿旧的空导读。
- 合并批次用 `--manifest` 可以保留完整 title 和 `aweme_id`；默认目录枚举时 title 只取文件名 stem。
