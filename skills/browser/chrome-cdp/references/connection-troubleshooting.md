# CDP 连接排障与非常规目标

## 连接排障（按序检查）

1. **先验证端口活着**：`curl -s http://127.0.0.1:9222/json/version`。失败说明浏览器根本没开调试端口，别调 CLI。
2. **直接 WebSocket 探针定位层**：
   ```js
   node -e "const ws=new WebSocket('ws://127.0.0.1:9222/devtools/browser/<uuid>'); ws.onopen=()=>{console.log('OPEN');process.exit(0)}; ws.onerror=()=>{console.log('ERR');process.exit(1)}; setTimeout(()=>process.exit(2),5000)"
   ```
   probe OPEN 但 CLI 报 `WebSocket error` → 是 `DevToolsActivePort` 定位问题，不是连接问题。
3. **DevToolsActivePort 文件**：内容必须是**两行**：端口号 + browser WS 路径（含完整 UUID，从 `/json/version` 的 `webSocketDebuggerUrl` 抄）。手造只写端口的单行文件会导致 CLI 构造出 `ws://host:port` 裸 URL 而连接失败。
4. **CDP_PORT_FILE 必须 Windows 实路径**：MSYS/git-bash 的 `/tmp/...` 路径对 Node 进程不可见（脚本用 `existsSync` 判文件存在）。把文件复制到 `%LOCALAPPDATA%\hermes\cache\scratch\DevToolsActivePort` 之类的 Windows 路径，并直接以 `C:\...` 反斜杠形式传给环境变量。

## Chromium 壳应用（非标准 Chrome）

- 任何 Chromium 内核桌面应用都能用本技能驱动：找它的 `User Data` 目录确认 profile，带 `--remote-debugging-port=9222` 启动即可。
- **普通双击启动不带调试端口**：需要先杀掉现有进程再带参重启（PowerShell：`Stop-Process -Id <pid> -Force` 然后 `Start-Process '<exe>' -ArgumentList '--remote-debugging-port=9222'`）。PID 找主进程：`Get-CimInstance Win32_Process -Filter "Name='<exe>'"` 中不含 `--type=` 的那条。
- 主进程命令行可直接判断当前是否带调试参数，无需先猜。
- 给别的 agent 用时写启动器脚本固化带参启动，否则每次都要手动重启。
- **PowerShell from bash 陷阱**：内联 `-Command "...$_.Property..."` 会被 bash 展开/MSYS 路径改写弄坏；把 PowerShell 脚本写到 `.ps1` 文件再用 `-File` 执行，`$_.` 这类变量才安全。

## 自定义 scheme 的 web 应用（如 doubao://）

Chromium 壳应用常用自定义 scheme 加载其 UI（在 `/json` 列表里能看到 `doubao://doubao-chat/chat` 之类）。这类页面就是普通 DOM，`eval`/`shot`/`snap` 全部照常工作，不因 scheme 非标准而受限。

应用重启后 `/json` 里的 targetId 全部更换——重启后必须重新 `list`，旧前缀全作废。同一调试端口可能存在多个同名页面，`eval` 前先确认目标页面的 `location.href`。

## 抓真实网络请求（Network 域监听）

需要页面的真实 API 请求体（schema、端点、参数）时，用 CDP `Network.enable` 监听 `Network.requestWillBeSent` 事件，比翻 bundle 或手猜 schema 快得多。写监听脚本的规则：

- **必须前台运行**：terminal 工具的 background=true 会给 Node 脚本接「stdin is not a tty」直接退出。在一条前台命令里用 `(node listen.mjs > log 2>&1 &)` 子壳启动监听，sleep 数秒后在同一条命令里触发页面动作，再 sleep 后读 log。
- **写文件用 resolve() 拼 Windows 绝对路径**：`new URL('file:///...').pathname` 在 Windows 会产出 `C:\C:\...` 双盘符路径，写入时 ENOENT 崩溃且丢掉已捕获的数据。先 `JSON.stringify` 到 log（stdout 重定向到文件）再解析更稳。
- **页面动作和监听同一条命令触发**：分两条 terminal 调用时序不可控，容易在监听就绪前发出请求。
- 过滤条件用正则匹配 URL 路径（如 `/chat\/completion|chunk_stream/`），`request.postData` 就是完整请求体。

**可直接复用的监听脚本**：`scripts/capture-network.mjs <targetIdPrefix> <portFile> <urlRegex> [durationS=60]`——监听匹配 URL 的请求，每个请求输出一行 JSON（含 POST body）到 stdout，重定向到文件后解析。前台运行，用法：
```bash
(node scripts/capture-network.mjs 552EF84F "$PORT_FILE" 'chat/completion' 60 > cap.jsonl &) ; sleep 4; <触发页面动作>; sleep 15; cat cap.jsonl
```

## 提取内容的防错规则

- 应用图标/侧栏缩略图与内容图常同域名同 CDN：按 `naturalWidth > 1000` 或内容区祖先过滤，不要按域名过滤后直接当结果。曾把侧栏会话缩略图（320px rounded-full）当成用户要的生成图发给用户——展示前必须核对图片来自内容区且尺寸合理。
- 要拿某个会话/详情里的东西：先点进对应列表项（确认 `location.href` 已切到该详情），再从 DOM 提取；主页面 DOM 里可能根本没有目标内容。

## 相关经验：为桌面应用找内部 API

当目标是给 Chromium 壳应用（如豆包桌面端）做协议级对接时，顺序是：① `performance.getEntriesByType('resource')` 里常有现成的真实请求 URL（含完整 query 参数模板，可直接复用）；② 静态分析本地明文 JS（壳层 main.js 通常只有端点清单，真正的 payload 构造在 CDN 上的 webpack 异步 chunk 里，chunk 文件名=名称+hash，hash 表在入口 HTML 里）；③ 都不够时用上面的 Network 域抓真实请求——一次真实样本胜过翻十个 chunk。
