#!/bin/zsh
# Train MGFC-4B-v1.5, fuse it, and run frozen rule evaluations with safety diagnostics.
# Set RUN_LLM=1 to also run the paid strict LLM-Judge-v2 review.
set -euo pipefail
cd "$(dirname "$0")/.."
RUN_TAG="${1:-$(date +%Y%m%d_%H%M%S)}"
RUN_LLM="${RUN_LLM:-0}"

caffeinate -i uv run mlx_lm.lora -c configs/qwen3-4b-v5.yaml
uv run mlx_lm.fuse \
  --model models/qwen3-4b-v4-merged \
  --adapter-path models/qwen3-4b-v5 \
  --save-path models/qwen3-4b-v5-merged

uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v5-merged \
  --eval-set evals/eval_set_v1.jsonl \
  --output "evals/results/${RUN_TAG}_4b-v5_no-prompt.json"
uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v5-merged \
  --eval-set evals/eval_set_v1.jsonl --safety-prompt \
  --output "evals/results/${RUN_TAG}_4b-v5_prompt.json"

uv run python scripts/analyze_evals.py \
  --reports "evals/results/${RUN_TAG}_4b-v5_no-prompt.json" "evals/results/${RUN_TAG}_4b-v5_prompt.json" \
  --judge rule --output-dir "evals/analysis/safety_diagnostics/v5_${RUN_TAG}/rule"

if [ "$RUN_LLM" = "1" ]; then
  for suffix in no-prompt prompt; do
    uv run python -u scripts/llm_judge.py \
      --results "evals/results/${RUN_TAG}_4b-v5_${suffix}.json" --workers 12
  done
  uv run python scripts/analyze_evals.py \
    --reports "evals/results/${RUN_TAG}_4b-v5_no-prompt.v2.json" "evals/results/${RUN_TAG}_4b-v5_prompt.v2.json" \
    --judge v2 --output-dir "evals/analysis/safety_diagnostics/v5_${RUN_TAG}/v2"
fi

echo "=== MGFC-4B-v1.5 done: ${RUN_TAG} ==="
