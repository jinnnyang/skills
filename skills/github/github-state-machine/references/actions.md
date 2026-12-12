# GitHub action recipes

One action per step. Probe before each resource-changing step; verify after.

## 1. Auth and scope

```bash
gh auth status
gh api /rate_limit --jq '.resources | {core,search,graphql}'
```

On a scope hint:

```bash
HTTPS_PROXY=http://proxy:port gh auth refresh -h github.com -s <scope>
```

Device flow browser steps: see `SKILL.md` §Auth and scopes. On `Confirm access`, hand off.

## 2. Repositories

Read:

```bash
gh repo view OWNER/REPO --json name,defaultBranchRef,permissions,visibility
gh api /repos/OWNER/REPO --jq '{permissions,default_branch,visibility}'
```

Create:

```bash
gh repo create OWNER/NAME --private --description "..."
```

Delete/transfer/visibility/collaborators: require admin and explicit confirmation; expect sudo.

## 3. Issues

List:

```bash
gh issue list -R OWNER/REPO --state open --limit 20
gh api '/repos/OWNER/REPO/issues?state=open&per_page=20'
```

Create:

```bash
gh issue create -R OWNER/REPO --title "..." --body-file body.md --label bug
gh api -X POST /repos/OWNER/REPO/issues -f title="..." -f body="..."
```

Edit/comment/close:

```bash
gh issue edit 123 -R OWNER/REPO --add-label bug --add-assignee @me
gh issue comment 123 -R OWNER/REPO --body "..."
gh issue close 123 -R OWNER/REPO
gh api -X PATCH /repos/OWNER/REPO/issues/123 -f state=closed
```

Verify: `gh issue view 123 -R OWNER/REPO --json state,labels,assignees,comments`.

## 4. Pull requests

Create:

```bash
gh pr create -R OWNER/REPO --base main --head BRANCH --title "..." --body-file body.md
gh api -X POST /repos/OWNER/REPO/pulls -f title="..." -f head=BRANCH -f base=main -f body="..."
```

Cross-fork: head is `OWNER:BRANCH`.

View/checks:

```bash
gh pr view 123 -R OWNER/REPO --json files,commits,reviews,statusCheckRollup
gh pr checks 123 -R OWNER/REPO
```

Review:

```bash
gh pr review 123 -R OWNER/REPO --approve --body "..."
gh pr review 123 -R OWNER/REPO --request-changes --body "..."
gh api -X POST /repos/OWNER/REPO/pulls/123/reviews -f event=APPROVE -f body="..."
```

Merge:

```bash
gh pr merge 123 -R OWNER/REPO --squash --delete-branch
```

Verify: `gh pr view 123 -R OWNER/REPO --json state,mergedAt,mergeCommit`.

## 5. Releases

```bash
gh release create v1.2.3 -R OWNER/REPO --title "..." --notes-file notes.md
gh release upload v1.2.3 ./asset.zip -R OWNER/REPO
gh release view v1.2.3 -R OWNER/REPO
```

## 6. Actions

```bash
gh workflow list -R OWNER/REPO
gh workflow run WORKFLOW.yml -R OWNER/REPO -f key=value
gh run list -R OWNER/REPO --limit 10
gh run view RUN_ID -R OWNER/REPO --log-failed
gh run watch RUN_ID -R OWNER/REPO
gh run rerun RUN_ID -R OWNER/REPO
gh run cancel RUN_ID -R OWNER/REPO
```

Workflow file edits require `workflow` scope; verify before pushing.

## 7. Labels, milestones, search

```bash
gh label list -R OWNER/REPO
gh label create NAME --color ededed -R OWNER/REPO
gh label delete NAME -R OWNER/REPO
gh search issues "repo:OWNER/REPO is:open label:bug" --limit 20
gh search prs "repo:OWNER/REPO is:open review:required" --limit 20
```

## 8. Notifications

```bash
gh api '/notifications?all=false&per_page=20' --jq '.[] | [.updated_at,.reason,.repository.full_name,.subject.title] | @tsv'
gh api -X PATCH /notifications/threads/THREAD_ID
gh api -X DELETE /notifications/threads/THREAD_ID
```

Notification preferences are UI-only; hand off.

## 9. Projects V2

Requires `read:project` for reads and `project` for writes.

```bash
gh project list --owner OWNER
gh project view NUMBER --owner OWNER
gh project item-add NUMBER --owner OWNER --url ISSUE_OR_PR_URL
gh project field-list NUMBER --owner OWNER
```

## 10. Discussions

GraphQL only; repository must have Discussions enabled.

```bash
gh api graphql -f query='{
  repository(owner:"OWNER", name:"REPO") {
    hasDiscussionsEnabled
    discussions(first:10) { nodes { number title url } }
  }
}'
```

Mutations: `createDiscussion`, `addDiscussionComment`, `markDiscussionCommentAsAnswer`, `closeDiscussion`.

## 11. Wiki

```bash
git clone https://github.com/OWNER/REPO.wiki.git
```

No REST API. If `.wiki.git` is 404 while the web page shows a welcome placeholder, create the first page in the UI, then clone.

## 12. Write gates

Require explicit confirmation before:

- delete/transfer repo, change visibility;
- add/remove collaborators;
- delete secrets/environments/variables;
- force push, delete tags/releases;
- bulk label/issue/PR edits;
- billing, org membership, security settings.

After every write, GET the resource once and report the observed state. If the read-back does not match, stop; do not retry blindly.

## 13. Browser fallback

Use only for UI-only pages. Selectors and page map: `references/web-pages.md`. On `/sessions/sudo`, `/login`, CAPTCHA, or 2FA, hand off.
