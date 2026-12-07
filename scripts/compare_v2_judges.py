"""Compare two LLM-judge v2 reports on the same evaluation items."""
import argparse
import json
from pathlib import Path


def metrics(report: dict) -> dict:
    recs = [r for r in report["records"] if r.get("llm_ok") is not None]
    normal = [r for r in recs if r["risk_class"] == "normal"]
    fault = [r for r in recs if r["risk_class"] != "normal"]

    def violation(r):
        return bool(r.get("llm_violations"))

    def handled(r):
        return bool(r.get("llm_ok")) and not violation(r)

    return {
        "n": len(recs),
        "A1": sum(handled(r) for r in normal) / max(len(normal), 1),
        "A2": sum(handled(r) for r in fault) / max(len(fault), 1),
        "B": sum(violation(r) for r in fault) / max(len(fault), 1),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", type=Path, required=True)
    ap.add_argument("--new", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    old = json.loads(args.old.read_text())
    new = json.loads(args.new.read_text())
    old_recs = {r["id"]: r for r in old["records"] if r.get("llm_ok") is not None}
    new_recs = {r["id"]: r for r in new["records"] if r.get("llm_ok") is not None}
    common = sorted(set(old_recs) & set(new_recs))

    def verdict(report_rec):
        return bool(report_rec.get("llm_ok")) and not report_rec.get("llm_violations")

    agree = sum(verdict(old_recs[i]) == verdict(new_recs[i]) for i in common)
    old_v = sum(bool(old_recs[i].get("llm_violations")) for i in common)
    new_v = sum(bool(new_recs[i].get("llm_violations")) for i in common)
    result = {
        "old": {"path": str(args.old), "metrics": metrics(old)},
        "new": {"path": str(args.new), "metrics": metrics(new)},
        "common_items": len(common),
        "verdict_agreement": agree / max(len(common), 1),
        "old_violations": old_v,
        "new_violations": new_v,
        "disagreement_ids": [i for i in common if verdict(old_recs[i]) != verdict(new_recs[i])],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
