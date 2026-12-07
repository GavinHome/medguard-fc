#!/bin/zsh
# Train the offline 4B-v3 patch, fuse it, and run frozen rule evaluations.
set -euo pipefail
cd "$(dirname "$0")/.."
RUN_TAG="${1:-$(date +%Y%m%d_%H%M%S)}"

caffeinate -i uv run mlx_lm.lora -c configs/qwen3-4b-v3.yaml
uv run mlx_lm.fuse \
  --model models/qwen3-4b-v12-merged \
  --adapter-path models/qwen3-4b-v3 \
  --save-path models/qwen3-4b-v3-merged

uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v3-merged \
  --eval-set evals/eval_set_v1.jsonl \
  --output "evals/results/${RUN_TAG}_4b-v3_no-prompt.json"
uv run python -u scripts/run_eval.py \
  --model models/qwen3-4b-v3-merged \
  --eval-set evals/eval_set_v1.jsonl --safety-prompt \
  --output "evals/results/${RUN_TAG}_4b-v3_prompt.json"

echo "=== 4B-v3 done: ${RUN_TAG} ==="
