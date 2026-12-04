---
description: Browser automation skills — ego-browser (human/agent shared ego-lite browser), chrome-cdp, and playwright-cli.
---

# browser

| Skill | Source | Note |
| --- | --- | --- |
| `ego-browser` | [citrolabs/ego-lite](https://github.com/citrolabs/ego-lite) (MIT, v2.2.1, vendored 2026-12-04) | **本地副本**，不随 ego lite 应用 `upgrade` 自动更新；升级应用后需重新同步（见下方步骤） |
| `chrome-cdp` | 自维护 | — |
| `playwright-cli` | 自维护 | — |

## ego-browser 升级同步步骤

`~/.agents/skills/ego-browser` 是 ego lite 应用管理的软链（指向 `~/.local/share/ego/ego-skills`），应用升级后版本会变，但本仓库是实体副本，需手动同步：

```bash
cd skills/browser
rm ego-browser
cp -RL ~/.local/share/ego/ego-skills ego-browser
# 在 ego-browser/VENDORED.md 中更新版本号与日期
cd ../.. && python3 scripts/gen_marketplace.py
git add -A && git commit -m "chore(browser): sync ego-browser skill to <new version>"
```

检查当前安装版本：`ego-browser --version`
