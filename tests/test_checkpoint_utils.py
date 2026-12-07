import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "checkpoint_utils", ROOT / "autodl" / "checkpoint_utils.py"
)
checkpoint_utils = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(checkpoint_utils)


class CheckpointUtilsTest(unittest.TestCase):
    def test_find_latest_checkpoint(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "checkpoint-1000").mkdir()
            (root / "checkpoint-2000").mkdir()
            (root / "checkpoint-1000" / "trainer_state.json").write_text("{}")
            (root / "checkpoint-2000" / "trainer_state.json").write_text("{}")
            (root / "checkpoint-invalid").mkdir()
            (root / "checkpoint-3000").mkdir()
            (root / "checkpoint-3000" / "adapter_model.safetensors").write_text("partial")
            self.assertEqual(
                checkpoint_utils.find_latest_checkpoint(str(root)),
                str(root / "checkpoint-2000"),
            )

    def test_find_latest_checkpoint_empty(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertIsNone(checkpoint_utils.find_latest_checkpoint(td))


if __name__ == "__main__":
    unittest.main()
