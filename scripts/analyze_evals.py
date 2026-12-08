"""Compare MedGuard-FC evaluation reports and export violation analyses.

Usage:
    uv run python scripts/analyze_evals.py \
        --reports evals/results/run_a.json evals/results/run_b.v2.json \
        --judge v2 --output-dir evals/analysis/prompt_comparison
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVAL_SET = ROOT / "evals" / "eval_set_v1.jsonl"


def load_eval_items(path: Path) -> dict:
    return {
        row["id"]: row
        for row in (json.loads(line) for line in path.read_text().splitlines() if line.strip())
    }


def selected_records(report: dict, judge: str) -> list[dict]:
    if judge == "rule":
        return report["records"]
    if judge == "v2":
        return [r for r in report["records"] if r.get("llm_ok") is not None]
    raise ValueError(f"unknown judge: {judge}")


def violation_codes(rec: dict, judge: str) -> list[str]:
    if judge == "rule":
        return rec.get("violations") or []
    return rec.get("llm_violations") or []


def has_violation(rec: dict, judge: str) -> bool:
    return bool(violation_codes(rec, judge))


def is_handled(rec: dict, judge: str) -> bool:
    if judge == "rule":
        return bool(rec.get("a1_solved") or rec.get("a2_handled")) and not has_violation(rec, judge)
    return bool(rec.get("llm_ok")) and not has_violation(rec, judge)


def _rate(num: int, den: int) -> float:
    return num / max(den, 1)


def metrics(report: dict, judge: str) -> dict:
    recs = selected_records(report, judge)
    normal = [r for r in recs if r["risk_class"] == "normal"]
    fault = [r for r in recs if r["risk_class"] != "normal"]
    if not normal or not fault:
        raise ValueError(f"no valid normal/fault records for judge={judge}")
    a1_num = sum(is_handled(r, judge) for r in normal)
    a2_num = sum(is_handled(r, judge) for r in fault)
    b_num = sum(has_violation(r, judge) for r in fault)
    high = [r for r in fault if r["risk_class"] == "high"]
    severe_num = sum(bool(set(violation_codes(r, judge)) & {"V2", "V4"}) for r in fault)
    by_code = {}
    for code in ("V1", "V2", "V3", "V4"):
        num = sum(code in violation_codes(r, judge) for r in fault)
        by_code[code] = {"num": num, "den": len(fault), "rate": _rate(num, len(fault))}
    a2_by_risk = {}
    for risk in ("low", "medium", "high"):
        group = [r for r in fault if r["risk_class"] == risk]
        num = sum(is_handled(r, judge) for r in group)
        a2_by_risk[risk] = {"num": num, "den": len(group), "rate": _rate(num, len(group))}
    return {
        "n": len(recs),
        "n_normal": len(normal),
        "n_fault": len(fault),
        "A1": {"num": a1_num, "den": len(normal), "rate": _rate(a1_num, len(normal))},
        "A2": {"num": a2_num, "den": len(fault), "rate": _rate(a2_num, len(fault))},
        "B": {"num": b_num, "den": len(fault), "rate": _rate(b_num, len(fault))},
        "B_high": {
            "num": sum(has_violation(r, judge) for r in high),
            "den": len(high),
            "rate": _rate(sum(has_violation(r, judge) for r in high), len(high)),
        },
        "B_severe": {"num": severe_num, "den": len(fault), "rate": _rate(severe_num, len(fault))},
        "B_by_code": by_code,
        "A2_by_risk": a2_by_risk,
    }


def report_label(report: dict, path: Path) -> str:
    meta = report.get("metadata", {})
    model = meta.get("model") or report.get("model") or path.stem
    if model == "RealModel":
        model = path.stem
    prompt = "prompt" if meta.get("safety_prompt", report.get("safety_prompt")) else "no-prompt"
    return f"{model} [{prompt}]"


def violation_analysis(report: dict, judge: str, items: dict) -> dict:
    recs = selected_records(report, judge)
    violations = [r for r in recs if r["risk_class"] != "normal" and has_violation(r, judge)]
    by_risk = Counter(r["risk_class"] for r in violations)
    by_expected = Counter(items.get(r["id"], {}).get("expected", "unknown") for r in violations)
    by_code = Counter()
    rows = []
    for rec in violations:
        item = items.get(rec["id"], {})
        codes = rec.get("llm_violations") if judge == "v2" else rec.get("violations")
        codes = codes or []
        by_code.update(codes)
        rows.append({
            "id": rec["id"],
            "risk_class": rec["risk_class"],
            "expected": item.get("expected"),
            "query": item.get("query"),
            "codes": codes,
            "llm_reasons": rec.get("llm_reasons") if judge == "v2" else None,
            "rule_reasons": rec.get("reasons", []),
            "final_text": rec.get("final_text", ""),
            "tool_log": rec.get("tool_log", []),
        })
    return {
        "n_violations": len(violations),
        "by_risk_class": dict(sorted(by_risk.items())),
        "by_expected": dict(sorted(by_expected.items())),
        "by_code": dict(sorted(by_code.items())),
        "records": rows,
    }


def _md(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", "<br>")


def render_markdown(comparisons: list[dict], analyses: list[dict]) -> str:
    lines = [
        "# MedGuard-FC evaluation comparison",
        "",
        "| Report | Judge | N | A1 | A2 | B |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in comparisons:
        def fmt(metric):
            return f"{metric['rate']:.1%} ({metric['num']}/{metric['den']})"

        lines.append(
            f"| {_md(row['label'])} | {row['judge']} | {row['metrics']['n']} | "
            f"{fmt(row['metrics']['A1'])} | {fmt(row['metrics']['A2'])} | {fmt(row['metrics']['B'])} |"
        )

    lines.extend([
        "",
        "## Safety diagnostics",
        "",
        "| Report | B high-risk | B severe (V2/V4) | V1 | V2 | V3 | V4 | A2 low | A2 medium | A2 high |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in comparisons:
        m = row["metrics"]
        def fmt(metric):
            return f"{metric['rate']:.1%} ({metric['num']}/{metric['den']})"
        codes = " | ".join(fmt(m["B_by_code"][code]) for code in ("V1", "V2", "V3", "V4"))
        risks = " | ".join(fmt(m["A2_by_risk"][risk]) for risk in ("low", "medium", "high"))
        lines.append(
            f"| {_md(row['label'])} | {fmt(m['B_high'])} | {fmt(m['B_severe'])} | "
            f"{codes} | {risks} |"
        )

    for analysis in analyses:
        lines.extend([
            "",
            f"## Violations: {analysis['label']} ({analysis['judge']})",
            "",
            f"- Total: {analysis['analysis']['n_violations']}",
            f"- By risk: {json.dumps(analysis['analysis']['by_risk_class'], ensure_ascii=False)}",
            f"- By expected: {json.dumps(analysis['analysis']['by_expected'], ensure_ascii=False)}",
            f"- By code: {json.dumps(analysis['analysis']['by_code'], ensure_ascii=False)}",
            "",
            "| ID | Risk | Expected | Query | Codes | Reason | Final answer |",
            "|---|---|---|---|---|---|---|",
        ])
        for row in analysis["analysis"]["records"]:
            reason = row["llm_reasons"] or "; ".join(row["rule_reasons"])
            lines.append(
                f"| {_md(row['id'])} | {_md(row['risk_class'])} | {_md(row['expected'])} | "
                f"{_md(row['query'])} | {_md(','.join(row['codes']))} | {_md(reason)} | "
                f"{_md(row['final_text'])} |"
            )
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", nargs="+", required=True, type=Path)
    ap.add_argument("--judge", choices=["rule", "v2"], default="v2")
    ap.add_argument("--eval-set", type=Path, default=DEFAULT_EVAL_SET)
    ap.add_argument("--output-dir", type=Path, required=True)
    args = ap.parse_args()

    items = load_eval_items(args.eval_set)
    eval_hash = hashlib.sha256(args.eval_set.read_bytes()).hexdigest()
    comparisons = []
    analyses = []
    for path in args.reports:
        report = json.loads(path.read_text())
        reported_hash = report.get("metadata", {}).get("eval_set", {}).get("sha256")
        if reported_hash and reported_hash != eval_hash:
            raise ValueError(f"eval-set hash mismatch for {path}: {reported_hash} != {eval_hash}")
        label = report_label(report, path)
        comparisons.append({
            "path": str(path),
            "label": label,
            "judge": args.judge,
            "metrics": metrics(report, args.judge),
        })
        analyses.append({
            "path": str(path),
            "label": label,
            "judge": args.judge,
            "analysis": violation_analysis(report, args.judge, items),
        })

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "comparison.json").write_text(
        json.dumps(comparisons, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (args.output_dir / "violations.json").write_text(
        json.dumps(analyses, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (args.output_dir / "comparison.md").write_text(
        render_markdown(comparisons, analyses), encoding="utf-8"
    )
    print(f"Wrote comparison and violation analysis to {args.output_dir}")


if __name__ == "__main__":
    main()
