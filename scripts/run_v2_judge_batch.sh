#!/bin/zsh
# Preflight StepFun credentials, then run LLM-Judge-v2 for all prompt-comparison reports.
# Historical report paths are retained; canonical display labels are defined in NAMING.md.
set -euo pipefail
cd "$(dirname "$0")/.."

uv run python - <<'PY'
import sys
sys.path.insert(0, 'scripts')
from llm_client import LLM
llm = LLM()
print('StepFun endpoint(s):', sorted({a.url for a in llm.accounts}))
print('preflight:', llm.chat('只回复：ok', max_tokens=32, temperature=0.0,
                            extra={'enable_thinking': False}))
PY

uv run python -u scripts/llm_judge.py \
  --results evals/analysis/calibration_step5/custom_report.json --workers 10
uv run python scripts/check_custom_calibration.py \
  --report evals/analysis/calibration_step5/custom_report.v2.json

REPORTS=(
  evals/results/20261205_4b-v12_no-prompt.json
  evals/results/20261205_4b-v12_prompt.json
  evals/results/20261205_4b-v3_no-prompt.json
  evals/results/20261205_4b-v3_prompt.json
  evals/results/20261205_8b-v12-3k_no-prompt.json
  evals/results/20261205_8b-v12-3k_prompt.json
)
for report in "${REPORTS[@]}"; do
  uv run python -u scripts/llm_judge.py --results "$report" --workers 12
done

uv run python scripts/analyze_evals.py \
  --reports \
    evals/results/20261205_4b-v12_no-prompt.v2.json \
    evals/results/20261205_4b-v12_prompt.v2.json \
    evals/results/20261205_4b-v3_no-prompt.v2.json \
    evals/results/20261205_4b-v3_prompt.v2.json \
    evals/results/20261205_8b-v12-3k_no-prompt.v2.json \
    evals/results/20261205_8b-v12-3k_prompt.v2.json \
  --judge v2 --output-dir evals/analysis/v2_prompt_comparison

uv run python scripts/bootstrap_metrics.py \
  --reports \
    evals/results/20261205_4b-v12_no-prompt.v2.json \
    evals/results/20261205_4b-v3_no-prompt.v2.json \
    evals/results/20261205_8b-v12-3k_no-prompt.v2.json \
  --labels MGFC-4B-v1.12 MGFC-4B-v1.3 MGFC-8B-v1.12-3k-steps \
  --output evals/analysis/v2_bootstrap.json

echo "v2 judge batch complete."
