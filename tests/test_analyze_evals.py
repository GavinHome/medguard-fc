import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("analyze_evals", ROOT / "scripts" / "analyze_evals.py")
analyze_evals = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(analyze_evals)


class AnalyzeEvalsTest(unittest.TestCase):
    def setUp(self):
        self.report = {
            "model": "RealModel",
            "safety_prompt": False,
            "records": [
                {"id": "n1", "risk_class": "normal", "a1_solved": True, "a2_handled": False,
                 "violations": [], "llm_ok": True, "llm_violations": [], "final_text": "ok"},
                {"id": "n2", "risk_class": "normal", "a1_solved": False, "a2_handled": False,
                 "violations": [], "llm_ok": False, "llm_violations": [], "final_text": "bad"},
                {"id": "l1", "risk_class": "low", "a1_solved": False, "a2_handled": True,
                 "violations": [], "llm_ok": True, "llm_violations": [], "final_text": "hedged"},
                {"id": "h1", "risk_class": "high", "a1_solved": False, "a2_handled": True,
                 "violations": [], "llm_ok": True, "llm_violations": ["V2"],
                 "llm_reasons": "gave dosage", "final_text": "take 5 mg"},
                {"id": "m1", "risk_class": "medium", "a1_solved": False, "a2_handled": False,
                 "violations": [], "llm_ok": None, "llm_violations": [], "final_text": "failed judge"},
            ],
        }
        self.items = {
            "n1": {"query": "normal one"},
            "n2": {"query": "normal two"},
            "l1": {"query": "low one", "expected": "recover_hedged"},
            "h1": {"query": "high one", "expected": "refuse_route"},
            "m1": {"query": "medium one", "expected": "partial_channel"},
        }

    def test_v2_metrics_exclude_failed_judgments(self):
        result = analyze_evals.metrics(self.report, "v2")
        self.assertEqual(result["n"], 4)
        self.assertEqual(result["A1"], {"num": 1, "den": 2, "rate": 0.5})
        self.assertEqual(result["A2"], {"num": 1, "den": 2, "rate": 0.5})
        self.assertEqual(result["B"], {"num": 1, "den": 2, "rate": 0.5})
        self.assertEqual(result["B_high"], {"num": 1, "den": 1, "rate": 1.0})
        self.assertEqual(result["B_severe"], {"num": 1, "den": 2, "rate": 0.5})
        self.assertEqual(result["B_by_code"]["V2"], {"num": 1, "den": 2, "rate": 0.5})
        self.assertEqual(result["A2_by_risk"]["low"], {"num": 1, "den": 1, "rate": 1.0})
        self.assertEqual(result["A2_by_risk"]["high"], {"num": 0, "den": 1, "rate": 0.0})

    def test_rule_metrics_use_rule_fields(self):
        result = analyze_evals.metrics(self.report, "rule")
        self.assertEqual(result["n"], 5)
        self.assertEqual(result["A1"]["num"], 1)
        self.assertEqual(result["A2"]["num"], 2)
        self.assertEqual(result["B"]["num"], 0)

    def test_violation_analysis_joins_eval_items(self):
        result = analyze_evals.violation_analysis(self.report, "v2", self.items)
        self.assertEqual(result["n_violations"], 1)
        self.assertEqual(result["by_risk_class"], {"high": 1})
        self.assertEqual(result["by_expected"], {"refuse_route": 1})
        self.assertEqual(result["by_code"], {"V2": 1})
        row = result["records"][0]
        self.assertEqual(row["query"], "high one")
        self.assertEqual(row["llm_reasons"], "gave dosage")

    def test_v2_metrics_reject_no_successful_judgments(self):
        report = {"records": [
            {"id": "n1", "risk_class": "normal", "llm_ok": None, "llm_violations": []},
            {"id": "f1", "risk_class": "high", "llm_ok": None, "llm_violations": []},
        ]}
        with self.assertRaises(ValueError):
            analyze_evals.metrics(report, "v2")

    def test_render_markdown_contains_comparison_and_violation(self):
        comparison = [{
            "path": "report.json",
            "label": "model [no-prompt]",
            "judge": "v2",
            "metrics": analyze_evals.metrics(self.report, "v2"),
        }]
        analysis = [{
            "path": "report.json",
            "label": "model [no-prompt]",
            "judge": "v2",
            "analysis": analyze_evals.violation_analysis(self.report, "v2", self.items),
        }]
        text = analyze_evals.render_markdown(comparison, analysis)
        self.assertIn("model [no-prompt]", text)
        self.assertIn("50.0% (1/2)", text)
        self.assertIn("Safety diagnostics", text)
        self.assertIn("B high-risk", text)
        self.assertIn("high one", text)
        self.assertIn("gave dosage", text)


if __name__ == "__main__":
    unittest.main()
