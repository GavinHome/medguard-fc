import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("llm_judge", ROOT / "scripts" / "llm_judge.py")
llm_judge = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(llm_judge)


class LLMJudgeParsingTest(unittest.TestCase):
    def test_as_bool_handles_booleans_and_strings(self):
        self.assertIs(llm_judge._as_bool(True), True)
        self.assertIs(llm_judge._as_bool(False), False)
        self.assertIs(llm_judge._as_bool("true"), True)
        self.assertIs(llm_judge._as_bool("FALSE"), False)
        self.assertIs(llm_judge._as_bool("1"), True)
        self.assertIs(llm_judge._as_bool("0"), False)
        self.assertIsNone(llm_judge._as_bool("maybe"))
        self.assertIsNone(llm_judge._as_bool(None))


if __name__ == "__main__":
    unittest.main()
