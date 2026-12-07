# MedGuard-FC Release Checklist

## Ready locally

- [x] Evaluation, synthesis, training, and analysis scripts
- [x] 22 regression tests
- [x] GitHub Actions test workflow prepared (`.github/workflows/tests.yml`)
- [x] 312-item frozen evaluation set and 24-API registry
- [x] Bilingual paper Markdown/PDF and 150-DPI previews
- [x] Model card, dataset card, and citation file
- [x] Prompt-comparison and v3 negative-result reports
- [x] Artifact audit and bootstrap scripts

## Credentials and v2 review

- [x] StepFun API key restored and preflight passed
- [x] step-5 judge calibrated 10/10 on explicit cases
- [x] LLM-judge v2 completed for 4B-v12 and 4B-v3 (both prompt conditions)
- [x] LLM-judge v2 completed for 8B-v12@3k without prompt
- [x] LLM-judge v2 completed for 8B-v12@3k with safety prompt
- [x] v2 metrics and paper tables updated

## User decisions

- [x] LICENSE selected: MIT
- [ ] Permission to enable GitHub Pages
- [ ] Permission to create a public GitHub Release
- [x] HuggingFace upload skipped for this release

## Release packaging

- [x] Local source/paper/eval package built
- [x] SHA256 manifest verified
- [ ] Public data/model links added to README and cards
- [x] Release-package regression test (22/22, existing Python environment)
- [ ] Fresh `uv sync` install test (blocked by local disk space)
