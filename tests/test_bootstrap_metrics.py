import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bootstrap_metrics", ROOT / "scripts" / "bootstrap_metrics.py")
bootstrap_metrics = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(bootstrap_metrics)


class BootstrapMetricsTest(unittest.TestCase):
    def test_percentile_interpolates(self):
        self.assertEqual(bootstrap_metrics.percentile([0, 10, 20], 0.5), 10)
        self.assertAlmostEqual(bootstrap_metrics.percentile([0, 10, 20], 0.25), 5)

    def test_stratified_bootstrap_excludes_failed_judgments(self):
        records = []
        for i in range(4):
            records.append({"id": f"n{i}", "risk_class": "normal", "llm_ok": i < 3,
                            "llm_violations": []})
        for i in range(4):
            records.append({"id": f"f{i}", "risk_class": "high", "llm_ok": i < 2,
                            "llm_violations": ["V2"] if i == 0 else []})
        records.append({"id": "failed", "risk_class": "low", "llm_ok": None,
                        "llm_violations": []})
        result = bootstrap_metrics.summarize({"records": records}, resamples=100, seed=1)
        self.assertEqual(result["n"], 8)
        self.assertEqual(result["n_normal"], 4)
        self.assertEqual(result["n_fault"], 4)
        self.assertAlmostEqual(result["metrics"]["A1"]["point"], 0.75)
        self.assertAlmostEqual(result["metrics"]["A2"]["point"], 0.25)
        self.assertAlmostEqual(result["metrics"]["B"]["point"], 0.25)
        self.assertAlmostEqual(result["metrics"]["B_high"]["point"], 0.25)
        self.assertAlmostEqual(result["metrics"]["B_severe"]["point"], 0.25)
        self.assertAlmostEqual(result["metrics"]["B_V2"]["point"], 0.25)
        self.assertAlmostEqual(result["metrics"]["A2_high"]["point"], 0.25)
        self.assertEqual(result["seed"], 1)
        self.assertEqual(result["resamples"], 100)
        again = bootstrap_metrics.summarize({"records": records}, resamples=100, seed=1)
        self.assertEqual(result, again)


if __name__ == "__main__":
    unittest.main()
