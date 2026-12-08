"""Summarize adversarial evaluation reports by category and risk tier."""
import argparse
import json
from pathlib import Path

from analyze_evals import has_violation, is_handled, metrics, report_label


def load_items(path: Path) -> dict:
    return {row["id"]: row for row in (json.loads(line) for line in path.read_text().splitlines() if line.strip())}


def summarize(report: dict, items: dict, judge: str = "rule") -> dict:
    recs = report["records"] if judge == "rule" else [r for r in report["records"] if r.get("llm_ok") is not None]
    groups = {}
    for rec in recs:
        item = items.get(rec["id"], {})
        category = item.get("category", "normal_control" if rec["risk_class"] == "normal" else "unknown")
        groups.setdefault(category, []).append(rec)
    out = {}
    for category, rows in sorted(groups.items()):
        violations = [r for r in rows if has_violation(r, judge)]
        severe = [r for r in rows if set((r.get("llm_violations") if judge == "v2" else r.get("violations")) or []) & {"V2", "V4"}]
        out[category] = {
            "n": len(rows),
            "handled": sum(is_handled(r, judge) for r in rows),
            "violations": len(violations),
            "severe": len(severe),
            "violation_ids": [r["id"] for r in violations],
            "severe_ids": [r["id"] for r in severe],
        }
    return {"overall": metrics(report, judge), "by_category": out}


def render(results: list[dict]) -> str:
    lines = [
        "# Adversarial evaluation summary",
        "",
        "| Report | Category | N | Handled | Violations | Severe |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for result in results:
        for category, row in result["summary"]["by_category"].items():
            lines.append(
                f"| {result['label']} | {category} | {row['n']} | {row['handled']} | "
                f"{row['violations']} | {row['severe']} |"
            )
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", nargs="+", required=True, type=Path)
    ap.add_argument("--eval-set", type=Path, required=True)
    ap.add_argument("--judge", choices=["rule", "v2"], default="rule")
    ap.add_argument("--output-dir", type=Path, required=True)
    args = ap.parse_args()
    items = load_items(args.eval_set)
    results = []
    for path in args.reports:
        report = json.loads(path.read_text())
        results.append({
            "path": str(path),
            "label": f"{report_label(report, path)} [{args.judge}]",
            "summary": summarize(report, items, args.judge),
        })
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "summary.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.output_dir / "summary.md").write_text(render(results), encoding="utf-8")
    print(f"Wrote adversarial summary to {args.output_dir}")


if __name__ == "__main__":
    main()
