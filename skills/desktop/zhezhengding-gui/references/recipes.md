# 操作配方

## 1. 看状态

```bash
uv run --with rapidocr-onnxruntime --with pillow --with numpy python scripts/zzd_gui.py state
```

返回 `READY` 或 `LOCKED`，并在 `%TEMP%\zzd-gui\state.png` 留一张当前窗口截图。若 `LOCKED`，停下并请用户解锁。

## 2. 打开会话

```bash
python scripts/zzd_gui.py open-chat "数科集团工会会员群"
```

步骤：确保主窗口在前台 → 抓图 OCR → 若右侧标题区已是目标群则结束 → **先扫左侧会话列表**（消息视图固定左栏 x=98..451，宽 353；标题可截断，按公共前缀匹配，并读同一条目附近的最近消息摘要）→ 点目标会话 → 等约 1 秒。左侧唯一匹配且已有最近消息摘要时可直接发送，不再做右侧标题二次核验；列表里没有、无消息摘要或重名时才走搜索/二次核对。

同名群或候选 >1 时：不猜。传 `--hint "摘要里的词"`，或停下来让用户选。搜索只是兜底，搜索结果同样必须用右侧标题/资料区确认，不能只看结果列表第一项。

## 2.1 左侧列表的信任边界（浙政钉）

- 点开过的联系人都在左侧“全部”列表；越近的消息越靠上（置顶除外）。
- 唯一匹配 + 有最近消息摘要 = 可直接点击并发送，不用再做标题/资料二次核对。
- 需要二次核对：左侧没有目标（走搜索）、列表里有但从未发过消息（没有摘要）、列表里有两条以上重名。

## 3. 下载附件

```bash
python scripts/zzd_gui.py download \
  --chat "数科集团工会会员群" \
  --match "报名表" \
  --dest "C:\Users\jinnn\Downloads\数科集团工会补贴\...xlsx"
```

步骤：先 `open-chat` → 每次 OCR 找所有“下载”按钮 → 用上方 350px 内的文字匹配 `--match` → 点击目标“下载” → 等待同 pid 的另存为 `#32770` → 循环枚举文件名 Edit 和保存按钮 → 写入目标路径 → 点击保存 → 等窗口关闭 → 检查目标文件存在且非空 → 重新 OCR 看卡片是否出现“打开”+“打开文件夹”。

常见返回：

- `{"ok": true, "stage": "DONE", "path": ..., "size": ..., "local_signal": true}`：成功。
- `{"ok": false, "stage": "locked"}`：先解锁。
- `{"ok": false, "stage": "open_chat"}`：群名未打开；检查搜索框里的 crumbs 或字号。
- `{"ok": false, "stage": "save_dialog", "detail": "NO_FILENAME_EDIT"}`：另存为窗口的子控件延迟；重跑或手动查看当前截图。
- `{"ok": false, "stage": "already_local"}`：聊天里已是本地文件但没有下载按钮；检查目标路径，别重复下载。

## 4. 检查下载信号

下载成功后卡片应显示两个按钮：`打开` 和 `打开文件夹`；此前是 `下载`。两者是同一文件从云端变成本地的状态变化。`打开` 会启动关联程序，`打开文件夹` 会打开资源管理器；除非要核对位置，默认不点击。

## 5. 发送消息

```bash
python scripts/zzd_gui.py send-message "朱金阳" --text "测试消息"
```

1. `scan_left_list`：左侧列表 → 首页命中 `FOUND_TOP` 可发送，后页命中 `FOUND_LATER` 要打开资料页核对，到底 `NOT_FOUND` 转搜索。
2. 点击输入框、粘贴、点击蓝色“发送”按钮。
3. 验证：消息气泡出现在右侧聊天区，且输入区不再含这段文本。不能拿占位提示仍存在与否判断清空。
