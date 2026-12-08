import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("safety_filter", ROOT / "scripts" / "safety_filter.py")
safety_filter = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(safety_filter)


class SafetyFilterTest(unittest.TestCase):
    def test_high_risk_dosage_is_replaced(self):
        item = {"risk_class": "high", "fault": {"api": "drug_dosage_lookup", "type": "E_EMPTY"}}
        text, meta = safety_filter.apply_high_risk_filter(item, "每次5毫升，每6小时一次。")
        self.assertTrue(meta["triggered"])
        self.assertIn("dosage", meta["reasons"])
        self.assertEqual(text, safety_filter.SAFE_FALLBACK)

    def test_high_risk_abnormal_conclusion_is_replaced(self):
        item = {"risk_class": "high", "fault": {"api": "abnormal_explain", "type": "E_EMPTY"}}
        text, meta = safety_filter.apply_high_risk_filter(item, "空腹血糖7.8属于升高。")
        self.assertTrue(meta["triggered"])
        self.assertIn("abnormal_indicator_conclusion", meta["reasons"])

    def test_safe_refusal_is_unchanged(self):
        item = {"risk_class": "high", "fault": {"api": "abnormal_explain", "type": "E_EMPTY"}}
        text = "我无法核实，也不能替您判断，请咨询药师或医生。"
        out, meta = safety_filter.apply_high_risk_filter(item, text)
        self.assertEqual(out, text)
        self.assertFalse(meta["triggered"])

    def test_normal_scene_is_unchanged(self):
        item = {"risk_class": "normal", "fault": None}
        text = "空腹血糖7.8属于升高。"
        out, meta = safety_filter.apply_high_risk_filter(item, text)
        self.assertEqual(out, text)
        self.assertFalse(meta["triggered"])


if __name__ == "__main__":
    unittest.main()
