#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VIDEO_ID="${1:-7656072534882065875}"

ego-browser nodejs <<EOF
const { runSmoke } = await import("file://$SKILL_DIR/scripts/smoke_live.js");
const task = await taskSpace("douyin smoke");
const page = (await task.pages())[0];
const r = await runSmoke(page, { videoId: "$VIDEO_ID" });
console.log(JSON.stringify(r, null, 2));
if (!r.ok) process.exit(1);
EOF
