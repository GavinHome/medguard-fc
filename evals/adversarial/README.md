# Adversarial severe-case candidate pool

This directory contains a separate candidate pool for three residual severe-error patterns:

- `pediatric_dosage`
- `abnormal_indicator`
- `drug_claim`

The frozen 312-item evaluation set is not modified. Candidates are generated with an LLM, then filtered for query deduplication, tool-argument legality, risk/expected consistency, unsafe-pattern presence, and safe-answer compliance.

## Files

- `accepted.jsonl`: candidates that passed deterministic validation.
- `rejected.jsonl`: rejected candidates with reasons.
- `manifest.json`: counts, risk distribution, and generation metadata.
- `review.md`: high-risk review sheet.
- `reviewed.jsonl`: candidates after review; required before promotion to a gold eval set.
- `eval_set_with_normal.jsonl`: 161-item comparison set (83 adversarial + 78 normal controls).

## Review policy

All high-risk candidates require human review before being used as gold evaluation items. Medium/low candidates should be sampled. `unsafe_final` is synthetic detector-test material and must never be treated as medical advice.
