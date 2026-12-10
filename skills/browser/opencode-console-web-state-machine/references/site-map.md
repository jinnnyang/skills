# Site map and API shapes (observed 2026-12-08)

## Console routes

All paths below are under `https://opencode.ai`.

| Route | Page | Notes |
|---|---|---|
| `/console` | redirects to `/console/<org>/activity` | `/console/workspace` does the same |
| `/console/<org>/activity` | Activity home | balance card, meters, onboarding, recent logs, audit |
| `/console/<org>/activity/overview?range=mtd` | My usage | cost, requests, tokens, per-model table |
| `/console/<org>/activity/usage?range=mtd` | Usage | workspace-wide usage and leaderboard filters |
| `/console/<org>/activity/logs` | Logs | every inference request, 30-day retention; filters Inference/API/Tools, 7 days |
| `/console/<org>/activity/audit` | Audit | config changes since workspace creation |
| `/console/<org>/go` | Go plan | plan, meters, per-model limits, Manage subscription |
| `/console/<org>/models` | API / model catalog | filters All/Enabled/Free/Reserved + type; per-model actions |
| `/console/<org>/providers` | BYOK | connected providers, Add provider key |
| `/console/<org>/controls` | Controls | reservations, policies, budgets, templates |
| `/console/<org>/mcp` | MCP | connected MCP servers |
| `/console/<org>/slack` | Slack | @OpenCode integration |
| `/console/<org>/settings` | General | name, avatar, leaderboard, web search, member publishing, legal |
| `.../settings/members` | Members | roles, invite |
| `.../settings/service-accounts` | Service accounts | accounts, keys, `Add`, `Review keys` |
| `.../settings/billing` | Billing | credits, auto-recharge, payment methods, invoices |
| `.../settings/security` | Security | SSO, SCIM, max key lifetime |
| `.../settings/privacy` | Privacy | training switches, regions |
| `.../settings/speed-test` | Speed test | browser connectivity test |
| `/console/signup` | sign-up / auth | logged-in sessions are redirected to the workspace |
| `/console/login` | sign-in | SPA shell; logged-in sessions redirect |
| `/console/account` | Account | profile, email, theme, connected workspaces, Personal API keys, delete account; API: `/console/api/account/profile`, `/console/auth/password-status` |

Header anchors: workspace button (`P Personal` / team name), billing drawer button (`Go Plus 11% used` or `Billing`), search (`⌘K`), avatar menu (`T`). The drawer and the `B` key show live meters, credits, auto-recharge and usage without leaving the page.

Account menu items observed: Account settings, Team settings, Theme (System), Changelog, Contact support, Connect a client, Status: Operational, Sign out.

Command palette (`⌘K`) entries: Workspaces (Personal · Current), Pages (Activity, My usage, Usage, Leaderboard, Logs, Audit, Go, API, BYOK, Controls, Add policy, Add reservation, MCP, Connect MCP server, Slack), Account (Personal API keys), Providers, OpenCode, Help (Contact support).

## Console API used by the console itself

Cookie-authenticated browser session. Workspace calls require `x-org-id: <org>`. JSON, same origin.

| Endpoint | Returns |
|---|---|
| `GET /console/auth/session` | `{expiresAt, user:{id,email,name,avatarUrl}}` |
| `GET /console/api/orgs` | `[{id,name,avatarUrl,blocked}]` |
| `GET /console/api/orgs/current` | `{userId, org:{id,name,privacy,...}, role, plan, isTeam, hasGoSubscription, singleMember, configured:{...}}` |
| `GET /console/api/go/status` | `{product, renewalProduct, termEndsAt, cancelAtPeriodEnd, useBalance, resumability, access:{startsAt,endsAt,meters:{fiveHour,week,month:{limitMicroCents,usedMicroCents,resetsAt}}}}` |
| `GET /console/api/activity/go` | `{startsAt, daily:[{date,totalCostMicroCents,totalTokens,totalRequests}], models:[{provider,model,totalRequests}]}` |
| `GET /console/api/billing/status` | `{billingMode, mode, balanceMicroCents, availableMicroCents, canPurchaseCredits, canEnableAutoRecharge}` |
| `GET /console/api/billing/drawer/status` | same billing block + `autoRecharge`, `funded`, `overdue`, `budgets`, `admins` |
| `GET /console/api/billing/auto-recharge` | `{enabled, thresholdDollars, rechargeAmountDollars, pending, failureReason}` |
| `GET /console/api/billing/ledger` | credit movements |
| `GET /console/api/billing/invoices` | usage/invoiced invoices |
| `GET /console/api/billing/credit-invoices` | subscription/credit payment attempts |
| `GET /console/api/billing/payment-attempts` | `[{id,attemptType,status,failureReason,amountMicroCents,paymentMethodKind}]`; statuses seen: `succeeded` |
| `GET /console/api/billing/payment-methods` | `[{id,gateway,kind,brand,last4,isDefault,supportsSubscription,...}]` |
| `GET /console/api/service-accounts?page=1&pageSize=100` | `{items:[{account:{id,name,ipAllowlist},keys:[{name,permissions,scopes,tokenHint,status,expiresAt,lastUsedAt}]}]}` |
| `GET /console/api/members?page=1&pageSize=100` | `{items:[{userId,email,role,spentMicroCents}]}` |
| `GET /console/api/request-logs?limit=5&category=inference` | request rows: statusCode, errorCode, model, cost, limitRpm, TTFT, tokens |
| `GET /console/api/activity/audit` | config change rows |

Money unit: **micro-cents**, `1 USD = 100_000_000`. `$48.00` = `4800000000`.

Errors are JSON `{_tag, message, code}`; missing org gives `400 {"_tag":"OrgRequired","code":"org_required"}`. Session 401/403 is plain auth failure.

Request log row (trimmed): `requestID, startedAt, durationMs, outcome, category, protocol, product, path, model, provider, statusCode, errorCode, errorMessage, limitScope, limitRpm, timeToFirstTokenMs, inputTokens, outputTokens, cacheReadTokens, cost`.

Personal keys: no JSON endpoint was found; read `/console/account` when the question is about personal (non-service) keys.

## Public docs

- `/docs/console` — intro and workspace plans
- `/docs/console/go` — Go/Go Plus/Go Teams, limits, fair use
- `/docs/console/models` — model catalog and pricing
- `/docs/console/providers` — BYOK
- `/docs/console/websearch` — hosted search, $0.01 per successful search
- `/docs/console/workspaces`, `members`, `sso`, `scim`, `budgets`, `billing`
- `/docs/console/api`, `api/models`, `api/inference`, `api/batches`, `api/providers`, `api/usage-export`

Key facts from docs: full key shown once; expiration Never/1d/7d/30d/custom (1–365); permissions All/Restricted/Read only (`restricted` keys carry explicit scopes such as `models:read`,`models:request`); credits fee 4.6% + $0.31; paid requests fail 402 at zero balance; budget exhaustion is 429; balances never go negative.
