#!/bin/zsh
# Fuse and evaluate one saved MGFC-4B-v1.4 checkpoint with safety diagnostics.
# Usage: ./scripts/eval_v4_checkpoint.sh <step> <run-tag> [--safety-prompt]
set -euo pipefail
cd "$(dirname "$0")/.."
STEP="${1:?checkpoint step required}"
TAG="${2:?run tag required}"
shift 2

SRC_DIR="models/qwen3-4b-v4"
ADAPTER_DIR="models/qwen3-4b-v4-ckpt${STEP}"
MERGED_DIR="models/qwen3-4b-v4-ckpt${STEP}-merged"
OUT="evals/results/${TAG}_4b-v4-ckpt${STEP}.json"
OUT_DIR="evals/analysis/safety_diagnostics/v4_ckpt${STEP}_${TAG}"

CKPT_FILE="$(printf '000%04d' "$STEP")_adapters.safetensors"
if [ ! -f "${SRC_DIR}/${CKPT_FILE}" ]; then
  echo "checkpoint not found: ${SRC_DIR}/${CKPT_FILE}" >&2
  exit 1
fi
if [ -e "$MERGED_DIR" ]; then
  echo "merged output already exists: $MERGED_DIR" >&2
  exit 1
fi

mkdir -p "$ADAPTER_DIR"
cp "${SRC_DIR}/adapter_config.json" "${ADAPTER_DIR}/adapter_config.json"
cp "${SRC_DIR}/${CKPT_FILE}" "${ADAPTER_DIR}/adapters.safetensors"
uv run mlx_lm.fuse \
  --model models/qwen3-4b-v12-merged \
  --adapter-path "$ADAPTER_DIR" \
  --save-path "$MERGED_DIR"
uv run python -u scripts/run_eval.py \
  --model "$MERGED_DIR" --eval-set evals/eval_set_v1.jsonl \
  --output "$OUT" "$@"
uv run python scripts/analyze_evals.py \
  --reports "$OUT" --judge rule --output-dir "$OUT_DIR"
echo "Checkpoint evaluation done: $OUT"
