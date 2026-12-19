---
name: zhezhengding-state-machine-windows
description: 操作桌面版浙政钉（DingTalkGov）的 GUI 状态机：按固定布局定位窗口、导航一级入口，搜索并打开会话，发送/撤回消息，以及定位群文件附件、下载并处理另存为。用于浙政钉桌面 GUI 的读取、下载和经确认的消息操作。
---

# 浙政钉桌面 GUI 状态机

适用 Windows 桌面版浙政钉（DingTalkGov）。常见用途是读取、下载附件；消息发送/撤回属于写入操作，必须由用户明确指定内容和对象。

## 用法

在 Python REPL 或命令行调用 `scripts/zzd_gui.py`：

```bash
python scripts/zzd_gui.py state
python scripts/zzd_gui.py open-chat "数科集团工会会员群"
# 若左侧列表里同名会话不止一个，用 --hint 指定该条列表摘要里的词
python scripts/zzd_gui.py open-chat "数科集团工会会员群" --hint "卢向丽"
python scripts/zzd_gui.py download --chat "数科集团工会会员群" --match "报名表" --dest "C:\path\file.xlsx"
```

脚本依赖 `Pillow`、`numpy`、`rapidocr_onnxruntime`。在普通命令行可用：

```bash
uv run --with rapidocr-onnxruntime --with pillow --with numpy python scripts/zzd_gui.py state
```

## 状态表

| 状态 | 可观察信号 | 主行动 | 禁止 / 停止条件 |
|---|---|---|---|
| `APP_MISSING` | `FindWindowW("StandardFrame_DingTalkGov", None)` 返回 0 | 通过 `ShellExecuteW("open", "explorer.exe", launcher)` 尝试启动一次，等 4 秒复查 | 仍找不到就停止，不循环重启 |
| `LOCKED` | 窗口截图 OCR 含“系统已锁定”或“请输入密码解锁” | 停下并请用户解锁 | 不在未授权时输入或读取密码 |
| `READY` | 主窗口存在，PrintWindow 截图有顶部搜索框/会话内容 | 保持主窗口在前台，按坐标执行一个动作 | 直接 `SetForegroundWindow` 可能失败；用启动器重新激活 |
| `CHAT_NOT_OPENED` | 聊天标题区（`55 < cy < 150`）没有目标群名 | 先扫描左侧可点击会话列表（含最近消息摘要）：唯一匹配且有摘要时可直接点入；否则用右侧标题/资料区确认。列表里找不到时再用顶部搜索框兜底 | 搜索结果可能多个/同名；无摘要或重名必须二次核对；同名用 `--hint` 区分，多候选不猜。最多重试 3 次 |
| `ATTACHMENT_REMOTE` | 目标文件卡片可见“下载”按钮 | 点击对应“下载”，等待另存为窗口 | 坐标不固定，必须用当前窗口 rect + OCR 重新计算 |
| `SAVE_DIALOG` | 同进程 pid 的 `#32770` 顶层窗口，标题含“另存为”/“Save As” | 等文件名 Edit 出现（最多 6 秒），`WM_SETTEXT` 写入完整目标路径，按含“保存”/“Save”的按钮 | 初始枚举不到 Edit 是创建延迟，不是控件不存在；不能立刻报 `NO_FILENAME_EDIT` |
| `ATTACHMENT_LOCAL` | 已下载文件卡片显示“打开”和“打开文件夹”两个按钮（不再显示“下载”） | 作为云端已变成本地的完成信号；检查目标文件存在且大小 > 0 | 不重复点下载；目标路径不存在时先报告“已在本机但路径未知” |
| `DONE` | 目标文件存在且 `st_size > 0`，推荐同时看到 `打开` + `打开文件夹` | 结束 | 不能只看对话框关闭；必须读回目标文件 |
| `UNKNOWN` | OCR 布局或预期控件对不上 | 保存一张当前窗口截图后停止 | 不盲目连点或回退到旧坐标 |

## 硬规则

- 一个时刻只做一个动作；每个动作后重新截图验证状态。
- 打开会话优先点左侧会话列表；只有列表里看不到目标时才使用搜索。搜索是兜底，不是默认入口。
- 左侧列表项或右侧标题/资料可能截断；不要用不完整文字猜测同名群，必要时用 `--hint` 或停下来问用户。
- 固定组件使用绝对像素常量（顶部通栏高 60、导航宽 96、消息卡片 333×96、发送按钮 96×45 且距右下 23/24），不要改成窗口比例；边缘锚点用 `窗口边缘 ± 固定偏移`。详见 `references/layout.md`。
- 一级导航（消息/待办/工作台/通讯录）决定右侧内容视图；消息自动化前先确认选中「消息」。通讯录视图有两个搜索框：顶部全局搜索（`cy<60`）和通讯录详情搜索（`cy≈108`），不能混用。
- 窗口尺寸/位置会漂移；所有点击坐标仍要基于当前 `GetWindowRect` + 本次 OCR/模板结果换算到屏幕坐标。
- 截图观察用 `PrintWindow(..., 2)`；当窗口被 DWM cloak 时它仍可读。
- 只要目标是打开群聊，先验证标题是目标群名，再找文件卡片。
- 下载完成必须同时满足：目标文件存在且非空；卡片信号从“下载”变为“打开”+“打开文件夹”。
- 另存为窗口里的错误弹窗（如文件名非法）要单独识别并关闭；关闭对话框不等于保存成功。
- 截图放在 `tempfile.gettempdir()/zzd-gui/` 或 `ZZD_GUI_STATE_DIR`，不要写进技能目录。
- 涉及发邮件、发消息、审批、转账等写入操作不属于本技能，另行预览并取得用户确认。

## 左侧“全部”列表的信任规则（浙政钉）

- 点开过的联系人都会出现在左侧“全部”列表；除置顶外，消息越近越靠上。
- 同时满足以下两条时，可直接点会话并发送，不再做右侧标题/资料二次核验：
  1. 列表里只匹配到一条；
  2. 该条有最近消息摘要（说明已经聊过，不是只在列表里露个名字）。
- 以下三种情况必须二次核对（右侧标题/单位/资料，或搜索结果详情；必要时 `--hint` 或问用户）：
  1. 左侧列表里没有目标（要走搜索）；
  2. 列表里有目标，但没有消息摘要 / 从未发过消息；
  3. 列表里有两个或以上重名。
- 发送后仍要验证：消息出现在右侧气泡区，输入框不再含该文本（不能靠占位提示判断）。

## 发送消息（写入操作）

调用前必须由用户明确指定收件人和内容。

```bash
python scripts/zzd_gui.py locate-contact "朱金阳"
python scripts/zzd_gui.py send-message "朱金阳" --text "消息内容"
```

- `locate_contact(name)`：先看左侧“全部”列表；`FOUND_TOP` 点开并返回 `CHAT_OPEN`；`FOUND_LATER` 点开并打开资料页返回 `PROFILE_VERIFY` 供 agent 核对；`NOT_FOUND` 自动搜索并返回 `SEARCH_RESULTS`。
- `send_in_current_chat(text)`：点击输入框 → 粘贴 → 点击“发送”按钮（不要依赖 Enter）→ 验证气泡在右侧且输入区已无文本。
- `send_message(name, text)`：只对 `CHAT_OPEN` 自动继续发送；遇到 `PROFILE_VERIFY` 或 `SEARCH_RESULTS` 时停下让 agent 处理。
- 发送后必须看到消息气泡才返回 `ok:true`；`UNCONFIRMED` 时不要盲目重发。

## 参考

- `references/known-issues.md`：已实测的坑、窗口句柄、OCR、另存为与下载信号。
- `references/recipes.md`：逐步操作配方与返回值约定。
- `references/layout.md`：窗口树、固定像素尺寸/偏移、分区 OCR 与图标定位策略。
