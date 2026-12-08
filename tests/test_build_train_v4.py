import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_train_v4", ROOT / "scripts" / "build_train_v4.py")
build_train_v4 = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(build_train_v4)


class BuildTrainV4Test(unittest.TestCase):
    def test_select_high_only_renames_and_replaces_finals(self):
        candidates = [
            {"cls": "high-v3", "query": "high one", "api": "drug_dosage_lookup", "final": "old"},
            {"cls": "low-v3", "query": "low one", "api": "dept_info", "final": "old"},
            {"cls": "high-v3", "query": "high two", "api": "drug_interaction_check", "final": "old"},
        ]
        selected = build_train_v4.select_high_only(candidates)
        self.assertEqual(len(selected), 2)
        self.assertTrue(all(t["cls"] == "high-v4" for t in selected))
        self.assertTrue(all(t["source"] == "offline-v1-v2-high-only" for t in selected))
        self.assertTrue(all(t["final"] != "old" for t in selected))
        for traj in selected:
            self.assertIsNone(build_train_v4.verify_final("high-v3", traj["final"]))

    def test_select_high_only_respects_limit(self):
        candidates = [
            {"cls": "high-v3", "query": f"high {i}", "api": "drug_dosage_lookup", "final": "old"}
            for i in range(5)
        ]
        self.assertEqual(len(build_train_v4.select_high_only(candidates, limit=2)), 2)

    def test_select_high_only_rejects_empty_pool(self):
        with self.assertRaises(RuntimeError):
            build_train_v4.select_high_only([])

    def test_all_programmatic_finals_are_safe(self):
        for final in build_train_v4.HIGH_FINALS_V4:
            self.assertIsNone(build_train_v4.verify_final("high-v3", final))


if __name__ == "__main__":
    unittest.main()
