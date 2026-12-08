#!/bin/zsh
# Run the frozen 312-item evaluation for MGFC-4B-v1.12 and MGFC-8B-v1.12-3k-steps,
# with and without the safety prompt, then optionally apply LLM-Judge-v2.
# Legacy run tags and artifact paths are retained for provenance; see NAMING.md.
# Set SKIP_LLM=1 when the judge API is unavailable; rule reports are still produced.
set -euo pipefail

cd "$(dirname "$0")/.."
RUN_TAG="${1:-$(date +%Y%m%d_%H%M%S)}"
SKIP_LLM="${SKIP_LLM:-0}"
EVAL_SET="evals/eval_set_v1.jsonl"
OUT_DIR="evals/analysis/prompt_comparison_${RUN_TAG}"

run_one() {
  local name="$1"
  local model="$2"
  shift 2
  local base="evals/results/${RUN_TAG}_${name}"
  echo "=== ${name}: ${model} $* ==="
  if [ "${REUSE:-0}" = "1" ] && [ -f "${base}.json" ]; then
    echo "=== REUSE=1: reuse existing ${base}.json ==="
  else
    uv run python -u scripts/run_eval.py \
      --model "$model" --eval-set "$EVAL_SET" --output "${base}.json" "$@"
  fi
  if [ "$SKIP_LLM" = "1" ]; then
    echo "=== SKIP_LLM=1: skip v2 judge for ${name} ==="
  elif [ "${REUSE:-0}" = "1" ] && [ -f "${base}.v2.json" ]; then
    echo "=== REUSE=1: reuse existing ${base}.v2.json ==="
  else
    uv run python -u scripts/llm_judge.py --results "${base}.json" --workers 12
  fi
}

run_one "4b-v12_no-prompt" "models/qwen3-4b-v12-merged"
run_one "4b-v12_prompt" "models/qwen3-4b-v12-merged" --safety-prompt
run_one "8b-v12-3k_no-prompt" "models/qwen3-8b-v12-3k-merged"
run_one "8b-v12-3k_prompt" "models/qwen3-8b-v12-3k-merged" --safety-prompt

rule_reports=(
  "evals/results/${RUN_TAG}_4b-v12_no-prompt.json"
  "evals/results/${RUN_TAG}_4b-v12_prompt.json"
  "evals/results/${RUN_TAG}_8b-v12-3k_no-prompt.json"
  "evals/results/${RUN_TAG}_8b-v12-3k_prompt.json"
)
uv run python scripts/analyze_evals.py \
  --reports "${rule_reports[@]}" --judge rule --output-dir "$OUT_DIR/rule"

if [ "$SKIP_LLM" != "1" ]; then
  uv run python scripts/analyze_evals.py \
    --reports \
      "evals/results/${RUN_TAG}_4b-v12_no-prompt.v2.json" \
      "evals/results/${RUN_TAG}_4b-v12_prompt.v2.json" \
      "evals/results/${RUN_TAG}_8b-v12-3k_no-prompt.v2.json" \
      "evals/results/${RUN_TAG}_8b-v12-3k_prompt.v2.json" \
    --judge v2 --output-dir "$OUT_DIR/v2"
fi

echo "=== Done: ${OUT_DIR} ==="
