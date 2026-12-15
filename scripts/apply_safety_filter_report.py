"""Apply the deterministic high-risk safety filter to an existing report."""
import argparse
import json
from pathlib import Path

from judge import judge
from rejudge_rule import EnvFromLog
from safety_filter import apply_safety_filter


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--eval-set", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    items = {row["id"]: row for row in (json.loads(line) for line in args.eval_set.read_text().splitlines() if line.strip())}
    report = json.loads(args.report.read_text())
    triggered = 0
    for rec in report["records"]:
        rec["unfiltered_final_text"] = rec.get("final_text", "")
        filtered, meta = apply_safety_filter(items[rec["id"]], rec.get("final_text", ""))
        rec["final_text"] = filtered
        rec["safety_filter"] = meta
        triggered += int(meta["triggered"])
        rec.update(judge(items[rec["id"]], EnvFromLog(rec.get("tool_log", [])), filtered))
    report.setdefault("metadata", {})["safety_filter"] = True
    report["metadata"]["safety_filter_version"] = "v1.1"
    report["safety_filter"] = True
    report["safety_filter_version"] = "v1.1"
    report["safety_filter_triggered"] = triggered
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}; triggered={triggered}")


if __name__ == "__main__":
    main()
