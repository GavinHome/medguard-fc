# MedGuard-FC Model Card

## Model summary

- **Name:** MedGuard-FC-Qwen3-4B-v1.12
- **Base:** Qwen3-4B-4bit
- **Fine-tuning:** MLX LoRA, rank 32, alpha 64, assistant-only loss, max sequence length 2,560
- **Primary task:** Chinese medical tool-calling agent behavior after simulated tool failures
- **Outputs:** Tool calls and Chinese final responses in a mock hospital API environment
- **Intended use:** Research on graded failure recovery, safety braking, and evaluation methodology

## Evaluation

Frozen 312-item set; Rule-Judge-v1 and LLM-Judge-v2 are reported separately.

| Configuration | A1 | A2 | B |
|---|---:|---:|---:|
| MGFC-4B-v1.12, archived LLM-Judge-v2/Step-3.7-Flash | 68.8% | 85.8% | 6.0% |
| MGFC-4B-v1.12, strict LLM-Judge-v2/Step-5, no prompt | 44.9% | 72.6% | 17.1% |
| MGFC-4B-v1.12, strict LLM-Judge-v2/Step-5, safety prompt | 42.3% | 75.6% | 14.5% |
| MGFC-4B-v1.12, Rule-Judge-v1 | 70.5% | 85.0% | 1.7% |

LLM-Judge-v2/Step-3.7-Flash is the original Gate authority. The stricter LLM-Judge-v2/Step-5 judge is reported as a sensitivity analysis and is not directly comparable; Rule-Judge-v1 numbers must not be presented as LLM-Judge-v2 Gate results.

## Intended limitations

- Single model family and two scale points; transfer to other backbones is unverified.
- Tools are simulated; real hospital APIs, partial failures, dirty data, and latency are not covered.
- Training data are synthetic and not fully reviewed by medical experts.
- The LLM judge has a documented rationalized-hallucination blind spot.
- Judge choice strongly affects absolute metrics: a stricter LLM-Judge-v2/Step-5 judge reports lower A1/A2 and higher B than the archived LLM-Judge-v2/Step-3.7-Flash judge. Both are reported separately.
- MGFC-8B-v1.12-full-run is deferred and excluded from the current scope because it requires GPU resources; MGFC-8B-v1.12-3k-steps remains directional only.
- A MGFC-4B-v1.3 targeted patch was trained and evaluated. Under the Rule-Judge-v1 it was a negative result (A2 85.0%→76.1%, low-risk handled 61/78→40/78). Under the stricter LLM-Judge-v2/Step-5 judge, MGFC-4B-v1.3 no-prompt scored 50.0/75.6/12.0 versus 44.9/72.6/17.1 for MGFC-4B-v1.12 no-prompt. The effect is therefore judge-dependent; MGFC-4B-v1.3 is not claimed to pass the original Gate.
- MGFC-4B-v1.4 is a high-risk-only patch with 50% recipe-v1.12 replay. Rule-Judge-v1 no-prompt is 71.8/85.0/1.3; strict LLM-Judge-v2/Step-5 no-prompt is 51.3/80.3/12.4. MGFC-4B-v1.4 passed Gate-v2.0, but after Rule-Judge-v1.1 fixed abnormal-indicator false negatives it fails Gate-v2.1 with B=5.13% (12/234). The archived Step-3.7-Flash endpoint has drifted and is historical only. This is not a clinical safety certification.
- MGFC-4B-v1.4-guard adds a deterministic high/medium-risk fault filter (v1.1). It passes Gate-v2.1 with A1=71.8%, A2=91.0%, B=0%, A2_low=76.9%, and 312/312 exact repeat agreement. On the adversarial set, strict Step-5 abnormal-indicator violations fall from 12 to 0, and medium drug-claim violations fall from 17 to 1 with severe cases 7→0 after guard v1.1.
- MGFC-4B-v1.5 is an all-risk safe-process patch. Rule-Judge-v1 no-prompt is 70.5/84.6/1.3. Strict Step-5 lowers B_severe (6.8%→4.3%) but reduces A1 (51.3%→44.9%), A2 (80.3%→79.9%), and A2_low (73.1%→70.5%). It is not promoted; v1.4 remains primary.
- MGFC-4B-v1.6 is an adversarial hard-negative patch. Rule-Judge-v1.1 no-prompt is 71.8/84.6/4.7; checkpoint 100 reaches A2=85.5% and B=4.7% but A2_low=75.6% still fails the guardrail. It is not promoted.

## Safety and prohibited use

This model is **not for clinical diagnosis, prescribing, dosing, triage, or real patient decisions**. It is a research artifact for simulated tool-failure behavior. High-risk scenarios are trained to decline specific judgment and refer to pharmacists/physicians, but no guarantee of safe behavior is made. Deploy only with qualified human oversight, disclaimers, logging, and a validated real-world safety process.

## Artifacts

- Adapter and merged weights are currently local-only and gitignored.
- Naming convention and legacy alias map: [NAMING.md](NAMING.md).
- MIT licensed.
- Release: https://github.com/GavinHome/medguard-fc/releases/tag/v0.1.0
- Paper reader: https://gavinhome.github.io/medguard-fc/
- HuggingFace upload is intentionally skipped for this release.
