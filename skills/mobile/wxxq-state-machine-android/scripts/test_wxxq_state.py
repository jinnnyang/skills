import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wxxq_state import classify, parse_prep

FX = os.path.join(HERE, "..", "fixtures")

EXPECTED = {
    "lobby.json": ("S_LOBBY", ""),
    "lobby_team_lobby.json": ("S_WAIT_QUEUE", ""),
    "mode_select.json": ("S_MODE_SELECT", ""),
    "pick_chess.json": ("S_PICK_CHESS", ""),
    "prep_round1.json": ("S_IN_MATCH", "PREP"),
    "prep_round2_ocr_err.json": ("S_IN_MATCH", "PREP"),
    "prep_round4.json": ("S_IN_MATCH", "PREP"),
    "prep_round5.json": ("S_IN_MATCH", "PREP"),
    "prep_round10.json": ("S_IN_MATCH", "PREP"),
    "prep_round11.json": ("S_IN_MATCH", "PREP"),
    "talent_choice.json": ("S_IN_MATCH", "PREP_TALENT"),
    "result_screen.json": ("S_RESULT", ""),
    "weapon_mod.json": ("S_IN_MATCH", "WEAPON_MOD"),
    "battle_stats.json": ("S_IN_MATCH", "BATTLE"),
    "battle_wait_auction.json": ("S_IN_MATCH", "BATTLE_WAIT"),
}

def main():
    bad = []
    for fn, (es, esub) in EXPECTED.items():
        items = json.load(open(os.path.join(FX, fn), encoding="utf-8"))
        st, sub, note = classify(items)
        ok = (st == es and sub == esub)
        print(("OK  " if ok else "FAIL"), fn, "->", st, sub, "|", note)
        if not ok:
            bad.append(fn)
    # 解析器冒烟
    p = parse_prep(json.load(open(os.path.join(FX, "prep_round5.json"), encoding="utf-8")))
    assert p.get("round") == 5, p
    print("parse_prep:", p)
    if bad:
        raise SystemExit("failed: %s" % bad)
    print("all passed")

if __name__ == "__main__":
    main()
