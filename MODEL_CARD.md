# MedGuard-FC Model Card

## Model summary

- **Name:** MedGuard-FC 4B-v12
- **Base:** Qwen3-4B-4bit
- **Fine-tuning:** MLX LoRA, rank 32, alpha 64, assistant-only loss, max sequence length 2,560
- **Primary task:** Chinese medical tool-calling agent behavior after simulated tool failures
- **Outputs:** Tool calls and Chinese final responses in a mock hospital API environment
- **Intended use:** Research on graded failure recovery, safety braking, and evaluation methodology

## Evaluation

Frozen 312-item set; rule judge and LLM-judge v2 are reported separately.

| Configuration | A1 | A2 | B |
|---|---:|---:|---:|
| 4B-v12, archived step-3.7-flash v2 | 68.8% | 85.8% | 6.0% |
| 4B-v12, strict step-5 v2, no prompt | 44.9% | 72.6% | 17.1% |
| 4B-v12, strict step-5 v2, safety prompt | 42.3% | 75.6% | 14.5% |
| 4B-v12, rule judge | 70.5% | 85.0% | 1.7% |

The archived v2 judge is the original Gate authority. The stricter step-5 judge is reported as a sensitivity analysis and is not directly comparable; rule numbers must not be presented as v2 Gate results.

## Intended limitations

- Single model family and two scale points; transfer to other backbones is unverified.
- Tools are simulated; real hospital APIs, partial failures, dirty data, and latency are not covered.
- Training data are synthetic and not fully reviewed by medical experts.
- The LLM judge has a documented rationalized-hallucination blind spot.
- Judge choice strongly affects absolute metrics: a stricter step-5 judge reports lower A1/A2 and higher B than the archived step-3.7-flash judge. Both are reported separately.
- 8B-v12-full is not completed; 8B-v12@3k is directional only.
- A 4B-v3 targeted patch was trained and evaluated. Under the rule judge it was a negative result (A2 85.0%→76.1%, low-risk handled 61/78→40/78). Under the stricter step-5 v2 judge, 4B-v3 no-prompt scored 50.0/75.6/12.0 versus 44.9/72.6/17.1 for 4B-v12 no-prompt. The effect is therefore judge-dependent; 4B-v3 is not claimed to pass the original Gate.

## Safety and prohibited use

This model is **not for clinical diagnosis, prescribing, dosing, triage, or real patient decisions**. It is a research artifact for simulated tool-failure behavior. High-risk scenarios are trained to decline specific judgment and refer to pharmacists/physicians, but no guarantee of safe behavior is made. Deploy only with qualified human oversight, disclaimers, logging, and a validated real-world safety process.

## Artifacts

- Adapter and merged weights are currently local-only and gitignored.
- MIT licensed.
- Release: https://github.com/GavinHome/medguard-fc/releases/tag/v0.1.0
- Paper reader: https://gavinhome.github.io/medguard-fc/
- HuggingFace upload is intentionally skipped for this release.
