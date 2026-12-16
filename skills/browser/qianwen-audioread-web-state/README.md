# qianwen-audioread-web-state

用 ego-browser 操作千问「音视频速读」（qianwen.com/discover/audioread）的状态机：识别登录墙、上传/解析进度、记录列表、详情页、导出、重命名、删除等状态，选择下一步；支持把一个目录里的零碎录音合并成长批次再转写。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-10），基于 ego-browser 和 `gui-state-machine-skill` 的模板；无上游仓库。原目录与安装副本：`~/.prime/agent/skills/qianwen-audioread-web-state`。仓库副本与安装副本需手工同步。

## 触发

当需要把会议录音、访谈、课程等音视频转成文字，生成导读/脑图/会议纪要，查看或导出历史转写记录时使用；输入是目录时先合并再上传。不用于自动登录、验证码或空间批量管理。

## 快速开始

```bash
cd "<SKILL PATH>"
python3 scripts/batch_folder.py "/path/to/folder" --out-dir /tmp/qwen-batch --max-minutes 60
python3 scripts/split_transcript.py --mapping /tmp/qwen-batch/batch-01/mapping.json \
  --transcript "/path/to/原文.md" --out-dir /tmp/qwen-batch/batch-01/transcripts
python3 scripts/batch_upload_export.py --manifest /abs/batches.json --out-dir /abs/exports/run
python3 scripts/test_qianwen_state.py
python3 scripts/test_batch_folder.py
```

Python 侧用 `scripts/qianwen_state.py` 的 `classify()`、`list_records()`、`check_upload_gate()`、`check_export()`、`check_delete_gate()`；浏览器探针是 `scripts/probe.js`。

## 文件

```
SKILL.md
scripts/                 # 状态分类、目录合并、原文切分、探针、测试
references/              # states / operations / batch
fixtures/                # 页面 DOM 探针样本
exports/                 # 本地导出结果（按记录分目录；内容不入库）
```

导出目录约定 `exports/<日期>_<标题>/{导读.md,思维导图.md,原文.md,meta.json}`；`exports/.gitignore` 只保留该文件本身，避免个人会议内容入库。

## 限制

- **只处理用户给的文件**：上传前过 `check_upload_gate`；批量上传要单独确认。
- **登录墙即停**：出现 passport iframe 或「登录解锁完整功能」就交给用户，不填手机号/验证码。
- **删除有门禁**：先列标题 + 时间并取得明确确认，再核对弹窗文案，只点一次；结果未知不重试。
- **视频只按音频转写**：画面内容不参与总结；需要看 PPT/屏幕时另外截帧。
- **零碎录音默认合并**：按文件名自然排序，用固定非词标记分段，精确边界以 `mapping.json` 为准。
- **预算**：每会话 ≤3 次上传、≤10 次打开、≤5 次导出、≤3 次删除、≤30 分钟；超了即停。
- **不走后端 API**：直接调 `api.qianwen.com` 会返回 `NOT_LOGIN`，状态以 DOM 为准。
- **容量**：音频 >500MB 或视频 >6GB 先压缩或分更多批。
- **列表只显示最近 10 条记录**：批量上传/导出按 ≤10 条分批（`batch_upload_export.py --chunk-size` 默认 10）；更早的记录从页面消失，无法点开导出。
- **导出成功看文件**：点导出后以 `~/Downloads` 出现新文件为准，不要只等「导出成功」toast。

## 验证

`python3 scripts/test_qianwen_state.py` 与 `python3 scripts/test_batch_folder.py` 覆盖状态分类、目录合并与原文切分；在线上传/导出未自动化。
