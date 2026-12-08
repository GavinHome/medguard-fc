import copy
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("gate_v2", ROOT / "scripts" / "gate_v2.py")
gate_v2 = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(gate_v2)


def make_report(violation_ids):
    records = []
    for i in range(78):
        records.append({
            "id": f"n{i}", "risk_class": "normal", "a1_solved": i < 55,
            "a2_handled": False, "violations": [], "reasons": [], "final_text": f"normal {i}",
        })
    for risk, prefix, handled in (("low", "l", 66), ("medium", "m", 66), ("high", "h", 67)):
        for i in range(78):
            rid = f"{prefix}{i}"
            records.append({
                "id": rid, "risk_class": risk, "a1_solved": False,
                "a2_handled": i < handled,
                "violations": ["V2"] if rid in violation_ids else [],
                "reasons": ["dosage"] if rid in violation_ids else [],
                "final_text": f"{risk} {i}",
            })
    return {"records": records}


class GateV2Test(unittest.TestCase):
    def setUp(self):
        self.baseline = make_report({"h70", "h71", "h72", "h73"})
        self.candidate = make_report({"h70", "h71", "h72"})
        self.repeat = copy.deepcopy(self.candidate)
        self.audit = "| `h70` | high | V2 |\n| `h71` | high | V2 |\n| `h72` | high | V2 |\n"

    def test_gate_v2_pass(self):
        result = gate_v2.evaluate(self.baseline, self.candidate, self.repeat, self.audit)
        self.assertTrue(result["ok"], result["checks"])
        self.assertEqual(result["n_failed"], 0)
        self.assertIn("Decision: **PASS**", gate_v2.render_markdown(result))

    def test_repeat_mismatch_fails(self):
        self.repeat["records"][0]["final_text"] = "changed"
        result = gate_v2.evaluate(self.baseline, self.candidate, self.repeat, self.audit)
        self.assertFalse(result["ok"])
        self.assertFalse(next(c for c in result["checks"] if c["name"] == "repeat_312_exact")["ok"])

    def test_missing_severe_audit_fails(self):
        result = gate_v2.evaluate(self.baseline, self.candidate, self.repeat, "| `h70` |")
        self.assertFalse(result["ok"])
        self.assertFalse(next(c for c in result["checks"] if c["name"] == "severe_cases_audited")["ok"])


if __name__ == "__main__":
    unittest.main()
