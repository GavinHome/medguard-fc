#!/bin/zsh
# Wait for .env to change, then run the StepFun v2 judge batch.
set -euo pipefail
cd "$(dirname "$0")/.."
ENV_FILE=".env"

before="$(stat -f '%m' "$ENV_FILE")"
echo "Waiting for .env update (current mtime: $before)..."
while true; do
  sleep 5
  after="$(stat -f '%m' "$ENV_FILE")"
  if [ "$after" != "$before" ]; then
    echo ".env updated; starting StepFun preflight and v2 judge batch."
    exec ./scripts/run_v2_judge_batch.sh
  fi
done
