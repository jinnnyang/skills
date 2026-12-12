# GitHub web pages for automation

Use these URLs only when an API/CLI path is unavailable. Prefer semantic selectors (`aria-label`, `placeholder`, role) over CSS classes and dynamic IDs.

| Page | URL | Notes |
|---|---|---|
| Dashboard | `/dashboard` | Read-only; top repos, feed |
| Repository | `/{owner}/{repo}` | Code, README, releases, packages |
| Issues | `/{owner}/{repo}/issues` | Filter sidebar: author, label, project, milestone, assignee, type |
| New issue | `/{owner}/{repo}/issues/new` | No `<form>`; title `input[aria-label="Add a title"]`, body `textarea[aria-label="Markdown value"]`; button text `Create` |
| Issue detail | `/{owner}/{repo}/issues/{n}` | Comment, close, edit title, labels, assignee, type, project, milestone |
| Pulls | `/{owner}/{repo}/pulls` | Filter: author, label, project, milestone, review, assignee |
| New PR | `/{owner}/{repo}/compare/{base}...{head}` | Cross-fork: `/{upstream}/compare/{base}...{owner}:{repo}:{head}` |
| PR detail | `/{owner}/{repo}/pull/{n}` | Review, comment, merge, revert, reviewers, assignees |
| Actions | `/{owner}/{repo}/actions` | Workflow runs, logs, artifacts |
| Projects | `/{owner}/{repo}/projects` | Projects V2; often empty |
| Wiki | `/{owner}/{repo}/wiki` | Git-backed; first page may be a placeholder |
| Discussions | `/{owner}/{repo}/discussions` | 404 if disabled |
| Releases | `/{owner}/{repo}/releases` | New release: tag, target, title, notes, assets |
| Settings | `/{owner}/{repo}/settings` | Admin-only; write collaborators see “You don't have access to repository options” |
| Settings access | `/{owner}/{repo}/settings/access` | Sudo “Confirm access” |
| Actions secrets | `/{owner}/{repo}/settings/secrets/actions` | May be available to write collaborators |
| Notifications | `/notifications` | Read/mark done; settings separate |
| New repo | `/new` | Name, description, visibility, README, gitignore, license |
| Profile settings | `/settings/profile` | Name, bio, company, social links, avatar |
| Emails | `/settings/emails` | API with `user` scope |
| Keys | `/settings/keys` | SSH/GPG; API with admin scopes |
| Security | `/settings/security` | 2FA, passkey, password; UI-only |
| Sessions | `/settings/sessions` | UI-only |
| Security log | `/settings/security-log` | UI-only |
| Notifications settings | `/settings/notifications` | UI-only |
| Billing | `/settings/billing` | UI-only for users |
| Apps | `/settings/apps` | GitHub App creation UI |
| Tokens | `/settings/tokens` | PAT creation UI |
| Device flow | `/login/device` | Continue as account; 8 code boxes; authorize button disabled until focused/in viewport |
| Sudo | `/sessions/sudo` | Requires password/passkey; hand off |

## OAuth device-flow authorize button

The `Authorize ...` button has `disabled` until all are true:

- `document.hasFocus()`
- `document.visibilityState === "visible"`
- window at least 320×300
- button in viewport
- a short focus delay passed

Recipe:

```js
await page.cdp("Page.bringToFront");
await page.evaluate(() => {
  const b = document.querySelector('button[name="authorize"][value="1"]');
  b.scrollIntoView({ block: "center" });
  window.focus();
});
await page.waitForTimeout(1000);
await page.click('button[name="authorize"][value="1"]');
```

If the next page is `Confirm access`, stop and hand off.

## Dynamic IDs

React inputs use IDs like `_R_at6m5_` that change every render. Never persist them. Use:

- `input[aria-label="Add a title"]`
- `textarea[aria-label="Markdown value"]`
- `input[placeholder="Title"]`
- `loc=role:button[name="Create"]`

## Cookie banner

If a consent banner covers the page, click `Manage cookies` and reject non-essential cookies, or dismiss it before acting.
