#!/usr/bin/env python3
"""Check every skill under skills/ for structure, README provenance and
trigger docs, and check the marketplace registry is in sync.

Usage: python scripts/check_skills.py [--root PATH]
Exit 0 when all checks pass, 1 otherwise.
"""

import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_marketplace import MARKETPLACE, scan_skills  # noqa: E402
import json  # noqa: E402

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# A heading or table-row key. Chinese words match by prefix; English words need a word boundary.
SOURCE_RE = re.compile(r"(?im)^\s*(#{1,6}\s*|\|\s*)(来源|(source|origin|provenance)\b)")
TRIGGER_RE = re.compile(r"(?im)^\s*(#{1,6}\s*|\|\s*)(触发|何时|使用时机|使用场景|适用|(when|triggers?)\b)")
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)


def check_skill_md(skill_dir: Path) -> list[str]:
    text = (skill_dir / "SKILL.md").read_text(encoding="utf-8-sig")
    m = FRONTMATTER_RE.match(text)
    if not m:
        return ["SKILL.md: missing YAML frontmatter"]
    try:
        meta = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        return [f"SKILL.md: invalid YAML frontmatter ({e})"]
    if not isinstance(meta, dict):
        return ["SKILL.md: frontmatter is not a mapping"]

    errors = []
    name = meta.get("name")
    if not isinstance(name, str) or not name:
        errors.append("SKILL.md: missing 'name'")
    else:
        if not NAME_RE.match(name) or len(name) > 64:
            errors.append(f"SKILL.md: name '{name}' must be kebab-case, <= 64 chars")
        if name != skill_dir.name:
            errors.append(f"SKILL.md: name '{name}' != directory '{skill_dir.name}'")
    desc = meta.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append("SKILL.md: missing 'description'")
    else:
        if len(desc) > 1024:
            errors.append("SKILL.md: description > 1024 chars")
        if "<" in desc or ">" in desc:
            errors.append("SKILL.md: description contains angle brackets")
    return errors


def check_readme(skill_dir: Path) -> list[str]:
    readme = skill_dir / "README.md"
    if not readme.is_file():
        return ["README.md: missing"]
    text = readme.read_text(encoding="utf-8-sig")
    errors = []
    if not SOURCE_RE.search(text):
        errors.append("README.md: no source section (来源 / Source / Origin)")
    if not TRIGGER_RE.search(text):
        errors.append("README.md: no trigger section (触发 / When / Trigger)")
    return errors


def check_registry(root: Path, skill_paths: list[str]) -> list[str]:
    mf = json.loads((root / MARKETPLACE).read_text(encoding="utf-8"))
    plugins = mf.get("plugins", [])
    if len(plugins) != 1:
        return [f"{MARKETPLACE.as_posix()}: expected exactly 1 plugin, got {len(plugins)}"]
    if plugins[0].get("skills", []) == skill_paths:
        return []
    return [f"{MARKETPLACE.as_posix()}: out of sync with skills/ "
            f"(run scripts/gen_marketplace.py)"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = ap.parse_args()
    root: Path = args.root

    skill_paths = scan_skills(root)
    if not skill_paths:
        print("ERROR: no SKILL.md found under skills/", file=sys.stderr)
        return 1

    failures: dict[str, list[str]] = {}
    for rel in skill_paths:
        skill_dir = root / rel
        try:
            errors = check_skill_md(skill_dir) + check_readme(skill_dir)
        except (OSError, UnicodeDecodeError) as e:
            errors = [f"cannot read file: {e}"]
        if errors:
            failures[rel] = errors
    try:
        registry_errors = check_registry(root, skill_paths)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        registry_errors = [f"{MARKETPLACE.as_posix()}: cannot read ({e})"]

    for rel, errors in failures.items():
        print(rel)
        for e in errors:
            print(f"  - {e}")
    for e in registry_errors:
        print(e)

    total = len(skill_paths)
    if failures or registry_errors:
        print(f"FAIL: {len(failures)}/{total} skills with problems"
              + (", registry out of sync" if registry_errors else ""))
        return 1
    print(f"OK: {total} skills pass all checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
