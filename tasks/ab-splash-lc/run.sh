#!/bin/bash
# A/B: qwen4-35b-a3b-splash (:8301, RadixArk drafter, int8 KV)
#   vs qwen4-35b-a3b-splash-lc (:8302, incoai long-context drafter, bf16 KV)
# Usage: bash ~/dev/vortex/tasks/ab-splash-lc/run.sh   (Vortex must be running on :9000)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DRAFT="$HOME/.lmstudio/models/incoai/Qwen4-35B-A3B-DFlash2"

if [ ! -f "$DRAFT/config.json" ]; then
  echo "== Downloading incoai/Qwen4-35B-A3B-DFlash2 (~0.8 GB)"
  hf download incoai/Qwen4-35B-A3B-DFlash2 --local-dir "$DRAFT"
fi

echo "== Checking Splash flags"
HELP="$(/opt/homebrew/bin/splash serve --help 2>&1 || true)"
for f in --kv-format --cached-states --draft-model; do
  if echo "$HELP" | grep -q -- "$f"; then echo "  ok  $f"; else echo "  MISSING $f  (entry on :8302 will fail to load; tell Claude)"; fi
done

/usr/bin/python3 "$HERE/ab_test.py" "$@"
