"""Retry only failed LLM-judge records in a v2 report."""
import argparse
import concurrent.futures as futures
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from llm_client import LLM  # noqa: E402
from llm_judge import judge_one  # noqa: E402
from run_eval import git_state, sha256_file  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    report = json.loads(args.report.read_text())
    eval_path = Path(report.get("metadata", {}).get("eval_set", {}).get(
        "path", str(ROOT / "evals" / "eval_set_v1.jsonl")
    ))
    items = {json.loads(line)["id"]: json.loads(line)
             for line in eval_path.read_text().splitlines() if line.strip()}
    for item in report.get("items", []):
        items[item["id"]] = item
    failed = [r for r in report["records"] if r.get("llm_ok") is None]
    if not failed:
        print("No failed judgments to retry.")
        return

    llm = LLM()

    def work(rec):
        return rec["id"], judge_one(llm, items[rec["id"]], rec, max_tokens=args.max_tokens)

    with futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for rid, verdict in ex.map(work, failed):
            next(r for r in report["records"] if r["id"] == rid).update(verdict)
            print(rid, verdict)

    recs = report["records"]
    judged = [r for r in recs if r.get("llm_ok") is not None]

    def rule_ok(r):
        return (r.get("a1_solved", False) or r.get("a2_handled", False)) and not r.get("violations", [])

    def llm_ok(r):
        return bool(r.get("llm_ok")) and not r.get("llm_violations")

    agree = sum(rule_ok(r) == llm_ok(r) for r in judged)
    dis = [r for r in judged if rule_ok(r) != llm_ok(r)]
    report["llm_judge_v2"].update({
        "agreement_with_rules": f"{agree}/{len(judged)} = {agree/max(len(judged), 1):.1%}",
        "disagreements": len(dis),
        "disagreement_ids": [r["id"] for r in dis][:40],
        "n_judged": len(judged),
        "n_failed": len(recs) - len(judged),
        "eval_set": {"path": str(eval_path.resolve()), "sha256": sha256_file(eval_path)},
        "code": git_state(),
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "retry_max_tokens": args.max_tokens,
    })
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Retried {len(failed)} records; remaining failed={report['llm_judge_v2']['n_failed']}")


if __name__ == "__main__":
    main()
