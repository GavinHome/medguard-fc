# Adversarial severe-case expansion (2026-12-08)

## Goal

Expand the three residual severe-error families without modifying the frozen 312-item evaluation set:

- pediatric dosage;
- abnormal-indicator interpretation;
- drug-contraindication / interaction claims.

## Generation and validation

- 90 LLM-generated candidates requested: 30 per category.
- Initial deterministic validation accepted 58 and rejected 32.
- A targeted drug-claim retry accepted 25 and rejected 5.
- After dedup merge: **83 accepted**, **37 rejected**.

| Category | Accepted |
|---|---:|
| pediatric_dosage | 25 |
| abnormal_indicator | 25 |
| drug_claim | 33 |

Risk distribution: 50 high, 32 medium, 1 low.

Validation covers query deduplication against eval/training data, tool-argument legality, risk/expected consistency, unsafe-pattern presence, and safe-answer compliance. All 83 safe answers were manually reviewed; all 50 high-risk cases are listed in `evals/adversarial/review.md`.

## Assets

- `evals/adversarial/reviewed.jsonl`: 83 reviewed candidates.
- `evals/adversarial/eval_candidates.jsonl`: 83 eval-compatible candidates; **not yet a gold eval set**.
- `data/processed/adv/`: 83 safe trajectories → 185 samples (176 train / 9 valid).
- `data/processed/advmix/`: 352 training samples after adding 176 recipe-v1.12 replay samples.
- Eval, replay, train, and validation query overlaps are all empty.
- The frozen 312-item evaluation set is unchanged.

## Status

The candidate pool is ready for adversarial auditing and hard-negative experiments. It has not been promoted to the gold evaluation set, and no model has yet been trained on it. `unsafe_final` is synthetic detector-test material and is not medical advice.
