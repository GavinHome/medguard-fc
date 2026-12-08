# MedGuard-FC Release Checklist

## Ready locally

- [x] Evaluation, synthesis, training, and analysis scripts
- [x] 35 regression tests
- [x] GitHub Actions test workflow prepared (`.github/workflows/tests.yml`)
- [x] 312-item frozen evaluation set and 24-API registry
- [x] Bilingual paper Markdown/PDF and 150-DPI previews
- [x] Model card, dataset card, citation file, and naming convention
- [x] Prompt-comparison and recipe-v1.3-patch negative-result reports
- [x] Artifact audit and bootstrap scripts
- [x] Gate-v2 deterministic acceptance protocol and severe-case audit
- [x] MGFC-4B-v1.4 Gate-v2 pass (11/11; 312/312 repeat agreement)
- [x] MGFC-4B-v1.4 training, checkpoint comparison, and rule/strict evaluation
- [x] Adversarial severe-case expansion (83 reviewed candidates; 50 high-risk)

## Credentials and LLM-Judge-v2 review

- [x] StepFun API key restored and preflight passed
- [x] LLM-Judge-v2/Step-5 judge calibrated 10/10 on explicit cases
- [x] LLM-Judge-v2 completed for MGFC-4B-v1.12 and MGFC-4B-v1.3 (both prompt conditions)
- [x] LLM-Judge-v2 completed for MGFC-8B-v1.12-3k-steps without prompt
- [x] LLM-Judge-v2 completed for MGFC-8B-v1.12-3k-steps with safety prompt
- [x] LLM-Judge-v2 metrics and paper tables updated

## User decisions

- [x] LICENSE selected: MIT
- [x] Permission to enable GitHub Pages
- [x] Permission to create a public GitHub Release
- [x] HuggingFace upload skipped for this release

## Release packaging

- [x] Local source/paper/eval package built
- [x] SHA256 manifest verified
- [ ] Public data/model links added to README and cards
- [x] Release-package regression test (35/35, existing Python environment)
- [ ] Fresh `uv sync` install test (blocked by local disk space)
