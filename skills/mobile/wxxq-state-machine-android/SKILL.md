---
name: wxxq-state-machine-android
description: 王者万象棋（com.tencent.tmgp.osgame）排位对局的 GUI 状态机技能。只靠当前一帧的 OCR 文本识别「我现在在哪」（大厅/模式选择/等排位/匹配确认/选棋手/载入/挑选搭配/天赋三选一/准备/拍卖/等待/离场/结算），并给出该状态下唯一允许的动作与下一步。含纯分类器脚本、准备阶段解析器与回归 fixtures。
---

# 王者万象棋 Android 状态机

核心：**识别只看当前一帧，不依赖上一帧**（用户同时操作手机时也成立）；每帧输出 (状态, 子状态) → 唯一动作。

## 能力矩阵（2026-12-18 实测，PZ261A 2670x1200 横屏）

| 层 | 可用性 | 说明 |
|---|---|---|
| 官方 API | 无 | 只有游戏客户端 |
| 无障碍树 | 无 | 自绘游戏画面，元素列表为空 |
| 屏幕 OCR | 可用 | adb exec-out screencap + RapidOCR(1200 宽) ≈ 1.2s/帧 |
| 坐标点击/滑动 | 可用 | `adb shell input tap / swipe` |
| Pinky `phone_observe` | 可用但慢 | 单步 3–10s，20–35s 倒计时下不够用 |
| 后台运行 | 可用 | 需后台脚本循环（不能靠模型往返） |

## 状态表（按优先级匹配，先命中先返回）

见 `scripts/wxxq_state.py` 的 `classify(items)`。摘要：

| 状态 | OCR 信号 | 唯一动作 |
|---|---|---|
| S_MATCH_CONFIRM | `匹配成功` | 点 `确定`（20s 内） |
| S_PICK_CHESS | `选择棋手` | 点香香头像 → 点 `确定`（9s 内） |
| S_IN_MATCH/PREGAME_BUILD | `挑选搭配` | 4s 内选搭配 |
| S_IN_MATCH/PREP_TALENT | `全局1次` + `刷新` | 三选一天赋 |
| S_IN_MATCH/AUCTION | `已拍出` | 出价或等 |
| S_IN_MATCH/WAIT_OTHERS_ROUND | `第N回合` + `等待其他` | 等 |
| S_IN_MATCH/PREP | `第N回合|Xs` | 拖牌上场 / 升级 / 拖商店牌上战场 / 免费刷新 / 准备 |
| S_WAIT_QUEUE | `开始匹配` | 点 `开始匹配` |
| S_MODE_SELECT | `开始游戏` + `万象大赛` | 点 `开始游戏` |
| S_LOBBY | `开始游戏` | 点 `开始游戏` |
| S_LOADING | `本局禁用` / `商店中的卡牌` | 等 |
| S_DEFEAT_WAIT | `确认离场` | 点 `确认离场` → 回等待排位 |
| S_VICTORY / S_RESULT | `胜利`/`吃鸡` / `结算` | 等待 → 回等待排位 |
| S_TRANSITION | 文本 ≤ 8 且英文（GAME ON 等） | 等 |
| S_UNKNOWN | 都不匹配 | 停，截图交人 |

## 对局准备阶段（PREP）关键事实

- 商店卡/手牌：**拖到战场**才打出（点击只是选中）。提示语：「商店中的卡牌拖拽至战场，可直接购买并使用。」
- 人口满时拖拽无效，提示：`人口不足，升级棋手至3/5级可增加人口上限` → 先点左下 `升级`。
- 棋盘右上 `6/6` = 上阵/人口；底部 `4/15`、`1/17` 是手牌/经验计数（OCR 位置见 state-model）。
- 右侧 `准备` ↔ `取消` 胶囊按钮（2535,876）；`免费刷新`（2504,605）带 `xN`。
- 每回合 20–65s 倒计时，操作必须由脚本在循环内完成。

## 用法

```python
import json, os
from scripts.wxxq_state import classify, parse_prep, ACTIONS
items = ocr(screenshot)          # [{"t","cx","cy"}, ...] 2670x1200 坐标
state, sub, note = classify(items)
```

回归测试：`python scripts/test_wxxq_state.py`（fixtures 11 帧，覆盖大厅/模式/排队/选棋手/准备/天赋）。

详见：`references/state-model.md`（信号优先级+布局锚点）、`references/operations.md`（已验证操作配方与坐标）、`references/known-issues.md`（OCR 噪音与纠正记录）。
