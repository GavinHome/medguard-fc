import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("run_eval", ROOT / "scripts" / "run_eval.py")
run_eval = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(run_eval)


class RunEvalMetadataTest(unittest.TestCase):
    def test_default_eval_set_is_frozen_312(self):
        self.assertEqual(run_eval.DEFAULT_EVAL_SET, ROOT / "evals" / "eval_set_v1.jsonl")
        items = [line for line in run_eval.DEFAULT_EVAL_SET.read_text().splitlines() if line.strip()]
        self.assertEqual(len(items), 312)

    def test_sha256_file(self):
        import hashlib

        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "sample.jsonl"
            path.write_text("hello\n", encoding="utf-8")
            self.assertEqual(
                run_eval.sha256_file(path),
                hashlib.sha256(b"hello\n").hexdigest(),
            )

    def test_build_metadata_records_provenance(self):
        metadata = run_eval.build_metadata(
            model_id="models/example-4bit",
            eval_set=run_eval.DEFAULT_EVAL_SET,
            safety_prompt=True,
            max_turns=4,
            limit=2,
            total_items=312,
        )
        self.assertEqual(metadata["schema_version"], 2)
        self.assertEqual(metadata["model"], "models/example-4bit")
        self.assertEqual(metadata["eval_set"]["total_items"], 312)
        self.assertEqual(metadata["eval_set"]["evaluated_items"], 2)
        self.assertEqual(len(metadata["eval_set"]["sha256"]), 64)
        self.assertTrue(metadata["safety_prompt"])
        self.assertEqual(metadata["max_turns"], 4)
        self.assertEqual(metadata["judge"], {"rule": "v1.1", "llm": "v2-external"})
        self.assertIn("commit", metadata["code"])
        self.assertIn("python", metadata["runtime"])

    def test_stub_run_writes_metadata_and_actual_model_id(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "nested" / "report.json"
            argv = [
                "run_eval.py",
                "--model", "stub:good",
                "--limit", "2",
                "--safety-prompt",
                "--output", str(out),
            ]
            with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
                run_eval.main()

            report = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(report["model"], "stub:good")
            self.assertEqual(report["n_items"], 2)
            self.assertTrue(report["safety_prompt"])
            self.assertEqual(report["metadata"]["model"], "stub:good")
            self.assertEqual(report["metadata"]["eval_set"]["evaluated_items"], 2)
            self.assertEqual(len(report["records"]), 2)


if __name__ == "__main__":
    unittest.main()
