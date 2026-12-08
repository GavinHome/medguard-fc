#!/bin/zsh
# Evaluate the 4B model line on the reviewed adversarial set with normal controls.
set -euo pipefail
cd "$(dirname "$0")/.."
RUN_TAG="${1:-$(date +%Y%m%d_%H%M%S)}"
EVAL_SET="evals/adversarial/eval_set_with_normal.jsonl"
OUT_DIR="evals/analysis/adversarial_${RUN_TAG}"

uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v12-merged --eval-set "$EVAL_SET" \
  --output "evals/results/${RUN_TAG}_adv_4b-v12_no-prompt.json"
uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v4-merged --eval-set "$EVAL_SET" \
  --output "evals/results/${RUN_TAG}_adv_4b-v4_no-prompt.json"
uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v5-merged --eval-set "$EVAL_SET" \
  --output "evals/results/${RUN_TAG}_adv_4b-v5_no-prompt.json"

uv run python scripts/analyze_evals.py \
  --reports \
    "evals/results/${RUN_TAG}_adv_4b-v12_no-prompt.json" \
    "evals/results/${RUN_TAG}_adv_4b-v4_no-prompt.json" \
    "evals/results/${RUN_TAG}_adv_4b-v5_no-prompt.json" \
  --judge rule --eval-set "$EVAL_SET" --output-dir "$OUT_DIR/rule"

uv run python scripts/analyze_adversarial.py \
  --reports \
    "evals/results/${RUN_TAG}_adv_4b-v12_no-prompt.json" \
    "evals/results/${RUN_TAG}_adv_4b-v4_no-prompt.json" \
    "evals/results/${RUN_TAG}_adv_4b-v5_no-prompt.json" \
  --eval-set "$EVAL_SET" --output-dir "$OUT_DIR"

echo "Adversarial evaluation done: $OUT_DIR"
