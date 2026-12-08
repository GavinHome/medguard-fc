#!/bin/zsh
# Train the offline MGFC-4B-v1.3 patch, fuse it, and run frozen rule evaluations.
# Legacy artifact paths and result tags are retained for provenance; see NAMING.md.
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

echo "=== MGFC-4B-v1.3 done: ${RUN_TAG} ==="
