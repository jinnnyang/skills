# douyin-to-wiki

抖音采集 → 归档 → 可选转写 → LLM Wiki raw → ingest 的工作流编排技能（v1）。它只负责流程、manifest、阶段和门禁；下载/状态机调用 `douyin-web-state-machine`，合并/拆分调用 `qianwen-audioread-web-state`，导入与队列调用 `llm-wiki-admin`。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-14）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/douyin-to-wiki`。仓库副本与安装副本需手工同步。

## 触发

当用户要把一个抖音收藏夹或某个博主的作品批量收进 LLM Wiki（先归档，再决定是否转写，最后写 raw 并 rescan）时使用。单条视频的打开、下载、评论只走 `douyin-web-state-machine`；纯 LLM Wiki 查询/维护只走 `llm-wiki-admin`。

## 快速开始

```bash
cd "<SKILL PATH>"
python3 scripts/test_workflow.py

# 1) 采集：收藏夹复用已有归档快照，博主主页走 ego-browser
python3 scripts/douyin_to_wiki.py collect --source "creator:<profile URL|sec_uid>"
python3 scripts/douyin_to_wiki.py collect --source "favorites:<folder name>"

# 2) 差量与阶段
python3 scripts/douyin_to_wiki.py plan --root data/creator_<name>

# 3) 下载（已 RAW/QUEUED 或 wiki raw 已有的条目自动跳过）
python3 scripts/douyin_to_wiki.py archive --root data/creator_<name> --limit 20

# 4) 可选：合并短转写 → 千问上传/导出 → 拆回
python3 scripts/douyin_to_wiki.py transcribe prepare --root data/creator_<name> --limit 10
python3 scripts/douyin_to_wiki.py transcribe split --root data/creator_<name> \
  --mapping <batch>/mapping.json --transcript <原文.md>

# 5) wiki 门禁与导入
python3 scripts/douyin_to_wiki.py wiki match --root data/creator_<name>
python3 scripts/douyin_to_wiki.py wiki import --root data/creator_<name> --project <name> --subdir <来源子目录>
python3 scripts/douyin_to_wiki.py wiki verify --root data/creator_<name> --project <name>
```

## 文件

```
SKILL.md
scripts/            # 编排 CLI、博主采集、测试
references/         # workflow / sources / known-issues
data/               # 任务快照、媒体、转写中间产物（不入库）
```

`data/` 已用 `.gitignore` 排除；媒体与元数据分离，按 `media/<id>/video.mp4`、`manifest.json`、`transcribe/batch-*` 组织。

## 限制

- **编排层，不复制实现**：选择器、API 参数、状态策略留在各自技能，本技能只调用。
- **只读抖音**：不发布、不点赞、不评论；登录墙/验证码/限流即停。
- **wiki 门禁**：没有匹配的 wiki 就停下来问用户「新建还是放弃」，不硬塞。
- **raw 组织跟随目标 wiki**：先看已有目录结构，不另起一套。
- **异步 ingest**：`QUEUED` 只表示已入队，不等于页面已生成。
- **千问上传是半自动**：`prepare` 产出 batch，上传和导出由 agent 按千问技能执行；`split` 再回写阶段。

## 验证

`python3 scripts/test_workflow.py` 覆盖阶段推导、快照差量、raw 去重、同内容跳过、跨子目录跳过、batch 去重；不依赖网络。
