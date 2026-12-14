# Production examples

These are links, not excerpts. Read them for the thinking; do not copy their selectors, state names, thresholds, or code into this skill or another generated skill.

| Example | What it demonstrates | What not to copy |
|---|---|---|
| `douyin-web-state-machine` | DOM probe; incremental archive (snapshot, diff, zero re-downloads); separating platform risk, transport failure, and slow loads; a detail-page probe that can stall and retry | Douyin selectors, rate-limit thresholds, or page copy |
| `qianwen-audioread-web-state` | Upload and long-running job polling; export steps; budgets and batched work; waiting for asynchronous UI state instead of fixed sleeps | Qianwen page structure, export fields, or upload limits |
| `ths-state-machine-intel-mac14` | Native GUI with an empty accessibility tree; screenshots plus OCR/template matching; `begin`/`park` lifecycle; write gate and stable order ID | macOS permission steps, trading parameters, or absolute coordinates |

## Rules

- **Optional.** The links may be absent on another machine; this skill must remain complete without them.
- **Read-only.** Never source, import, symlink, or subprocess-call a production skill from here.
- **No snapshots.** Do not paste code, selectors, state tables, or test fixtures from a production skill into this file. Describe the pattern in one sentence.
- **Independent evolution.** A production skill may change or be deleted without requiring an edit here. If an example stops being representative, remove its row; do not update the production skill to match this index.
- **Truth stays production-side.** For behavior, run the production skill. For review criteria, use `review.md`.

## Choosing an example

- Web DOM, incremental collection, risk states → `douyin-web-state-machine`.
- File upload, long job, export, budget → `qianwen-audioread-web-state`.
- Native window, OCR/template, high-risk write → `ths-state-machine-intel-mac14`.
