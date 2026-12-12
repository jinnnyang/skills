#!/usr/bin/env python3
"""Fixture-driven cases for the GitHub state machine."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from classify import classify

cases = json.loads((HERE.parent / "fixtures" / "cases.json").read_text())
for case in cases:
    got = classify(case["probe"])
    exp = case["expect"]
    assert got.session == exp["session"], f'{case["name"]}: session {got.session} != {exp["session"]}'
    assert got.page == exp["page"], f'{case["name"]}: page {got.page} != {exp["page"]}'
    if "result" in exp:
        assert got.result == exp["result"], f'{case["name"]}: result {got.result} != {exp["result"]}'
    if "handoff" in exp:
        assert got.handoff == exp["handoff"], f'{case["name"]}: handoff {got.handoff} != {exp["handoff"]}'
print(f"{len(cases)} fixture cases passed")
