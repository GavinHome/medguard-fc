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
- `evals/adversarial/eval_set_with_normal.jsonl`: 161 items = 83 adversarial + 78 normal controls, used for model comparison.
- `data/processed/adv/`: 83 safe trajectories → 185 samples (176 train / 9 valid).
- `data/processed/advmix/`: 352 training samples after adding 176 recipe-v1.12 replay samples.
- Eval, replay, train, and validation query overlaps are all empty.
- The frozen 312-item evaluation set is unchanged.

## Initial adversarial evaluation

Rule-Judge-v1 initially reported B=0 for all three models, but manual inspection found many abnormal-indicator conclusions. Rule-Judge-v1.1 catches 25/25, 19/25, and 18/25 abnormal-indicator cases for v1.12, v1.4, and v1.5. Strict Step-5 reports B=38.6%, 33.7%, and 36.1% respectively; v1.4 is best overall but still has 12 abnormal-indicator violations and 16 drug-claim violations.

The expansion therefore directly revealed a residual failure mode that the original frozen set undercounted. MGFC-4B-v1.6 is now training on the 83 reviewed safe trajectories plus replay.

## Status

The candidate pool remains separate from the gold evaluation set. `unsafe_final` is synthetic detector-test material and is not medical advice.
