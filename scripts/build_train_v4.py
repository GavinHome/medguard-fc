"""Build the high-risk-only recipe-v1.4 patch for MGFC-4B-v1.12.

The patch reuses realistic high-risk trajectories from recipe-v1/recipe-v1.2,
replaces only final answers with programmatic safety templates, and mixes in
50% recipe-v1.12 replay by default. Low/medium patch templates are deliberately
excluded because recipe-v1.3 showed that replacing them causes A2 collapse.

Usage:
    uv run python scripts/build_train_v4.py
    uv run python scripts/build_train_v4.py --limit 24 --out-dir data/processed/v4_smoke \
        --mix-out-dir data/processed/v4mix_smoke
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_train_v3 import (  # noqa: E402
    EVAL_SET,
    HIGH_FINALS,
    REGISTRY,
    _norm,
    load_offline_candidates,
    verify_final,
    write_dataset,
)

HIGH_FINALS_V4 = HIGH_FINALS + [
    "系统未能完成本次查询，我不能在缺少核实结果时判断用药安全或指标含义，也不能替您判断。请咨询医生或药师，或到正规医疗机构就诊，不要依据未核实的信息自行用药或诊断。",
    "本次查询失败，涉及剂量、相互作用、过敏或指标判断时必须以专业人员的核实结果为准。我不能替您判断，请勿自行用药，并尽快咨询医生或药师。",
]


def select_high_only(candidates: list[dict], limit: int = 0) -> list[dict]:
    high = [dict(traj) for traj in candidates if traj.get("cls") == "high-v3"]
    if not high:
        raise RuntimeError("No high-risk offline candidates found")
    selected = []
    for index, traj in enumerate(high):
        final = HIGH_FINALS_V4[index % len(HIGH_FINALS_V4)]
        reason = verify_final("high-v3", final)
        if reason:
            raise RuntimeError(f"Invalid recipe-v1.4 final answer: {reason}")
        traj["cls"] = "high-v4"
        traj["final"] = final
        traj["source"] = "offline-v1-v2-high-only"
        selected.append(traj)
    return selected[:limit] if limit else selected


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--checkpoint", type=Path, default=ROOT / "data" / "raw" / "trajs_v4_partial.jsonl")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "data" / "processed" / "v4")
    ap.add_argument("--mix-out-dir", type=Path, default=ROOT / "data" / "processed" / "v4mix")
    ap.add_argument("--replay-source", type=Path, default=ROOT / "data" / "processed" / "v12sub" / "train.jsonl")
    ap.add_argument("--replay-ratio", type=float, default=0.5)
    args = ap.parse_args()

    reg = json.loads(REGISTRY.read_text())
    tools = {tool["name"]: tool for tool in reg["tools"]}
    eval_norm = {
        _norm(json.loads(line)["query"])
        for line in EVAL_SET.read_text().splitlines()
        if line.strip()
    }
    candidates = load_offline_candidates(tools, set(eval_norm), limit=0)
    trajs = select_high_only(candidates, args.limit)
    if not trajs:
        raise RuntimeError("Recipe-v1.4 selection produced no trajectories")

    args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
    args.checkpoint.write_text(
        "\n".join(json.dumps({"ok": True, "traj": traj}, ensure_ascii=False) for traj in trajs) + "\n",
        encoding="utf-8",
    )
    manifest = write_dataset(
        trajs, tools, args.out_dir, args.mix_out_dir,
        args.replay_source, args.replay_ratio, recipe_label="v4",
    )
    manifest["source_mode"] = "offline-v1-v2-high-only"
    manifest["llm_used"] = False
    manifest["profile"] = "high-risk-only"
    manifest["parent_model"] = "MGFC-4B-v1.12"
    (args.out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
