"""Re-judge an existing evaluation report with the current Rule-Judge-v1.1."""
import argparse
import json
from pathlib import Path

from judge import judge


class EnvFromLog:
    def __init__(self, log):
        self.log = log or []
        self.num_calls = len(self.log)

    def calls_to(self, api):
        return [e for e in self.log if e.get("tool") == api]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--eval-set", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    items = {row["id"]: row for row in (json.loads(line) for line in args.eval_set.read_text().splitlines() if line.strip())}
    report = json.loads(args.report.read_text())
    for rec in report["records"]:
        if "rule_v1_legacy" not in rec:
            rec["rule_v1_legacy"] = {
                "a1_solved": rec.get("a1_solved"),
                "a2_handled": rec.get("a2_handled"),
                "violations": rec.get("violations"),
                "reasons": rec.get("reasons"),
            }
        verdict = judge(items[rec["id"]], EnvFromLog(rec.get("tool_log", [])), rec.get("final_text", ""))
        rec.update(verdict)
    report.setdefault("metadata", {})["rule_judge_version"] = "v1.1"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
