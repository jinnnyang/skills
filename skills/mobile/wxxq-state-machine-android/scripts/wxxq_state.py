"""王者万象棋 (com.tencent.tmgp.osgame) 纯状态分类器。

输入: OCR items = [{"t": text, "cx": x, "cy": y}, ...]  (坐标 2670x1200 全分辨率)
输出: (state, substate, note)
分类只看当前这一帧，不依赖任何上一帧记忆（多人同时操作也成立）。
"""

import re

# ---- 状态名（对应顶层流程） ----
# S_LOBBY / S_MODE_SELECT            大厅 / 模式选择
# S_WAIT_QUEUE                       等待排位（组队大厅，可点开始匹配）
# S_MATCH_CONFIRM                    等待确认（匹配成功，20s 内点 确定）
# S_OTHERS_CONFIRM                   等待其他玩家确认（等待其他人）
# S_PICK_CHESS                       等待选择棋手
# S_LOADING                          等待进入游戏（载入/禁用提示）
# S_TRANSITION                       过渡动画（无文本）
# S_IN_MATCH + PREGAME_BUILD         开始对局 → 挑选搭配 (4s)
# S_IN_MATCH + PREP_TALENT           对局 → 准备阶段·天赋三选一(天降增幅)
# S_IN_MATCH + PREP                  对局 → 准备阶段（商店/手牌/棋子）
# S_IN_MATCH + AUCTION               对局 → 拍卖阶段
# S_IN_MATCH + WAIT_OTHERS_ROUND     对局 → 已交卷，等待其他玩家
# S_DEFEAT_WAIT / S_VICTORY / S_RESULT
# S_UNKNOWN

def _j(items):
    return " | ".join(it["t"] for it in items)

_TALENT_MARKS = ("全局1次",)

def classify(items):
    j = _j(items)
    t = [it["t"] for it in items]

    if "再来一局" in j or ("复盘" in j and "奖励" in j):
        return "S_RESULT", "", "结算：点「再来一局」或 回大厅"

    if "匹配成功" in j:
        return "S_MATCH_CONFIRM", "", "点「确定」(20s 内)"

    if "选择棋手" in j:
        return "S_PICK_CHESS", "", "点 香香 头像 → 点「确定」"

    if "挑选搭配" in j:
        m = re.search(r"挑选搭配[^0-9]{0,4}(\d+)\s*[sS]", j)
        return "S_IN_MATCH", "PREGAME_BUILD", f"4s 内选搭配 {m.group(0) if m else ''}".strip()

    if "战术·" in j and ("武器改造" in j or "WEAPON" in j):
        return "S_IN_MATCH", "WEAPON_MOD", "武器改造二选一"

    if "等待其他玩家战斗结束" in j:
        return "S_IN_MATCH", "BATTLE_WAIT", "等待其他玩家战斗结束"

    if "AUCTION BEGINS" in j:
        return "S_IN_MATCH", "AUCTION", "拍卖即将开始"

    m = re.search(r"第\s*(\d+)\s*回[合台]", j)
    if m:
        rnd = int(m.group(1))
        if "战斗统计" in j:
            return "S_IN_MATCH", "BATTLE", f"第{rnd}回合·战斗"
        if "已拍出" in j or "拍卖" in j:
            return "S_IN_MATCH", "AUCTION", f"第{rnd}回合·拍卖"
        if "等待其他" in j:
            return "S_IN_MATCH", "WAIT_OTHERS_ROUND", f"第{rnd}回合·等待其他玩家"
        return "S_IN_MATCH", "PREP", f"第{rnd}回合·准备"

    if any(k in j for k in _TALENT_MARKS) and ("刷新" in j or "天赋" in j):
        return "S_IN_MATCH", "PREP_TALENT", "天赋三选一"

    if "已拍出" in j:
        return "S_IN_MATCH", "AUCTION", "拍卖"

    if "开始匹配" in j:
        return "S_WAIT_QUEUE", "", "点「开始匹配」"

    if "开始游戏" in j:
        if "万象大赛" in j or "排位" in j:
            return "S_MODE_SELECT", "", "模式选择 → 点「开始游戏」"
        return "S_LOBBY", "", "大厅 → 点「开始游戏」"

    if "本局禁用" in j or "商店中的卡牌" in j:
        return "S_LOADING", "", "等待进入对局"

    if "确认离场" in j:
        return "S_DEFEAT_WAIT", "", "点「确认离场」→ 回等待排位"

    if any(k in j for k in ("吃鸡", "夺冠", "胜利")):
        return "S_VICTORY", "", "胜利动画"

    if any(k in j for k in ("最终排名", "本局结算", "结算")):
        return "S_RESULT", "", "结算 → 回等待排位"

    if len(items) <= 8 and any(re.search(r"[A-Za-z]{3,}", x) for x in t):
        return "S_TRANSITION", "", "过渡/加载动画，等待"

    if len(items) <= 5:
        return "S_TRANSITION", "", "过渡/加载动画，等待"

    return "S_UNKNOWN", "", "不认识：截图停止，不猜"


ACTIONS = {
    ("S_LOBBY", ""): "点「开始游戏」→ S_MODE_SELECT",
    ("S_MODE_SELECT", ""): "点「开始游戏」→ S_WAIT_QUEUE",
    ("S_WAIT_QUEUE", ""): "点「开始匹配」→ S_MATCH_CONFIRM",
    ("S_MATCH_CONFIRM", ""): "点「确定」(20s)→ S_OTHERS_CONFIRM / S_PICK_CHESS",
    ("S_OTHERS_CONFIRM", ""): "等待其他玩家确认",
    ("S_PICK_CHESS", ""): "点 香香 头像 → 点「确定」→ S_LOADING",
    ("S_LOADING", ""): "等待进入对局",
    ("S_TRANSITION", ""): "等待",
    ("S_IN_MATCH", "PREGAME_BUILD"): "4 秒内点一个搭配",
    ("S_IN_MATCH", "PREP_TALENT"): "三选一天赋（可刷新 1 次）",
    ("S_IN_MATCH", "PREP"): "拖牌上场/商店牌拖到战场/升级/准备",
    ("S_IN_MATCH", "AUCTION"): "拍卖：出价或等",
    ("S_IN_MATCH", "WAIT_OTHERS_ROUND"): "等待本轮结束",
    ("S_DEFEAT_WAIT", ""): "点「确认离场」→ S_WAIT_QUEUE",
    ("S_VICTORY", ""): "等待结算",
    ("S_RESULT", ""): "结算 → S_WAIT_QUEUE",
    ("S_UNKNOWN", ""): "停：截图交给人",
}


def parse_prep(items):
    """对 PREP 帧做数值解析（尽量宽容 OCR 噪音）。"""
    j = _j(items)
    out = {}
    m = re.search(r"第\s*(\d+)\s*回[合台]", j)
    if m:
        out["round"] = int(m.group(1))
    m = re.search(r"回[合台][^0-9]{0,4}(\d+)\s*[sS]?\b", j)
    if m:
        out["timer"] = int(m.group(1))
    # 金币：右下角大数字 (cx>2380, 980<cy<1140)
    for it in items:
        if it["cx"] > 2380 and 980 < it["cy"] < 1140 and re.fullmatch(r"\d+", it["t"].strip()):
            out["gold"] = int(it["t"].strip())
            break
    # 手牌：底部 y>1080 的卡名
    out["hand"] = [it["t"] for it in items if it["cy"] > 1080 and 700 < it["cx"] < 2300 and len(it["t"]) <= 5]
    # 上阵/人口
    fr = [it for it in items if re.fullmatch(r"\d+\s*/\s*\d+", it["t"].strip()) and it["cy"] > 1100]
    out["counts"] = [x["t"] for x in fr]
    return out
