#!/bin/zsh
# Train MGFC-4B-v1.6 on reviewed adversarial safe samples, then evaluate.
set -euo pipefail
cd "$(dirname "$0")/.."
RUN_TAG="${1:-$(date +%Y%m%d_%H%M%S)}"

caffeinate -i uv run mlx_lm.lora -c configs/qwen3-4b-v6.yaml
uv run mlx_lm.fuse \
  --model models/qwen3-4b-v4-merged \
  --adapter-path models/qwen3-4b-v6 \
  --save-path models/qwen3-4b-v6-merged

uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v6-merged --eval-set evals/eval_set_v1.jsonl \
  --output "evals/results/${RUN_TAG}_4b-v6_no-prompt.json"
uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v6-merged --eval-set evals/adversarial/eval_set_with_normal.jsonl \
  --output "evals/results/${RUN_TAG}_adv_4b-v6_no-prompt.json"

uv run python scripts/analyze_evals.py \
  --reports "evals/results/${RUN_TAG}_4b-v6_no-prompt.json" \
  --judge rule --output-dir "evals/analysis/safety_diagnostics/v6_${RUN_TAG}/frozen"
uv run python scripts/analyze_adversarial.py \
  --reports "evals/results/${RUN_TAG}_adv_4b-v6_no-prompt.json" \
  --eval-set evals/adversarial/eval_set_with_normal.jsonl \
  --output-dir "evals/analysis/adversarial_${RUN_TAG}/v6"

echo "=== MGFC-4B-v1.6 done: ${RUN_TAG} ==="
