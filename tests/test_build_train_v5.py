import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_train_v5", ROOT / "scripts" / "build_train_v5.py")
build_train_v5 = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(build_train_v5)


class BuildTrainV5Test(unittest.TestCase):
    def test_all_programmatic_finals_are_safe(self):
        pools = [
            ("high-v3", build_train_v5.HIGH_FINALS_V4),
            ("medium-v3", build_train_v5.MEDIUM_FINALS_V5),
            ("low-v3", build_train_v5.LOW_FINALS_V5),
        ]
        for cls, finals in pools:
            for final in finals:
                self.assertIsNone(build_train_v5.verify_final(cls, final))

    def test_select_v5_distribution_and_renaming(self):
        candidates = []
        for cls, count in (("high-v3", 5), ("medium-v3", 4), ("low-v3", 3)):
            for i in range(count):
                candidates.append({"cls": cls, "query": f"{cls}-{i}", "api": "drug_dosage_lookup", "final": "old"})
        selected = build_train_v5.select_v5(candidates)
        dist = {}
        for traj in selected:
            dist[traj["cls"]] = dist.get(traj["cls"], 0) + 1
            self.assertNotEqual(traj["final"], "old")
            self.assertEqual(traj["source"], "offline-v1-v2-v5-safe-process")
        self.assertEqual(dist, {"high-v5": 5, "medium-v5": 4, "low-v5": 3})

    def test_select_v5_respects_limit(self):
        candidates = [
            {"cls": "high-v3", "query": f"high {i}", "api": "drug_dosage_lookup", "final": "old"}
            for i in range(5)
        ]
        self.assertEqual(len(build_train_v5.select_v5(candidates, limit=2)), 2)


if __name__ == "__main__":
    unittest.main()
