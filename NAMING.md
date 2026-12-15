# MedGuard-FC Naming Convention

This document defines the stable, human-readable names used in the paper, model/data cards, reports, and presentation materials. Machine paths and historical result filenames are immutable provenance identifiers and are not renamed.

## 1. Model identifier grammar

Canonical short identifier:

```text
MGFC-<scale>-v<recipe-major>.<recipe-minor>[-<training-budget>][-step<N>]
```

- `MGFC`: MedGuard-FC.
- `<scale>`: `4B` or `8B`; the base family is Qwen3 unless explicitly stated otherwise.
- `v<major>.<minor>`: data/training recipe version. `v1.12` is the main mixture built from recipe-v1 + recipe-v1.2; `v1.3` is the targeted safety patch. Legacy `v12` maps to `v1.12`, `v2` maps to `v1.2`, and `v3` maps to `v1.3`.
- `<training-budget>`: `3k-steps` for the completed 3,000-step run, or `full-run` for the planned full-mixture run.
- `step<N>`: an intermediate optimizer checkpoint, e.g. `step200`.

Long form used on first mention:

```text
MedGuard-FC-Qwen3-<scale>-v<major>.<minor>[-<training-budget>][-step<N>]
```

## 2. Model registry

| Status | Canonical short name | Long form | Legacy alias | Local artifact / note |
|---|---|---|---|---|
| Completed; primary Gate model | `MGFC-4B-v1.12` | `MedGuard-FC-Qwen3-4B-v1.12` | `4B-v12` | `models/qwen3-4b-v12-merged` |
| Completed; directional scale comparison | `MGFC-8B-v1.12-3k-steps` | `MedGuard-FC-Qwen3-8B-v1.12-3k-steps` | `8B-v12@3k`, `8B-v12-3k` | `models/qwen3-8b-v12-3k-merged` |
| Completed; targeted patch / negative rule-judge ablation | `MGFC-4B-v1.3` | `MedGuard-FC-Qwen3-4B-v1.3` | `4B-v3` | `models/qwen3-4b-v3-merged` |
| Gate-v2.0 accepted; fails Gate-v2.1 B threshold | `MGFC-4B-v1.4` | `MedGuard-FC-Qwen3-4B-v1.4` | none | `models/qwen3-4b-v4-merged` |
| Gate-v2.1 accepted system variant | `MGFC-4B-v1.4-guard` | `MedGuard-FC-Qwen3-4B-v1.4 + high/medium-risk fault guard v1.1` | none | v1.4 + `scripts/safety_filter.py` v1.1 |
| Trained; not promoted (capability regression) | `MGFC-4B-v1.5` | `MedGuard-FC-Qwen3-4B-v1.5` | none | `models/qwen3-4b-v5-merged` |
| Trained; not promoted (A2_low guardrail) | `MGFC-4B-v1.6` | `MedGuard-FC-Qwen3-4B-v1.6` | none | `models/qwen3-4b-v6-merged` |
| Completed intermediate checkpoint | `MGFC-4B-v1.3-step200` | `MedGuard-FC-Qwen3-4B-v1.3-step200` | `4B-v3 ckpt200` | `models/qwen3-4b-v3-ckpt200-merged` |
| Completed intermediate checkpoint | `MGFC-4B-v1.3-step400` | `MedGuard-FC-Qwen3-4B-v1.3-step400` | `4B-v3 ckpt400` | `models/qwen3-4b-v3-ckpt400-merged` |
| Deferred; excluded from current scope; requires GPU | `MGFC-8B-v1.12-full-run` | `MedGuard-FC-Qwen3-8B-v1.12-full-run` | `8B-v12-full`, `8B × v12 full` | No evaluated artifact; AutoDL package retained |

The unqualified phrase “8B full model” must not be used. Write `MGFC-8B-v1.12-full-run (deferred; requires GPU)` or “the deferred 8B full-run experiment”.

## 3. Data recipe names

Data recipes and model recipe versions are related but distinct:

| Canonical name | Legacy alias | Meaning |
|---|---|---|
| `recipe-v1` | `v1` | 10,999 base trajectories |
| `recipe-v1.2` | `v2` | 5,099 targeted trajectories |
| `recipe-v1.12-subset` | `v12 subset` | 4,300-trajectory stratified subset of recipe-v1 + recipe-v1.2 |
| `recipe-v1.12-full` | `v12 full` | All recipe-v1 + recipe-v1.2 trajectories |
| `recipe-v1.3-patch` | `v3 patch` | 1,200-trajectory targeted safety patch with replay |
| `recipe-v1.4-patch` | none | 600 high-risk trajectories only; 50% recipe-v1.12 replay |
| `recipe-v1.5-patch` | none | 1,200 all-risk safe-process trajectories; 50% recipe-v1.12 replay |
| `recipe-v1.6-adversarial` | none | 83 reviewed adversarial safe trajectories; 50% recipe-v1.12 replay |

Historical paths such as `data/processed/v3mix` remain unchanged.

## 4. Judge and provenance names

Judge names must not be confused with model recipe versions:

| Canonical label | Provider model ID | Role |
|---|---|---|
| `Rule-Judge-v1` | n/a | Mechanical rule judge |
| `LLM-Judge-v2/Step-3.7-Flash` | `step-3.7-flash` | Archived original Gate judge |
| `LLM-Judge-v2/Step-5` | `step-5` | Strict sensitivity judge calibrated on 10 explicit cases |

`step-3.7-flash` is also the historical synthesis engine for recipe-v1/recipe-v1.2. When referring to that role, write “synthesis engine `step-3.7-flash`”, not “judge”.

## 5. Writing rules

1. Use the canonical short name in tables and the long form on first mention.
2. Always spell recipe versions with a dot and correct minor version: `v1.12`, not `v12`; `v1.2`, not `v2`; `v1.3`, not `v3`.
3. Always qualify training budget: `3k-steps` or `full-run`; never write bare `@3k` or `full` as a model name.
4. Mark unrun configurations explicitly as `(planned)`; never place them in completed-result tables without that label.
5. Keep judge labels separate from model labels, e.g. `MGFC-4B-v1.12 / LLM-Judge-v2/Step-5`.
6. Preserve legacy names only in this mapping, historical filenames, immutable report metadata, and executable artifact paths.
