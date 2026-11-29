# update-from-github

把 GitHub 仓库子树镜像更新到本地目录的通用工具：逐文件哈希比对，一致提示"已是最新"；不一致则全量备份本地后镜像覆盖，并列出仅存在于本地的 config/数据文件供迁移。支持 --remote/--local/--dry-run/--yes，远端可自动推断。

| Field | Value |
|---|---|
| Origin | 自研，原创实现（2026-11-28 为 stepclaw 技能同步需求编写，后通用化） |
| Author / License | jinnnyang / MIT（仓库默认） |
| Local modifications | 不适用（原创） |

## 触发条件

- 用户要求把本地某目录同步/更新到 GitHub 仓库某子树的最新版（"把这个技能目录更新到仓库最新""从 GitHub 拉这个目录"）。
- 用户要检查本地目录与远端子树是否一致（--dry-run 看差异）。
- 需要带"本地 config/数据文件保留"语义的强制对齐（全量备份 + 覆盖 + 迁移提示）。
- 不适用：需要双向合并的 git 工作流（用 git 本身）；只想 clone 整个仓库（直接 git clone）。
