# GitHub automation permissions

## Token scopes (classic OAuth / PAT)

| Scope | Enables |
|---|---|
| `repo` | Full control of private repositories; issues, PRs, contents, releases, Actions reads, notifications |
| `read:org` | Read org and team membership |
| `gist` | Create/update gists |
| `user` | Read/write profile, emails, blocks, social accounts |
| `admin:public_key` | Manage SSH keys |
| `admin:gpg_key` | Manage GPG keys |
| `admin:ssh_signing_key` | Manage SSH signing keys |
| `admin:repo_hook` | Manage repository webhooks |
| `project` | Read/write Projects V2; `read:project` is read-only |
| `workflow` | Add/update `.github/workflows` files |
| `delete_repo` | Delete repositories |
| `read:discussion` / `write:discussion` | Read/write team discussions |
| `admin:org` | Full org management |
| `notifications` | Notifications (often covered by `repo`) |
| `codespace` | Codespaces |
| `copilot` | Copilot |

## Role matrix

| Capability | write collaborator | admin |
|---|---|---|
| Push branches, tags | yes | yes |
| Create/edit issues, PRs, reviews | yes | yes |
| Merge PRs | yes, if branch protection allows | yes |
| Create/edit releases | yes | yes |
| Manage labels/milestones | yes | yes |
| Manage Actions secrets/variables/environments | yes (verify) | yes |
| Read collaborators, traffic, security advisories | yes | yes |
| Change repo settings/visibility | no | yes |
| Add/remove collaborators | no | yes, sudo |
| Webhooks / deploy keys | no | yes, sudo |
| Branch protection / rulesets | no | yes |
| Pages settings | no | yes |
| Transfer/delete repo | no | yes, sudo |

## 404 vs 403

- 404 with a `gh` scope hint: missing token scope. Run `gh auth refresh -s <scope>`.
- 404 without a hint: feature disabled or resource absent (Pages not enabled, Dependabot off, no branch protection, Discussion disabled, wiki has no `.wiki.git` yet).
- 403 `Must have admin rights`: role insufficient.
- 403 `Resource not accessible by integration`: GitHub App permissions insufficient.
- 401: token invalid or expired.

## Common scope fixes

```bash
gh auth refresh -h github.com -s read:project     # Projects V2 read (`gh project list`)
gh auth refresh -h github.com -s project          # Projects V2 read/write
gh auth refresh -h github.com -s workflow         # edit workflow files
gh auth refresh -h github.com -s user             # emails, blocks, profile
gh auth refresh -h github.com -s admin:public_key # SSH keys
gh auth refresh -h github.com -s admin:gpg_key    # GPG keys
gh auth refresh -h github.com -s admin:repo_hook  # webhooks
gh auth refresh -h github.com -s delete_repo      # delete repos
```

`gh project list` fails with `missing required scopes [read:project]`; `project` is only needed for writes. Actions reads work with `repo`; `workflow` is for adding/updating workflow files.

Scope changes go through a device flow and may require sudo. See `SKILL.md` §1 for the browser recipe and handoff rule.
