---
name: update-from-github
description: 把 GitHub 仓库子树镜像更新到本地目录。当用户要求从 GitHub 同步/更新本地目录、拉取仓库某个子目录的最新版、或把本地某目录对齐到远端最新 commit 时使用；本地多出的文件（config/数据）会全量备份后清除并提示迁移。参数：--remote/--local/--dry-run/--yes。
---

# update-from-github

把 GitHub 仓库子树镜像更新到本地目录。远端子树是唯一真源：逐文件哈希比对，一致提示"已是最新"；不一致则**全量备份本地 → 镜像覆盖 → 提示迁移**。

## 用法

```bash
# 在仓库子目录里直接跑（自动推断远端 URL、分支与子树路径）
python scripts/update-from-github.py

# 显式指定远端与本地，只看差异不动手
python scripts/update-from-github.py --remote https://github.com/owner/repo/tree/main/skills/x --local ./x --dry-run

# 跳过确认直接执行
python scripts/update-from-github.py --yes
```

完整参数与示例见 `--help`。

## 行为语义

- `--remote`（可省略）：形如 `https://github.com/<owner>/<repo>/tree/<branch>/<path>`；省略时从 `--local`（默认当前目录）向上搜索 `.git`（限 6 层），按 `origin` remote + 当前分支 + 本目录相对仓库根路径自动拼接。
- `--local`（可省略）：默认当前工作目录。
- 比对基准是**远端该分支的最新状态**（不是本地记录的上次同步点）。
- 不一致时：备份目录为 `<local>.bak-<YYYYmmdd-HHMMSS>`（完整原状）；随后镜像覆盖；仅存在于本地的文件（config/数据等）被删除并在输出中列出，提示从备份迁移。
- `--dry-run` 只展示；无 `--yes` 时交互确认；`--yes` 直接执行。

## Windows 注意

进程启动时所在的目录会被自身锁定（`os.chdir` 也不释放），覆盖会被拒绝。请在目标目录**之外**运行；覆盖失败时工具会给出恢复指引，原状在自动备份里。
