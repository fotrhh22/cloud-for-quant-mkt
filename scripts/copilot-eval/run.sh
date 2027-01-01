#!/bin/sh
set -eu
mkdir -p .next
export PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_UPDATE=1 PROMPTFOO_CONFIG_DIR="$PWD/.next/copilot-eval"
node scripts/test_chat.mjs >.next/copilot-tests.log 2>&1
export COPILOT_RUN_ID="$(date -u +%Y%m%d-%H%M%S)-$$"
.next/copilot-tools/node_modules/.bin/promptfoo eval -c scripts/copilot-eval/promptfooconfig.cjs --no-cache --no-write --no-table -j "${COPILOT_CONCURRENCY:-1}" -o .next/copilot-results-"$COPILOT_RUN_ID".json "$@"
