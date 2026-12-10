# 同花顺 macOS 自动化（intel-mac14）

状态机式 GUI 自动化：模板匹配定位 + Vision OCR 读内容。主窗口没有辅助功能树，
所以不用元素树，改用固定 UI 素材锚点和相对坐标。

## 来源

本机自研（2026-12-08），源码原目录 `~/Projects/ths-state-machine-intel-mac14`；无上游仓库。依赖 macOS 同花顺桌面端、`agent-desktop`、macOS Vision/AppKit。

## 触发

当需要通过 macOS 同花顺桌面端读取行情、持仓、委托，或预览/提交买卖、撤单、监控委托状态时使用。

## 目录

```
SKILL.md              # 状态表、转移、硬规则
references/           # states.md（信号细节）、operations.md（实测命令）
scripts/
  ths.py              # agent-desktop 封装（launchctl 绕 TCC）
  uiloc.py            # 模板匹配、锚点、相对坐标
  screen_ocr.py       # bin/ocr 封装
  ths_state.py        # 状态分类 + 表单/行情解析
  ths_actions.py      # 点击、输入、预览、提交、撤单、读账户/持仓/委托
  layout.py           # 几何守卫：窗口尺寸、缩放标定、第二锚点
  order_gate.py       # 预览令牌 + 权限判定 + 确认回执
  permissions.py      # 权限模式 + 硬限额 + 配置
profiles.json         # 已验证的布局 profile
config.json           # 权限配置（技能内，默认 ask）
bin/ThsClick.app      # 后台 AXPress helper（本机编译，不入库；需辅助功能授权）
bin/thsclick          # helper 包装脚本
bin/ThsClick.swift    # helper 源码（重编译会变更签名，需重授权）
audit/                # 运行时决策审计（本地生成，不入库）
bin/ocr               # Swift + Vision 编译产物（本机编译，不入库）
assets/templates/     # 不变 UI 素材
fixtures/             # 真实截图（本地回归用，不入库；tests 需要本机自备）
requirements.txt      # Python 依赖（opencv/numpy/Pillow）
tests/                # 53 个单元测试
```

## 快速开始

`<SKILL PATH>` 表示包含 `SKILL.md` 的项目目录；执行前替换为实际路径。

```bash
cd "<SKILL PATH>"
open -a 同花顺
.venv/bin/python - <<'PY'
import sys; sys.path.insert(0, "scripts")
import ths_actions as A
print(A.state().state)
print(A.preview("600519", "100"))
print(A.read_quote())
PY
```

`preview()` 只填表并读回字段，不提交；截图见 `fixtures/last_form.png`。

`.venv` 是本机环境，不属于可迁移内容；新机器用
`uv venv && uv pip install --python .venv/bin/python -r requirements.txt`
重建。

`bin/ocr` 与 `bin/ThsClick.app` 是平台编译产物，不入库：按 `scripts/ocr.swift`
和 `bin/ThsClick.swift` 在本机编译并签名；签名变化后需重新授权辅助功能。

## 为什么这样定位

- 主窗口 AX 树为空（`snapshot` ref_count=0），登录窗除外。
- 模板匹配验证：logo 在三个页面得分 0.9991–0.9993；确定买入按钮 1.0；
  对话框按钮在两种弹窗中都能定位（y=648 / y=564）。
- 页签选中态用背景亮度：选中约 130–185，未选中约 250。
- 整串按键可能被吞，改为批量逐字符发送（间隔 120 ms，约 1.6 s/6 位）。

## 窗口变形 / 分辨率变化

- 每次动作前 `layout.ensure()`：读窗口 bounds 和截图 `scale_factor`。
- 基准 1920×969；不同则先试 `resize-window`，失败就按缩放模式校准。
- Retina 2× 截图先降采样到逻辑点，鼠标坐标与图像坐标才一致。
- logo 多尺度 0.6–1.4 粗搜，再用交易图标残差细化到 0.005；残差 > 4 px
  视为重排，返回 `S_LAYOUT_MISMATCH`，禁止点击。
- 标定结果写入 `profiles.json`；新分辨率首次只读，先预览一次。

实测：0.8× → 0.80 / 残差 0.7 px；1.25× → 1.25 / 1.3 px；非等比 0.9×1.1
被拒绝。这个应用的 `resize-window` 不生效（窗口保持 1920×969），所以真实
变形只来自显示分辨率变化。

## 性能（2026-12-08 实测）

| 动作 | 优化前 | 现在 |
|---|---|---|
| 状态识别 | ~3.5 s | ~1.5 s |
| 填代码+数量 | ~12.6 s | ~5.2 s |
| 读委托 | ~5.0 s | ~1.5 s |

做法：一次校准后缓存，用局部 ROI 校验；点击和按键合并进一个
`agent-desktop batch` 进程；`read_form` 复用调用方的布局，只重新截图。

## 委托状态监控

`scripts/monitor.py` 在「委托」页定期点刷新，比较表格内容，变化时写事件并通知。

```bash
.venv/bin/python scripts/monitor.py --duration forever --exit-on-change
.venv/bin/python scripts/monitor.py --duration 6h --min-interval 30 --max-interval 90
.venv/bin/python scripts/monitor.py --status
```

- `--duration` 支持 `30m`、`4h`、`forever`；默认 4h。
- 实际间隔在 `[min,max]` 内做三角分布，另有 8% 概率拉长 2.5–4.5 倍；点击坐标在图标内随机偏移 ±2 px，避免固定节拍。
- 变化时写 `monitor/events.jsonl` 与 `monitor/latest.json`，发 macOS 通知，并在 stdout 输出一行 JSON。加 `--exit-on-change` 时退出码 10，可让 agent 的后台任务收到完成通知。
- 检测到变化会立即重读一次确认，降低 OCR 抖动误报。
- `--mode auto|background|foreground`：默认 `auto`，ThsClick 已授权时走后
  台 AX，否则回退前台。
- 后台模式：窗口截图读取 + AXPress 刷新/切页签，应用不需要在前台，也不抢焦点。
- 前台模式保留 `--focus-policy skip|auto`；`auto` 会在用户空闲 `--idle-seconds`
  后激活同花顺。
- 状态不是 `S_ENTRUST` 时停止，不盲点；`monitor/stop` 或 SIGTERM 可优雅停止；
  `monitor.lock` 保证单实例。

## 权限模式（默认 `ask`）

配置文件：技能根目录的 `config.json`（可用 `THS_CONFIG` 覆盖）。

| 模式 | 买入 | 卖出 | 撤买 | 撤卖 | 说明 |
|---|---|---|---|---|---|
| `read` | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 只读，不下单 |
| `ask` | 确认 | 确认 | 确认 | 确认 | 默认；预览 + `确认下单 <token>` |
| `buy` | 自动 | 确认 | 自动 | 确认 | 可买 |
| `sell` | 确认 | 自动 | 确认 | 自动 | 可卖 |
| `yolo` | 自动 | 自动 | 自动 | 自动 | 全部自动，仍受硬限额 |

```bash
.venv/bin/python scripts/permissions.py show
.venv/bin/python scripts/permissions.py mode buy
.venv/bin/python scripts/permissions.py set max_order_value 3000
.venv/bin/python scripts/permissions.py set allowed_codes 159813,600977
.venv/bin/python scripts/permissions.py audit --tail 20
```

- 自动模式仍要求应用前台、状态机确认和弹窗核对；`yolo` 不绕过布局/弹窗守卫。
- 硬限额默认：单笔 5000 元、当日买入 20000 元、当日 10 笔、价格偏离 3%、交易时段。
  `0` 表示不限；`allowed_codes` 为空表示不限。
- `max_price_deviation_pct` = `|委托价 / 最新价 - 1| × 100`；3 表示最新价上下 3%。
  报价 OCR 失败只警告；市价单跳过。
- `ask` 下限额只提示，不阻断；`buy`/`sell`/`yolo` 下超限直接拒绝。
- 每次预览、提交、确认、拒绝都写 `audit/decisions.jsonl`。

## 任务生命周期

- 开始：`A.begin(page)` 拉起/恢复同花顺并切到任务页
  （`orders`、`positions`、`deals`、`funds`、`trade`、`quote`、`account`）。
- `begin(background=True)` 只恢复窗口、不抢焦点；`begin()` 默认前台，
  并记住原来的前台应用。
- 结束：`A.park()` 最小化窗口，还回原来的前台应用，并清理临时截图
  （`fixtures/last_*`、`_test_*`、`/tmp/ths_layout.png`）；原始 fixtures 保留。
- 监控运行时不要最小化：窗口截图和 AXPress 需要窗口可见；`park()` 会拒绝。
- 实测用 `AXMinimized` 属性；`miniaturized` AppleScript 属性在这个应用上不可写。

## 安全

- 前台路径和所有下单写入要求应用在前台：`look()` 先 `ensure_foreground()`，
  不在前台时 `state()` 返回 `S_NOT_FOREGROUND`。
- 后台路径只做读、刷新、切页签：`background=True` 用窗口截图，
  `refresh(background=True)` / `open_tab(..., background=True)` 用签名 helper
  `bin/ThsClick.app` 的 AXPress。不用于下单。
- `ThsClick.app` 需要「辅助功能」授权；helper 重新编译后签名变化，需要重新授权。
- `read_orders()` / `read_positions()` 默认校验当前页签，错了直接抛错；
  传 `switch=True` 会先切到对应页签再读。
- 真实账户默认 `ask`：预览 + 用户回复 `确认下单 <token>`，令牌 300 秒过期；
  `buy`/`sell`/`yolo` 按配置自动，仍走前台、状态机和弹窗守卫。
- 模拟账户（模拟练习）：测试可无确认；实盘禁用 simulate。
- 不自动登录、不碰验证码、不碰银证转账。
- 状态为 `S_DIALOG` 或 `S_UNKNOWN` 时停止，交给人看截图。

## 已验证（2026-12-08）

- 模拟账户完整流程：填 600519/100 → 预览 → 确定买入 → 确认弹窗 → 委托列表
  「未成交」→ 撤买 → 撤单弹窗 → 确认 → 行消失。
- 读行情：`600519 / 贵州茅台 / 1502.00 / -2.01%`。
- 单元测试 55 项通过（含 0.8×/1.25× 缩放、非等比拒绝、委托列解析、
  页签守卫、前台守卫、AX helper、窗口裁剪、监控变更检测、权限模式与限额）。

## 限制

### 平台
- 只支持 macOS 桌面版同花顺。依赖 `agent-desktop`（辅助功能 + CGEvent）和
  Apple Vision；Windows、Linux、手机、网页版都不能直接使用。
- 当前验证环境：Intel Mac（x86_64）、macOS 14.8.9、同花顺 5.4.0。
- `bin/ocr` 是 x86_64 二进制，最低 macOS 14.0；Apple Silicon 需要 Rosetta，
  或重新编译 arm64 版本。macOS 大版本升级后可能需要重新编译/校准。
- 技能名带 `intel-mac14` 就是为了标明这套适配范围；换平台需要重做驱动层。

### 屏幕与布局
- 只在 1920×1080 屏幕、窗口 1920×969、单窗口下完整验证。
- 其他分辨率会尝试自动标定（0.6–1.4 缩放）；非等比缩放直接拒绝。
- 多显示器、窗口移动、最小化后需要重新校准；残差 > 4 px 会停手。

### 应用版本
- 模板和相对坐标基于同花顺 5.4.0。应用升级后 UI 一改，模板就会失配。
- 失配时进入 `S_LAYOUT_MISMATCH` / `S_UNKNOWN` 并停止，不会乱点；需要更新
  模板或重新标定，属于人工维护，不是自动兼容。

### 其他
- OCR 有噪声（茅台→矛台、100→10a），表单数量用「参考金额 ÷ 价格」交叉校验。
- 登录、验证码、银证转账不自动化；只做已登录后的行情/持仓/委托读取与下单。
- 收盘后委托保持「未成交」，成交验证要等开盘。
