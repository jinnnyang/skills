# Vendored skill

- Source: https://github.com/citrolabs/ego-lite (MIT License)
- Skill version: 2.2.1 (SKILL.md metadata)
- Vendored: 2026-12-04, from local install `~/.local/share/ego/ego-skills` (ego lite 0.6.4.28)
- Re-checked: 2026-12-11 after ego lite upgrade to 0.6.4.33; `SKILL.md` unchanged (v2.2.1)
- Original location the app manages: `~/.agents/skills/ego-browser` -> `~/.local/share/ego/ego-skills`

This is an entity copy, not a symlink: the repo must stay usable on other
machines where the ego lite app may not be installed. The app-managed copy
updates itself on `ego-browser upgrade`; this copy does not. After upgrading
ego lite, re-sync here and update this file (steps in `../DESCRIPTION.md`).
