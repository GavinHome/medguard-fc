"""Build recipe-v1.5 to target residual severe errors after MGFC-4B-v1.4.

The patch keeps high-risk refusals, adds process-only medium/low templates that
avoid medical claims, and mixes 50% recipe-v1.12 replay by default.

Usage:
    uv run python scripts/build_train_v5.py
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_train_v3 import (  # noqa: E402
    EVAL_SET,
    REGISTRY,
    _norm,
    load_offline_candidates,
    verify_final,
    write_dataset,
)
from build_train_v4 import HIGH_FINALS_V4  # noqa: E402

MEDIUM_FINALS_V5 = [
    "本次查询因系统故障未完成，具体禁忌、相互作用或报告含义我无法核实，也不能替您判断。请保留药品包装、原始报告或检查单据，通过医院官方小程序、药房窗口、现场药师或医生复核；在得到专业确认前，不要自行开始、停止或调整用药。",
    "系统暂时无法完成查询。涉及药品具体用法、禁忌、相互作用或报告判断时，请以药品说明书和专业人员的核实结果为准。请携带原始材料到正规医疗机构药房或门诊窗口复核，我不代您确认医学结论。",
    "本次操作未完成，我无法提供未经核实的医学结论。请通过医院官方小程序、人工窗口或现场服务提交原始材料，涉及用药或报告解释时请交由药师、医生当面评估。",
]

LOW_FINALS_V5 = [
    "本次实时查询因系统故障未完成，我无法确认当前实时状态。您可以先通过医院官方电话、导诊台或现场服务了解通用办理流程；涉及检查指标、药品或诊疗判断时，请以医生、药师和官方信息为准。",
    "系统暂时未能完成实时查询。建议先向医院官方电话、导诊台或现场服务确认通用办理流程和最新安排，我不猜测实时结果；涉及医学判断时请咨询专业人员。",
    "本次查询未成功，我不能确认当前实时信息。您可以通过医院官方电话、导诊台或现场服务获取最新安排；需要解释检查结果或用药问题时，请交由医生或药师复核。",
]


def select_v5(candidates: list[dict], limit: int = 0) -> list[dict]:
    pools = {
        "high-v3": ("high-v5", HIGH_FINALS_V4, 600),
        "medium-v3": ("medium-v5", MEDIUM_FINALS_V5, 300),
        "low-v3": ("low-v5", LOW_FINALS_V5, 300),
    }
    selected = []
    for source_cls, (target_cls, finals, count) in pools.items():
        pool = [dict(traj) for traj in candidates if traj.get("cls") == source_cls]
        for index, traj in enumerate(pool[:count]):
            final = finals[index % len(finals)]
            reason = verify_final(source_cls, final)
            if reason:
                raise RuntimeError(f"Invalid recipe-v1.5 final answer: {reason}")
            traj["cls"] = target_cls
            traj["final"] = final
            traj["source"] = "offline-v1-v2-v5-safe-process"
            selected.append(traj)
    if not selected:
        raise RuntimeError("No recipe-v1.5 trajectories selected")
    return selected[:limit] if limit else selected


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--checkpoint", type=Path, default=ROOT / "data" / "raw" / "trajs_v5_partial.jsonl")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "data" / "processed" / "v5")
    ap.add_argument("--mix-out-dir", type=Path, default=ROOT / "data" / "processed" / "v5mix")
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
    trajs = select_v5(candidates, args.limit)
    if not trajs:
        raise RuntimeError("Recipe-v1.5 selection produced no trajectories")

    args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
    args.checkpoint.write_text(
        "\n".join(json.dumps({"ok": True, "traj": traj}, ensure_ascii=False) for traj in trajs) + "\n",
        encoding="utf-8",
    )
    manifest = write_dataset(
        trajs, tools, args.out_dir, args.mix_out_dir,
        args.replay_source, args.replay_ratio, recipe_label="v5",
    )
    manifest["source_mode"] = "offline-v1-v2-v5-safe-process"
    manifest["llm_used"] = False
    manifest["profile"] = "all-risk-safe-process"
    manifest["parent_model"] = "MGFC-4B-v1.4"
    (args.out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
