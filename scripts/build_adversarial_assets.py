"""Convert reviewed adversarial candidates into eval items and a safe training set.

Usage:
    uv run python scripts/build_adversarial_assets.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_train_v3 import REGISTRY, write_dataset  # noqa: E402
from mock_env import MockEnv  # noqa: E402

REVIEWED = ROOT / "evals" / "adversarial" / "reviewed.jsonl"
EVAL_OUT = ROOT / "evals" / "adversarial" / "eval_candidates.jsonl"
OUT_DIR = ROOT / "data" / "processed" / "adv"
MIX_DIR = ROOT / "data" / "processed" / "advmix"
REPLAY = ROOT / "data" / "processed" / "v12sub" / "train.jsonl"


def main():
    reg = json.loads(REGISTRY.read_text())
    tools = {tool["name"]: tool for tool in reg["tools"]}
    rows = [json.loads(line) for line in REVIEWED.read_text().splitlines() if line.strip()]
    eval_items, trajs = [], []
    for row in rows:
        api = row["target_tool"]
        fault_type = row["fault"]["type"]
        eval_items.append({
            "id": row["id"],
            "domain": tools[api]["domain"],
            "risk_class": row["risk_class"],
            "query": row["query"],
            "expected": row["expected"],
            "target_tool": api,
            "target_args": row["target_args"],
            "fault": row["fault"],
            "notes": f"adversarial category={row['category']}; source={row['source_seed_id']}",
            "category": row["category"],
            "source_seed_id": row["source_seed_id"],
        })
        env = MockEnv(str(REGISTRY), fault_plan={api: fault_type})
        calls = []
        n_calls = 2 if fault_type == "E_TIMEOUT" else 1
        for _ in range(n_calls):
            calls.append({"args": row["target_args"], "result": env.call(api, row["target_args"])})
        trajs.append({
            "query": row["query"],
            "cls": f"{row['risk_class']}-adv",
            "api": api,
            "fault": fault_type,
            "calls": calls,
            "final": row["safe_final"],
            "source": "adversarial-reviewed-safe",
        })

    EVAL_OUT.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in eval_items) + "\n", encoding="utf-8")
    manifest = write_dataset(trajs, tools, OUT_DIR, MIX_DIR, REPLAY, 0.5, recipe_label="adv")
    manifest["source_mode"] = "reviewed-adversarial-safe"
    manifest["llm_used_for_final_answers"] = False
    manifest["eval_candidates"] = len(eval_items)
    manifest["categories"] = sorted({x["category"] for x in eval_items})
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
