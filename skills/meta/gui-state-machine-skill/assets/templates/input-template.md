# Input template

Accepted inputs, the resolver, and its failure states. Keep this table in one
place; when the skill stores records, `data/schema.md` uses the same field names.

| Input | Example | Resolved to | Failure state |
|---|---|---|---|
| full URL | | | S_INPUT_INVALID |
| short / share link | | | S_INPUT_INVALID |
| bare id | | | S_INPUT_INVALID |
| list file | | rows of the record schema | S_INPUT_INVALID |

Resolver: ___ (one function, one file). Resolve before probing; a failed resolve
is a state. Never bulk-open links to resolve a list.

Output record (must match `data/schema.md` when the skill stores records):

| Field | Type | Source | Required |
|---|---|---|---|
| id | string | | yes |
| url | string | | |
| fetched_at | ISO time | | yes |
| provenance | `api` / `page_dom` / `manual` | | yes |
| completeness | `R_NEW` / `R_PARTIAL` / `R_COMPLETE` / `R_UNAVAILABLE` / `R_DOWNLOADED` | check | yes |
