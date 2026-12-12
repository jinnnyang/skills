# douyin-web-state-machine

用 ego-browser 操作抖音网页版（douyin.com）的状态机技能：探针识别首页、搜索、视频/图文详情、收藏夹、评论、登录墙、验证码、限流等页面状态，再选择当前唯一安全动作。只读，不发布、不点赞、不评论、不关注。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-10），基于 ego-browser 和 `gui-state-machine-skill` 的模板；无上游仓库。原目录与安装副本：`~/.prime/agent/skills/douyin-web-state-machine`。仓库副本与安装副本需手工同步。

## 触发

当需要打开抖音视频/图文链接、搜索、列出收藏夹或某个收藏夹的内容、读评论、下载视频、归档图文（正文 + 图片）时使用。不用于发布、互动或登录自动化。

## 快速开始

```bash
cd "<SKILL PATH>"
python3 scripts/test_douyin_state.py            # 离线状态分类测试
./scripts/smoke_live.sh                         # 手动在线冒烟（需已登录 ego-browser）
python3 scripts/archive_folder.py "怎么装修" --limit 20
python3 scripts/note_archive.py "怎么装修" --limit 3
```

Python 侧用 `scripts/douyin_state.py` 的 `classify()`；浏览器探针和采集在 `scripts/probe.js`、`scripts/collect.js`、`scripts/resolve.js`。完整的输入解析、归档模型和 API 证据见 `references/`。

## 文件

```
SKILL.md
scripts/            # 状态分类、探针、收藏夹采集、视频/图文归档、测试
references/         # states / operations / api / known-issues / notes
fixtures/            # 真实页面探针快照（单元测试用）
data/                # 默认归档根（媒体与元数据；内容不入库）
```

`data/` 按任务分目录：`data/<task-slug>/media/<aweme_id>/video.mp4`、`metadata/videos.jsonl`、`notes/<aweme_id>/`。该目录可能很大，已用 `data/.gitignore` 排除。

## 限制

- **只读**：技能不写抖音；发布、点赞、收藏、评论、关注都不在范围内。
- **登录墙/验证码/限流即停**：不自动登录、不绕过验证、不换 IP 重试。
- **单飞**：一个页面、一个动作；不并行开同一任务的多个标签页。
- **预算**：默认每批 20 个视频或图文、5 页评论；用户批准整夹归档时可分批到 20–30，并逐批 checkpoint。
- **短链只跟随一次**：`v.douyin.com` 解析失败就截图停手，不猜 id。
- **站点改版会失配**：DOM/文案变化会导致状态误判，需要重新探针并更新信号。
- **在线冒烟是手动的**：需要已登录的 ego-browser 会话，不放进单元测试。

## 验证

`python3 scripts/test_douyin_state.py` 使用 `fixtures/` 的 18 个探针快照做离线回归；`scripts/smoke_live.sh` 需要真实登录态，未在 CI 中运行。
