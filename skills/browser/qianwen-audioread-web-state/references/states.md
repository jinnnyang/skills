# States, signals, and precedence

证据日期：2026-12-10。页面：`qianwen.com/discover/audioread` 与
`qianwen.com/efficiency/doc/transcripts/<id>`。所有选择器都在真实页面跑过。

## 分类顺序（代码一致）

```
登录墙 > 空间 > 删除确认弹窗 > 导出浮层 > 行菜单 > 行内重命名
       > 导出中 toast > 详情页（编辑 > 搜索 > 笔记 > 脑图 > 默认）
       > 最新行进度（上传/解析/失败） > 已选文件 > 有可读记录 > 入口
       > S_UNKNOWN
```

为什么这样排：

- 登录墙和浏览器权限会阻断后续所有动作。
- 删除弹窗是破坏性覆盖层，必须比详情/列表先识别。
- 导出浮层、行菜单、重命名都是模态 UI，先处理才能回到页面。
- 详情页的编辑/搜索是同一页面的子状态。
- 列表进度只看**最新一行**，避免一条旧的失败记录永久卡住阅读。
- 列表 DOM 只渲染**最近 10 条记录**（`最近记录 +N` 不展开、滚动也不加载更多）；这是 UI 限制，不要把列表当完整档案。需要处理超过 10 条时按 `<=10` 分批上传并立即导出。

## 状态表

| State | Signals (probe facts) | Confidence | Allowed next | Forbidden | Exit / verify |
|---|---|---|---|---|---|
| S0_LOGIN_REQUIRED | `login.frame` 或 `login.dialog`；passport URL；页面出现「登录解锁完整功能」 | high | `task.handOff()` | 填手机号/验证码、扫码代操作 | 用户确认已登录；重新探测 `login.frame=false` |
| S1_ENTRY_IDLE | `page=audioread`，`file.selected=0`，无进行中行 | high | 上传（用户给文件）或读列表 | 无文件时点「确认」 | 选中文件或出现记录 |
| S2_FILE_SELECTED | `file.selected>=1`，`confirm_enabled=true` | high | 设语言/翻译/发言人 → 截图 → 点一次「确认」 | 连续点确认、并行第二个上传 | toast「任务添加成功」；最新行进入上传中 |
| S3_UPLOADING | 最新行 `status` 匹配 `上传中`（可能含 `N%`） | high | `waitForFunction` 轮询 | 再点确认、刷新页面、关闭标签页 | 状态变为解析中或完成 |
| S4_PROCESSING | 最新行 `status` 匹配 `解析中/转写中/处理中/生成中/排队中` | high | 轮询；可先读旧记录 | 打开未完成的记录、重复上传 | 状态清空且时长>0 |
| S5_LIST_READY | 至少一行 `state=ready`（无状态且时长>0） | high | 打开详情、导出、重命名、收藏、笔记 | 把 `00:00` 当完成；把时长>0 当作导读已生成 | 打开后进入详情状态；导出前等详情出现 `全文概要/章节速览` 且无处理中状态、导出按钮可用 |
| S6_PROCESS_FAILED | 最新行 `status` 匹配 `失败/错误/已失效/无法处理`，且没有可读旧记录 | high | 记录文案并停；询问用户 | 盲目重试同一文件 | 用户决定换文件；重新探测 |
| S7_ROW_MENU | `row_menu_items` 非空（导出/删除） | high | 导出或删除（删除先过门禁） | 在菜单外猜按钮 | 菜单关闭或进入下一状态 |
| S8_RENAME_INLINE | `rename_input.visible=true` | high | 填标题 → Enter | 空标题、超长标题、并发改名 | toast「标题修改成功」；行标题更新 |
| S9_EXPORT_PANEL | `export_panel.visible=true`；含「文档格式」 | high | 勾选项目 → 设格式 → 点一次导出 | 空选择导出、格式不支持 | toast「导出中」→「导出成功」 |
| S10_DELETE_CONFIRM | `delete_modal.visible`；文案含「确定删除本记录吗」「删除后将无法恢复」 | high | 门禁通过后点「确定删除」；否则「再考虑下」 | 未确认就点、结果未知时重试 | toast「记录删除成功」且行消失 |
| S11_DETAIL | `detail.present=true`，非编辑/搜索 | high | 读导读/原文、导出、收藏、重命名、写笔记、删除 | 把导读空当成转写失败 | 切换 tab 或返回列表 |
| S12_DETAIL_EDIT | 可见 input `placeholder=请输入发言人`；标题输入框常驻不算 | high | 改标题/发言人 → 点保存图标 | 未保存就离开、批量改名 | toast「保存成功」；重新探测 |
| S13_DETAIL_SEARCH | 可见 input `placeholder=输入内容回车进行搜索` | high | 输入 → Enter → 读 1/N | 空查询、频繁切换关键词 | 点「取消」关闭；计数可见 |
| S14_DETAIL_NOTES | 激活 tab=笔记；`.note-editor` 存在 | high | 点编辑区 → 粘贴 → 等自动保存 | 把 placeholder 当已保存 | 页脚「已保存于 HH:MM:SS」；刷新核对 |
| S15_DETAIL_MINDMAP | 激活 tab=脑图；SVG 节点出现 | high | 读图或导出 .md | 直接改 SVG/节点 | 切回导读或导出成功 |
| S16_EXPORTING | `toasts` 含「导出中」或已点导出 | high | 轮询 `~/Downloads` 新文件；toast 仅作辅助 | 重复点导出、只等 toast 就重试、同时改格式 | `~/Downloads` 出现新的 `标题_原文*.md` 且大小>0；toast 可能缺失 |
| S17_WORKSPACE | URL `/creations/` 或 `workspace=true` | high | 返回 audioread 页 | 在空间里批量删改 | 回到 `/discover/audioread` |
| S_UNKNOWN | 无匹配；或 probe 缺键 | low | 截图、问用户、停 | 任何写入 | 重新探测 |

## 进度判定

`row_status()`：

- `failed`：状态含 失败/错误/已失效/无法处理。
- `uploading`：状态含 上传中（`上传中 50%` 也算）。
- `processing`：状态含 解析中/转写中/处理中/生成中/排队中/等待中；**任何未知状态文案也归到这里**。
- `ready`：状态为空，且时长匹配 `\d+:\d{2}(:\d{2})?` 且不是 `00:00`。
- `unknown`：无状态且时长无效。

列表顺序是最新在前；只根据 `rows[0]` 决定全局进度。旧失败行不会让状态机卡在 S6。

## 实测时间线（11 秒 aiff，517 KB）

| 时间 | 观察 |
|---|---|
| t+0s | 点确认，toast「任务添加成功，请在「我的记录」查看进展」 |
| t+1..30s | 行状态「上传中」，大小 0；网络直传 OSS |
| t+31s | 「上传中 50%」 |
| t+32s | 「解析中」，大小 517.0 K |
| t+约 90s | 状态清空，时长 00:11；打开详情，原文/关键词已生成 |

- 网络层：`record/oss/token/get` → OSS `tingwu/prod/file_trans_origin*` → `record/upload_heartbeat` → `record/start` → `record/list` + `record/list/poll`（约每 10 秒）。
- WebSocket 帧也约每 10 秒，属于心跳；不要依赖它判断完成。
- 直接 `page.fetch` 调 `api.qianwen.com` 返回 `NOT_LOGIN`（缺页面鉴权头）。以 DOM 为准。

## 导出矩阵（实测）

| 项目 | 支持格式 | 默认 |
|---|---|---|
| 原文 | .docx .pdf .txt .md .srt | .docx |
| 导读 | .docx .pdf .txt .md | .docx |
| 脑图 | .md .jpg .xmind | .xmind |
| 笔记 | .docx .pdf .txt .md | .docx |
| 音视频 | .mp3 / .mp4 | — （勾选后无格式选择，未纳入 `check_export`） |

推荐勾选：导读(.md) + 脑图(.md) + 原文(.md)。一次导出生成三个文件。

## 稳定选择器（已验证）

| 事实 | 选择器/方法 |
|---|---|
| 记录行（数据行） | `.row-box-line` 且包含 `.titleContent`（表头也带 row-box-line，必须排除） |
| 标题 | `.rowTitle .titleContent` |
| 行内改名 | `textarea.cardTitleTextArea` |
| 导出项 | `.PanelBodyCompo__Item`；勾选 `[role=checkbox]`；格式 `.PanelBodyCompo__SelectSingle` |
| 行菜单 | `.ant-dropdown:not(.ant-dropdown-hidden) .ant-dropdown-menu-item` |
| 删除弹窗 | `.ant-modal-root` 且文本含「确定删除本记录吗」 |
| 登录墙 | `iframe[src*="passport"]`；文本「登录解锁完整功能」 |
| 搜索框 | `input[placeholder*="输入内容回车进行搜索"]` |
| 笔记编辑器 | `.note-editor`（Cangjie，shadow DOM；用坐标点击 + paste） |
| 详情段落 | div 文本匹配 `^发言人[^\n]*\n\d{1,2}:\d{2}\n`，且没有同构子节点 |
| 激活 tab | tab 栏（y<140）文字为 导读/脑图/笔记，且颜色深或有子元素；未激活为灰色 |

哈希类名（`sc-...`）不稳定，不写进分类器；probe.js 只用结构、文本和 aria 属性。

## 输入处理与列表策略

- **视频 = 音频**：上传视频后，千问先转成音频再转写；总结只来自语音，不含 PPT/画面/字幕。需要画面信息时另行截帧。
- **一个长音频优先**：约 1 小时的连续录音最合适；一次上传一条，转写时间线和导读都更完整。
- **短音频/视频先合并**：多个短文件合并成一个长文件再上传，减少记录数、上传次数和列表清理工作。
- **列表是工作队列**：导出三份 md 到 `<SKILL PATH>/exports/<日期>_<标题>/` 并核对后，按删除门禁清理云端记录；这个目录是结果缓存。不要删除未导出或未确认的记录；「清理全部」必须先逐条列出并逐条确认。

## 边界情况

- **登录墙在选文件后出现**：上传动作会触发 passport iframe。选文件前先探测；如果出现，handOff，登录后重新选文件。
- **下载多个文件权限**：连续导出时 Chromium 会询问。ego 抛「browser permission prompt」时立即停止并 handOff；用户点允许后再 `takeOverTaskSpace`。
- **toast 重复**：React 严格模式下同一 toast 可能出现 4–5 次；只判断“存在”，不要计数。
- **列表标题被截断**：UI 用省略号；`titleContent` 的 innerText 可能是完整标题，匹配时用前缀或时间双条件。
- **记录同名**：删除/重命名前用“标题 + 创建时间”定位；只用标题会误删。
- **空间**：`最近记录 +2` 是 `/creations/folders/0` 的入口，不是更多记录；空间里只有另一套会议录音。
- **短音频导读为空**：11 秒测试音频显示「抱歉，全文内容太短了，无总结内容哦」；不是失败，读原文即可。
- **未验证**：真实失败文案、超长文件的“转写中/生成中”阶段、导读生成耗时。遇到未知状态按 processing 等待，不重试。
