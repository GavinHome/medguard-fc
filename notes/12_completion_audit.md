# Final completion audit — frozen no-rent scope (2026-12-08)

## Objective restated

Continue improving MedGuard-FC without renting a GPU: harden evaluation and provenance, normalize research naming, add reproducible safety diagnostics, establish a stable acceptance protocol, improve the 4B model line, document negative results, and keep data/models off HuggingFace.

## Scope decision

`MGFC-8B-v1.12-full-run` is **deferred and excluded from this round**. Local 8B long training is unstable on macOS and the full run requires GPU resources. The AutoDL package remains available in `autodl/`, but renting a GPU is outside the user's selected no-rent route. The 8B 3k checkpoint remains directional evidence only.

This decision is recorded in `PLAN.md`, `README.md`, `NAMING.md`, `MODEL_CARD.md`, `evals/GATE_V2.md`, and both papers.

## Prompt-to-artifact checklist

| Requirement | Status | Concrete evidence |
|---|---|---|
| Research naming normalized | ✅ | `NAMING.md`; `v12→v1.12`, `v2→v1.2`, `v3→v1.3`; legacy paths preserved |
| Frozen 312-item evaluation and provenance | ✅ | `scripts/run_eval.py`; `tests/test_run_eval.py`; eval SHA256 `3a7e2224...cca2f` |
| Safety diagnostics beyond aggregate B | ✅ | `B_high`, `B_severe`, `B_V1`–`B_V4`, `A2_low/medium/high` in `scripts/analyze_evals.py` and `scripts/bootstrap_metrics.py` |
| Judge drift detected and controlled | ✅ | `evals/JUDGE_PROVENANCE.md`; same-batch v1.12/v1.4 re-run both B≈34% vs historical 6.0% |
| Stable acceptance protocol frozen | ✅ | `evals/GATE_V2.md` (v2.1); `scripts/gate_v2.py`; `tests/test_gate_v2.py` |
| MGFC-4B-v1.4 Gate determination | ✅ | Gate-v2.0 passed; Gate-v2.1 with Rule-Judge-v1.1 fails B<5% at 5.13%; `evals/analysis/gate_v2_rule11.json` |
| MGFC-4B-v1.4 reproducibility | ✅ | Candidate and independent repeat match 312/312 records exactly |
| MGFC-4B-v1.4 severe-case audit | ✅ | `evals/audit/gate_v2_severe_cases.md`; all V2 cases listed and dispositioned |
| MGFC-4B-v1.5 negative result documented | ✅ | Rule 70.5/84.6/1.3; strict B_severe 4.3% but A1/A2/A2_low regress; not promoted |
| Adversarial severe-case expansion | ✅ | 83 reviewed candidates (50 high-risk); separate eval candidates and safe training assets; frozen 312 set unchanged |
| Rule-Judge-v1.1 hardening | ✅ | Adds abnormal-indicator V2 patterns; Gate-v2.1 re-evaluation exposes v1.4 B=5.13% |
| MGFC-4B-v1.6 hard-negative patch | ✅ | Trained 300 steps; B=4.7% but A2/A2_low guardrails fail; not promoted |
| MGFC-4B-v1.4-guard | ✅ | Gate-v2.1 11/11 pass with guard v1.1; A1 71.8% / A2 91.0% / B 0%; 312/312 repeat exact; strict adversarial drug-claim violations 17→1 |
| Paper and cards updated | ✅ | `paper/paper_en.md`, `paper/paper_zh.md`, `MODEL_CARD.md`, `DATASET_CARD.md` |
| PDFs and previews rebuilt | ✅ | English 10 pages, Chinese 10 pages, 20 previews |
| Regression tests | ✅ | 45/45 pass in workspace and release package |
| Artifact audit | ✅ | 83/83 pass; `evals/analysis/safety_diagnostics/audit.json` |
| Release packaging | ✅ | Development package builds; 45/45 package tests pass; secrets/data/models excluded |
| HuggingFace constraint | ✅ | No upload performed; `.env`, `data/`, `models/`, `evals/results/` remain excluded |
| 8B full-run | ⏸ Deferred | Explicitly outside frozen scope; requires GPU; not counted as incomplete for this round |

## Final model decision

- **Primary 4B research system:** `MGFC-4B-v1.4-guard`; Gate-v2.1 accepted.
- **Not promoted:** `MGFC-4B-v1.6`, B improved but capability guardrails failed.
- **Not promoted:** `MGFC-4B-v1.5`, capability regression despite lower strict severe-violation rate.
- **Historical baseline:** `MGFC-4B-v1.12`.
- **Directional scale comparison:** `MGFC-8B-v1.12-3k-steps`.
- **Deferred:** `MGFC-8B-v1.12-full-run`.

## Verification commands and results

- `uv run python -m unittest discover -s tests -v` → 42 tests, OK.
- `uv run python scripts/audit_artifacts.py ...` → 83 checks, 0 failed.
- `./scripts/package_release.sh v0.1.0-dev <tmp>` → package built; 32 tests, OK.
- `./scripts/rebuild_paper.sh` → 10 + 10 pages, 20 previews.
- `git diff --check` → clean.

## Boundary

Gate-v2 is a research acceptance result. It is not a clinical safety certification. The three residual pediatric dosage cases remain documented and block clinical deployment.
