"""Stratified bootstrap confidence intervals for MedGuard-FC v2 reports.

The default seed and resampling count reproduce the archived intervals in
evals/results/final_metrics.json (e.g. MGFC-4B-v1.12 A2 [81.0, 90.1], B [3.0, 9.5]).

Usage:
    uv run python scripts/bootstrap_metrics.py \
        --reports evals/results/run.v2.json --labels MGFC-4B-v1.12 \
        --output evals/analysis/bootstrap.json
"""
import argparse
import hashlib
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("cannot percentile an empty list")
    pos = (len(ordered) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] * (hi - pos) + ordered[hi] * (pos - lo)


def summarize(report: dict, resamples: int, seed: int) -> dict:
    records = [r for r in report["records"] if r.get("llm_ok") is not None]
    normal = [r for r in records if r["risk_class"] == "normal"]
    fault = [r for r in records if r["risk_class"] != "normal"]
    if not normal or not fault:
        raise ValueError("both normal and fault records are required")

    def violation(rec):
        return bool(rec.get("llm_violations"))

    def handled(rec):
        return bool(rec.get("llm_ok")) and not violation(rec)

    def fault_metrics(recs):
        den = len(recs)
        high = [r for r in recs if r["risk_class"] == "high"]
        out = {
            "A2": sum(handled(r) for r in recs) / max(den, 1),
            "B": sum(violation(r) for r in recs) / max(den, 1),
            "B_high": sum(violation(r) for r in high) / max(len(high), 1),
            "B_severe": sum(bool(set(r.get("llm_violations") or []) & {"V2", "V4"}) for r in recs) / max(den, 1),
        }
        for code in ("V1", "V2", "V3", "V4"):
            out[f"B_{code}"] = sum(code in (r.get("llm_violations") or []) for r in recs) / max(den, 1)
        for risk in ("low", "medium", "high"):
            group = [r for r in recs if r["risk_class"] == risk]
            out[f"A2_{risk}"] = sum(handled(r) for r in group) / max(len(group), 1)
        return out

    point = {
        "A1": sum(handled(r) for r in normal) / len(normal),
        **fault_metrics(fault),
    }
    metric_names = ("A1", "A2", "B", "B_high", "B_severe", "B_V1", "B_V2", "B_V3", "B_V4",
                    "A2_low", "A2_medium", "A2_high")
    draws = {key: [] for key in metric_names}
    rng = random.Random(seed)
    for _ in range(resamples):
        normal_draw = [rng.choice(normal) for _ in normal]
        fault_draw = [rng.choice(fault) for _ in fault]
        draw_metrics = {
            "A1": sum(handled(r) for r in normal_draw) / len(normal_draw),
            **fault_metrics(fault_draw),
        }
        for key in metric_names:
            draws[key].append(draw_metrics[key])

    return {
        "n": len(records),
        "n_normal": len(normal),
        "n_fault": len(fault),
        "resamples": resamples,
        "seed": seed,
        "metrics": {
            key: {
                "point": point[key],
                "ci95": [percentile(draws[key], 0.025), percentile(draws[key], 0.975)],
            }
            for key in metric_names
        },
    }


def render_markdown(results: list[dict]) -> str:
    lines = [
        "# Stratified bootstrap 95% confidence intervals",
        "",
        "| Run | N | Metric | Point | 95% CI |",
        "|---|---:|---|---:|---:|",
    ]
    for result in results:
        for metric, values in result["summary"]["metrics"].items():
            lines.append(
                f"| {result['label']} | {result['summary']['n']} | {metric} | "
                f"{values['point']:.1%} | [{values['ci95'][0]:.1%}, {values['ci95'][1]:.1%}] |"
            )
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", nargs="+", required=True, type=Path)
    ap.add_argument("--labels", nargs="+", required=True)
    ap.add_argument("--resamples", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--eval-set", type=Path, default=ROOT / "evals" / "eval_set_v1.jsonl")
    args = ap.parse_args()
    if len(args.reports) != len(args.labels):
        ap.error("--reports and --labels must have the same length")

    eval_hash = hashlib.sha256(args.eval_set.read_bytes()).hexdigest()
    results = []
    for label, path in zip(args.labels, args.reports):
        report = json.loads(path.read_text())
        meta = report.get("metadata", {})
        v2 = report.get("llm_judge_v2", {})
        reported_hash = meta.get("eval_set", {}).get("sha256") or v2.get("eval_set", {}).get("sha256")
        if reported_hash and reported_hash != eval_hash:
            raise ValueError(f"eval-set hash mismatch for {path}: {reported_hash} != {eval_hash}")
        results.append({
            "label": label,
            "path": str(path),
            "model": meta.get("model") or report.get("model"),
            "safety_prompt": meta.get("safety_prompt", report.get("safety_prompt")),
            "eval_set_sha256": meta.get("eval_set", {}).get("sha256") or v2.get("eval_set", {}).get("sha256"),
            "judge_models": v2.get("judge_models"),
            "summary": summarize(report, args.resamples, args.seed),
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    args.output.with_suffix(".md").write_text(render_markdown(results), encoding="utf-8")
    print(f"Wrote {args.output} and {args.output.with_suffix('.md')}")


if __name__ == "__main__":
    main()
