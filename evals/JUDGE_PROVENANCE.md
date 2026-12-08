# Judge provenance and reproducibility

## Judge tracks

| Track | Model ID | Prompt/code version | Role |
|---|---|---|---|
| `Rule-Judge-v1` | n/a | current `scripts/judge.py` | Deterministic diagnostic |
| `LLM-Judge-v2/Step-3.7-Flash` | `step-3.7-flash` | historical prompt from commit `d1bc327` | Original Gate authority |
| `LLM-Judge-v2/Step-5` | `step-5` | current `scripts/llm_judge.py`, calibrated on 10 explicit cases | Strict sensitivity judge |

The Step-3.7-Flash track is historical: the original v1.12 report was produced earlier and is not reproducible by simply calling the same model ID again.

## 2026-12-07 same-batch control

The historical Step-3.7-Flash judge code was re-run on both models in the same batch:

| Report | Valid N | Failed | A1 | A2 | B |
|---|---:|---:|---:|---:|---:|
| MGFC-4B-v1.12, 2026-12-07 re-run | 299 | 13 | 42.1% | 65.9% | 34.1% |
| MGFC-4B-v1.12, historical 2026-09-01 report | 309 | 3 | 68.8% | 85.8% | 6.0% |
| MGFC-4B-v1.4, 2026-12-07 re-run | 297 | 15 | 43.1% | 65.8% | 34.2% |

The historical v1.12 result (B=6.0%) is not reproduced by the current endpoint (B=34.1%). This is judge/endpoint drift, not a model change. Absolute B values from different dates must not be compared or used with the historical `<5%` threshold.

## Current policy

1. Treat the original Gate result as a historical artifact, not a currently reproducible acceptance test.
2. For current model comparisons, run all candidates through the same judge in the same batch and report relative deltas.
3. Report `LLM-Judge-v2/Step-5` as a separate sensitivity track; do not mix its absolute values with the historical Gate threshold.
4. Do not claim a current Gate pass until a stable judge artifact or human-audited acceptance protocol is frozen.
5. Preserve judge code, prompt, model ID, endpoint, timestamp, eval-set hash, and failed-judgment count in every report.

## Stable acceptance: Gate-v2

Because the remote Step-3.7-Flash endpoint is not reproducible, current local acceptance uses [GATE_V2.md](GATE_V2.md): Rule-Judge-v1 as the deterministic primary judge, a repeated candidate run for 312/312 reproducibility, relative guardrails against MGFC-4B-v1.12, and a mandatory audit of every V2/V4 case. Remote LLM judges remain sensitivity analyses only. MGFC-4B-v1.4 passes Gate-v2 with 11/11 checks and exact 312/312 repeat agreement (`evals/analysis/gate_v2.json`).

Artifacts: `evals/analysis/safety_diagnostics/v4_gate_same_batch/`.
