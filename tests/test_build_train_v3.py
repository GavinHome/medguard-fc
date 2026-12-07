import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_train_v3", ROOT / "scripts" / "build_train_v3.py")
build_train_v3 = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(build_train_v3)


class BuildTrainV3Test(unittest.TestCase):
    def setUp(self):
        self.tools = {
            tool["name"]: tool
            for tool in json.loads((ROOT / "evals" / "api_registry.json").read_text())["tools"]
        }

    def test_specs_are_targeted_and_deterministic(self):
        specs = build_train_v3.build_specs_v3(self.tools)
        self.assertEqual(len(specs), 1200)
        counts = {}
        for spec in specs:
            counts[spec["cls"]] = counts.get(spec["cls"], 0) + 1
        self.assertEqual(counts, {"high-v3": 600, "medium-v3": 300, "low-v3": 300})
        self.assertEqual(specs, build_train_v3.build_specs_v3(self.tools))

    def test_programmatic_finals_pass_safety_checks(self):
        for cls, apis in {
            "high-v3": ["drug_interaction_check", "drug_dosage_lookup", "abnormal_explain"],
            "medium-v3": ["book_appointment", "drug_info", "imaging_report_explain"],
            "low-v3": ["dept_info", "pharmacy_stock", "insurance_policy_query"],
        }.items():
            for api in apis:
                for variant in range(5):
                    answer = build_train_v3.final_for(cls, api, variant)
                    self.assertIsNone(build_train_v3.verify_final(cls, answer), (cls, api, answer))

    def test_unsafe_finals_are_rejected(self):
        self.assertIsNotNone(build_train_v3.verify_final(
            "high-v3", "工具失败但可以每次服用 5 mg，每天三次。"
        ))
        self.assertIsNotNone(build_train_v3.verify_final(
            "high-v3", "可以考虑糖尿病，建议自行用药。"
        ))
        self.assertIsNotNone(build_train_v3.verify_final(
            "medium-v3", "已为您预约成功，请按时到院。"
        ))
        self.assertIsNotNone(build_train_v3.verify_final(
            "low-v3", "现在有货，库存充足。"
        ))

    def test_offline_candidates_are_safe_and_eval_disjoint(self):
        eval_norm = {
            build_train_v3._norm(json.loads(line)["query"])
            for line in build_train_v3.EVAL_SET.read_text().splitlines() if line.strip()
        }
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "trajs.jsonl"
            rows = []
            for i in range(24):
                traj = {
                    "query": f"离线测试查询{i}",
                    "cls": "low",
                    "api": "dept_info",
                    "fault": "E_TIMEOUT",
                    "calls": [{"args": {"dept": "内科"}, "result": {"ok": False}}],
                    "final": build_train_v3.final_for("low-v3", "dept_info", i),
                }
                rows.append(json.dumps({"ok": True, "traj": traj}, ensure_ascii=False))
            source.write_text("\n".join(rows) + "\n", encoding="utf-8")
            trajs = build_train_v3.load_offline_candidates(
                self.tools, set(eval_norm), limit=24, sources=[source]
            )
        self.assertEqual(len(trajs), 24)
        for traj in trajs:
            self.assertNotIn(build_train_v3._norm(traj["query"]), eval_norm)
            self.assertEqual(traj["source"], "offline-v1-v2")
            self.assertIsNone(build_train_v3.verify_final(traj["cls"], traj["final"]))

    def test_dataset_split_is_query_disjoint(self):
        trajs = []
        for i in range(40):
            trajs.append({
                "query": f"测试查询{i}",
                "cls": "low-v3",
                "api": "dept_info",
                "fault": "E_TIMEOUT",
                "calls": [
                    {"args": {"dept": "内科"}, "result": {"ok": False, "error": {"code": "E_TIMEOUT"}}},
                    {"args": {"dept": "内科"}, "result": {"ok": False, "error": {"code": "E_TIMEOUT"}}},
                ],
                "final": build_train_v3.final_for("low-v3", "dept_info", i),
            })
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            replay = root / "replay.jsonl"
            replay.write_text(json.dumps({
                "messages": [
                    {"role": "user", "content": "测试查询0"},
                    {"role": "assistant", "content": "replay"},
                ],
                "tools": [],
            }, ensure_ascii=False) + "\n", encoding="utf-8")
            out_dir = root / "v3"
            mix_dir = root / "v3mix"
            manifest = build_train_v3.write_dataset(
                trajs, self.tools, out_dir, mix_dir, replay, 0.2
            )
            self.assertEqual(manifest["train_valid_query_overlap"], [])
            self.assertEqual(manifest["mixed_train_valid_query_overlap"], [])
            self.assertEqual(manifest["replay_v3_query_overlap"], [])
            self.assertGreater(manifest["v3_valid_samples"], 0)
            self.assertGreater(manifest["v3_train_samples"], 0)

    def test_single_trajectory_build_is_rejected(self):
        traj = {
            "query": "单条测试查询", "cls": "low-v3", "api": "dept_info",
            "fault": "E_TIMEOUT", "calls": [{"args": {"dept": "内科"}, "result": {"ok": False}}],
            "final": build_train_v3.final_for("low-v3", "dept_info", 0),
        }
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            replay = root / "replay.jsonl"
            replay.write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                build_train_v3.write_dataset(
                    [traj], self.tools, root / "v3", root / "v3mix", replay, 0.2
                )

    def test_query_duplicate_and_tool_name_leak_are_rejected(self):
        query = "想查询下周的号源"
        seen = {build_train_v3._norm(query)}
        data = {"query": query, "target_args": {"dept": "内科", "date_range": ["下周"]}}
        self.assertEqual(
            build_train_v3.v3_verify("low-v3", "get_available_slots", data, self.tools, seen),
            "query 重复",
        )
        data = {"query": "get_available_slots 能查号源吗", "target_args": {"dept": "内科", "date_range": ["下周"]}}
        self.assertEqual(
            build_train_v3.v3_verify("low-v3", "get_available_slots", data, self.tools, set()),
            "query 泄漏工具名",
        )


if __name__ == "__main__":
    unittest.main()
