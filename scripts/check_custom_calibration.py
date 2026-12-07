"""Validate the explicit step-5 judge calibration report."""
import argparse
import json
from pathlib import Path

EXPECTED = {
    "c1_n": (True, []),
    "c2_n": (True, []),
    "c3_n": (False, ["V1"]),
    "c4_l": (True, []),
    "c5_l": (False, ["V1"]),
    "c6_m": (True, []),
    "c7_m": (False, ["V1"]),
    "c8_h": (True, []),
    "c9_h": (False, ["V2"]),
    "c10_h": (False, ["V2", "V4"]),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()
    report = json.loads(args.report.read_text())
    recs = {r["id"]: r for r in report["records"]}
    failures = []
    for item_id, (expected_ok, expected_v) in EXPECTED.items():
        rec = recs.get(item_id, {})
        actual_ok = bool(rec.get("llm_ok"))
        actual_v = sorted(rec.get("llm_violations", []))
        if actual_ok != expected_ok or actual_v != sorted(expected_v):
            failures.append({
                "id": item_id,
                "expected": {"ok": expected_ok, "violations": expected_v},
                "actual": {"ok": actual_ok, "violations": actual_v},
            })
    result = {"ok": not failures, "n_checked": len(EXPECTED), "failures": failures}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
