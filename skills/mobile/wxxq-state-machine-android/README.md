# wxxq-state-machine-android

王者万象棋（com.tencent.tmgp.osgame）排位对局的 Android GUI 状态机：只凭当前一帧 OCR 文本分类状态并给出唯一动作；含分类器脚本与回归 fixtures。

## 来源

本机自研（2026-12-18）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/wxxq-state-machine-android`。仓库副本与安装副本需手工同步。

## 触发

王者万象棋（com.tencent.tmgp.osgame）排位对局的 GUI 状态机技能。只靠当前一帧的 OCR 文本识别「我现在在哪」（大厅/模式选择/等排位/匹配确认/选棋手/载入/挑选搭配/天赋三选一/准备/拍卖/等待/离场/结算），并给出该状态下唯一允许的动作与下一步。含纯分类器脚本、准备阶段解析器与回归 fixtures。

## 文件

```
  fixtures/battle_stats.json
  fixtures/battle_wait_auction.json
  fixtures/lobby.json
  fixtures/lobby_team_lobby.json
  fixtures/mode_select.json
  fixtures/pick_chess.json
  fixtures/prep_round1.json
  fixtures/prep_round10.json
  fixtures/prep_round11.json
  fixtures/prep_round2_ocr_err.json
  fixtures/prep_round4.json
  fixtures/prep_round5.json
  fixtures/result_screen.json
  fixtures/talent_choice.json
  fixtures/weapon_mod.json
  references/known-issues.md
  references/operations.md
  references/state-model.md
  scripts/test_wxxq_state.py
  scripts/wxxq_state.py
SKILL.md
```
