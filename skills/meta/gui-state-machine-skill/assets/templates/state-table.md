# State table template

One table, grouped. Web rows are examples; native rows are examples. Replace
them with the target's real states; keep names stable.

This table covers page and window states only. Record completeness (`R_NEW` / `R_PARTIAL` /
`R_COMPLETE` / `R_UNAVAILABLE` / `R_DOWNLOADED`) is a second table; see
`state-model.md` §1b.

| Group | State | Signals | Confidence | Allowed next | Forbidden | Exit / verify |
|---|---|---|---|---|---|---|
| Environment | S_TRANSPORT | page error, no HTTP status, offline, `ERR_NETWORK_CHANGED` | high (offline/error code), medium (notice) | pause, one reload, ask the user | treat as a limit, retry loop | probe normal |
| Environment | S_SLOW | request over timeout, page still loading, no platform notice | medium | wait once, then re-probe | arm a cooldown | page settles |
| Input | S_INPUT_INVALID | resolver failed: malformed URL/id/file | high | ask the user, fix the input | guess an id, bulk-open links | valid target |
| Entry | S_ENTRY | home URL, feed container; no login marker | high | warm up, then search | deep-link loops | search box visible |
| Search | S_SEARCH | search URL, ≥1 unique card | high ≥6, medium 1–5 | open ≤3 cards | pagination, keyword churn | card opens |
| Search | S_EMPTY | search URL, 0 cards + explicit empty text | high | change keyword once | reload same URL | new results or stop |
| Search | S_LOAD_ERROR | search URL, 0 cards, no empty text | medium | re-probe once | switch keyword | cards appear or stop |
| Session | S_LOGIN | login button/modal or `/login` URL | high | hand off | fill credentials | user confirms |
| Session | S_LOGIN_EXPIRED | login marker after a working state | high | hand off, re-probe after user | retry task in place | user confirms |
| Blocking | S_CAPTCHA | captcha iframe/container | high | hand off | script the slider | user confirms |
| Limits | S_PAGE_LIMIT | visible page-level "操作频繁" notice | high | stop 30 min | retry, clear cookies | probe normal |
| Limits | S_SITE_LIMIT | visible site-level "访问频繁" notice | high | stop ≥6h | IP/account changes | probe normal |
| Limits | S_ACCOUNT_PENALTY | visible "账号异常" notice | high | stop ≥7 days | all automation | manual review |
| Limits | S_SOFT_NOTICE | visible "请稍后再试" notice | medium | wait 30–60s; one re-probe | keyword churn | probe normal |
| Read | S_DETAIL | detail container or detail URL | high | read, expand once | pagination by default | content read |
| Write | S_WRITE_FORM | write URL, probe assertions fail | high | fill fields | click submit | ready state |
| Write | S_WRITE_READY | all probe assertions pass | high | preview + confirm + receipt | submit without gate | receipt verified |
| Write | S_PUBLISHED | success URL or manager entry | high | verify in manager | click again | manager entry |
| Process | S_NOT_RUNNING | no window for the target process | high | launch once, wait | click, type | window appears |
| Permission | S_PERMISSION | trust check false | high | hand off, re-grant | retry, guess | trust true |
| Window | S_MINIMIZED | minimized attribute true | high | begin(page) | click, read pixels | visible |
| Session | S_LOCKED | lock/login screen in the app | high | hand off | fill credentials | user confirms |
| Blocking | S_MODAL | dialog/warning in front of the main window | high | read, close only if safe | main-window action | dialog gone |
| External | S_REJECTED | server/broker refusal text | high | record, stop | retry, click again | manual review |
| Unknown | S_UNKNOWN | none of the above | low | screenshot, ask, stop | any write | re-classify |

## Notes

- Delete rows that do not apply. Web rows are examples; native rows are examples.
- Every state needs a forbidden column.
- Precedence wins when two rows match; document one order in `state-model.md`.
- The classifier returns these names; do not mix numbered variants.
