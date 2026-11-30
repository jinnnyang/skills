#!/usr/bin/env python3
"""Check every skill under skills/ for structure, README provenance and
trigger docs, and check the marketplace registry is in sync.

Usage: python scripts/check_skills.py [--root PATH]
Exit 0 when all checks pass, 1 otherwise.
"""

import argparse
import re
import subprocess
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

# --- Runtime packaging rules (docs/skill-runtime-packaging.md) ---
# Native binaries / packaged bodies that must not live inside a skill dir.
BINARY_BODY_EXTS = {
    ".exe", ".dll", ".so", ".dylib", ".pyd", ".node", ".whl", ".jar", ".bin",
}
# A C-tier bundled CLI/library must declare its runtime deps in one of these.
DEP_MANIFEST_NAMES = {"requirements.txt", "pyproject.toml", "package.json"}
LARGE_FILE_BYTES = 5 * 1024 * 1024
# Skill subdirs exempt from the large-file warning (images, sample models).
LARGE_EXEMPT_DIRS = {"assets", "examples"}
RUNTIME_DIR = "runtime"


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


def tracked_files(root: Path) -> list[str] | None:
    """Repo-relative posix paths tracked by git. None when git is unavailable
    (packaging checks that rely on tracked files are then skipped)."""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"],
            check=True, capture_output=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return [p.decode("utf-8").replace("\\", "/")
            for p in out.stdout.split(b"\0") if p]


def _under(rel: str, prefix: str) -> bool:
    return rel == prefix or rel.startswith(prefix + "/")


def check_packaging(root: Path, rel: str, tracked: list[str] | None) -> tuple[list[str], list[str]]:
    """Tier rules for one skill. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    if tracked is None:
        return errors, warnings

    own = [p for p in tracked if _under(p, rel)]
    if not own:
        return errors, warnings

    def _rel_parent(p: str) -> str:
        parent = Path(p).parent.as_posix()
        if parent == rel:
            return ""
        return parent[len(rel) + 1:] if parent.startswith(rel + "/") else parent

    rel_dirs = {_rel_parent(p) for p in own}

    # Rule 1: no native binaries / packaged bodies inside the skill dir.
    for p in own:
        if Path(p).suffix.lower() in BINARY_BODY_EXTS:
            errors.append(f"packaging: bundled native body '{Path(p).name}' "
                          f"belongs in runtime/ or external install, not the skill dir")

    # Rule 2: C-tier bundled CLI/library (root-level bin/ or lib/) must declare deps.
    # Nested lib/ under examples/ references/ assets/ is sample code, not a bundled package.
    def _top_dir(dir_path: str) -> str:
        return dir_path.split("/", 1)[0] if dir_path else ""

    has_bin_or_lib = any(_top_dir(d) in {"bin", "lib"} for d in rel_dirs)
    if has_bin_or_lib:
        dep_files = {Path(p).name for p in own
                     if Path(p).parent.as_posix() == rel}
        if not (DEP_MANIFEST_NAMES & dep_files):
            errors.append("packaging: bundled CLI/library (bin/ or lib/) missing "
                          "dependency manifest (requirements.txt / pyproject.toml / package.json)")

    # Rule 4: large tracked file warning (assets/ and examples/ exempt).
    rel_parts = rel.split("/")
    for p in own:
        parts = set(p.split("/")[len(rel_parts):-1])
        if parts & LARGE_EXEMPT_DIRS:
            continue
        try:
            size = (root / p).stat().st_size
        except OSError:
            continue
        if size > LARGE_FILE_BYTES:
            warnings.append(f"packaging: large file '{Path(p).name}' "
                            f"({size // 1024} KB); document its size source in README")
    return errors, warnings


def check_runtime(root: Path, tracked: list[str] | None) -> list[str]:
    """Every runtime/<tool>/ dir must carry a MANIFEST.md."""
    errors: list[str] = []
    if tracked is None:
        return errors
    runtime_prefix = RUNTIME_DIR + "/"
    tools: dict[str, set[str]] = {}
    for p in tracked:
        if not p.startswith(runtime_prefix):
            continue
        rest = p[len(runtime_prefix):]
        if "/" in rest:
            tools.setdefault(rest.split("/", 1)[0], set()).add(p)
    for tool, files in tools.items():
        if not any(Path(p).name == "MANIFEST.md" for p in files):
            errors.append(f"{RUNTIME_DIR}/{tool}: missing MANIFEST.md")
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

    tracked = tracked_files(root)
    failures: dict[str, list[str]] = {}
    warnings: dict[str, list[str]] = {}
    for rel in skill_paths:
        skill_dir = root / rel
        try:
            errors = check_skill_md(skill_dir) + check_readme(skill_dir)
            pkg_errors, pkg_warnings = check_packaging(root, rel, tracked)
            errors += pkg_errors
            if pkg_warnings:
                warnings[rel] = pkg_warnings
        except (OSError, UnicodeDecodeError) as e:
            errors = [f"cannot read file: {e}"]
        if errors:
            failures[rel] = errors
    try:
        registry_errors = check_registry(root, skill_paths)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        registry_errors = [f"{MARKETPLACE.as_posix()}: cannot read ({e})"]
    runtime_errors = check_runtime(root, tracked)

    for rel, errors in failures.items():
        print(rel)
        for e in errors:
            print(f"  - {e}")
    for rel, items in warnings.items():
        print(rel)
        for w in items:
            print(f"  ! {w}")
    for e in registry_errors:
        print(e)
    for e in runtime_errors:
        print(e)

    total = len(skill_paths)
    if failures or registry_errors or runtime_errors:
        print(f"FAIL: {len(failures)}/{total} skills with problems"
              + (", registry out of sync" if registry_errors else "")
              + (", runtime packaging" if runtime_errors else ""))
        return 1
    print(f"OK: {total} skills pass all checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
