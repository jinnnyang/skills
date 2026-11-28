# pc-optimizer

电脑清理与性能优化：磁盘垃圾清理、释放空间、卡顿与开机慢处理、Windows/macOS 性能调优、游戏帧率提升、安全清理脚本生成。上游豆包内置技能，无平台工具依赖，改名后原样收编。

| Field | Value |
|---|---|
| Origin | Vendored from Doubao desktop agent workspace skills（`...\.doubao\agent_mode\workspace\.skills\doubao-pc-optimizer`） |
| Author / License | ByteDance Doubao team / 未附许可声明；经确认仅个人内部使用，不用于商业用途，不对外分发 |
| Vendored date | 2026-11-28（上游随 Doubao 桌面端更新） |
| Local modifications | 改名 `doubao-pc-optimizer` → `pc-optimizer`（frontmatter 与标题同步）；内容无平台耦合，原样保留（Windows 清理/调优/游戏帧率 references + PowerShell 脚本，macOS 侧 mac_clean.sh 与 macos.md） |

## 触发条件

- 用户需要清理磁盘垃圾、释放空间、处理电脑卡顿或开机慢、优化 Windows/macOS 性能、提升游戏帧率。
- 用户提到 C 盘满、磁盘空间不足、掉帧、运行慢。核心纪律：先识别系统，再评估风险，征得许可后执行，系统级修改必须可回滚。
