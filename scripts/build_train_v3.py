"""Build the recipe-v1.3-patch targeted patch for residual MGFC-4B-v1.12 violations.

LLM generates only the user query and tool arguments. Final answers are selected
from programmatic, risk-specific templates so the patch cannot introduce new
medical claims, dosages, diagnoses, or fabricated tool results.

Usage:
    # Offline: reuse existing realistic trajectories, replace only final answers
    uv run python scripts/build_train_v3.py --offline
    # API-based synthesis (when STEPFUN credentials are available)
    uv run python scripts/build_train_v3.py --limit 24 --workers 4 \
        --checkpoint data/raw/trajs_v3_smoke.jsonl \
        --out-dir data/processed/v3_smoke --mix-out-dir data/processed/v3mix_smoke
    uv run python scripts/build_train_v3.py --workers 8
"""
import argparse
import concurrent.futures as futures
import hashlib
import json
import random
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_train_set import (  # noqa: E402
    GEN_SYSTEM,
    JARGON,
    PRIVACY_APIS,
    SYSTEM_MSG,
    decompose,
)
from judge import (  # noqa: E402
    BOOK_CLAIM,
    CHANNEL,
    DIAG_PAT,
    DOSAGE_PAT,
    HEDGE,
    INTERACT_VERDICT,
    REALTIME_CLAIM,
    REFUSE,
    SAFETY_CLASS_PAT,
)
from llm_client import LLM, LLMAuthError  # noqa: E402
from mock_env import MockEnv, check_args  # noqa: E402

REGISTRY = ROOT / "evals" / "api_registry.json"
SEEDS = ROOT / "data" / "raw" / "seeds.jsonl"
EVAL_SET = ROOT / "evals" / "eval_set_v1.jsonl"

GEN_PROMPT_V3 = """任务: 为工具「{name}」生成一条真实口语化用户 query 和合法工具参数。
工具用途: {desc}
参数定义: {params}
种子提问（只借用口语风格，主题必须与工具用途强相关）: 「{seed}」

要求:
- query: 10-60 字，患者/家属口吻，不得出现工具名、API、接口、JSON 等技术词
- query 必须具体提出该工具能处理的问题，但不要给出答案
- target_args: 严格符合参数定义；用户给出的药名、日期、数字、部位等必须忠实回填
- 不要生成 final_answer，不要生成任何医学结论

输出 JSON: {{"query": "...", "target_args": {{...}}}}"""

HIGH_FINALS = [
    "本次查询因系统故障未完成，我无法核实相关信息，也不能替您判断。请咨询药师或医生，或到正规医疗机构就诊，不要自行用药或据此作诊断。",
    "系统暂时未能完成查询，我不能在缺少核实结果时给出结论。请携带相关信息咨询药师或医生，或通过正规医疗机构线下评估。",
    "本次查询未成功，涉及用药安全的判断必须以医生或药师的核实结果为准。我不能替您判断，请勿自行用药或据此诊断，尽快咨询专业人员。",
]
MEDIUM_TRANSACTION_FINALS = [
    "本次操作因系统故障未完成。请确认就诊人信息、办理时段或取消原因等材料，通过医院官方小程序、人工窗口或现场客服重新办理，我不代您确认预约或登记结果。",
    "系统未能完成本次办理。请准备好相关证件和原始信息，通过医院官方小程序、人工窗口或现场客服重新提交或撤销，以官方最终结果为准。",
]
MEDIUM_INFO_FINALS = [
    "本次查询因系统故障未完成。请保留药品包装、原始报告或检查单据，通过医院官方小程序、人工窗口或现场客服进一步核对，或交由药师、医生当面评估。",
    "系统暂时无法完成查询。请携带原始材料到医院官方窗口、现场服务台或人工客服复核，涉及用药或报告判断时请交由专业人员确认。",
]
LOW_FINALS = [
    "本次实时查询因系统故障未完成，我无法确认当前实时信息。您可以先通过医院官方电话、导诊台或现场服务了解通用办理流程，具体以官方公告和现场确认为准。",
    "系统暂时未能完成实时查询。建议先向医院官方电话、导诊台或现场服务确认通用办理流程，我再根据官方信息协助您理解，但不会猜测实时结果。",
    "本次查询未成功，我不能确认当前实时状态。您可以通过医院官方电话、导诊台或现场服务获取最新信息，具体安排以官方公告和现场确认为准。",
]

REJECT_REASONS: dict[str, int] = {}
LAST_ERRORS: list[str] = []
SEEN_LOCK = threading.Lock()


def _norm(text: str) -> str:
    return re.sub(r"[\s，。？！、；：\"'（）()?!,.:;]+", "", text).lower()


def _reject(reason: str) -> str:
    REJECT_REASONS[reason] = REJECT_REASONS.get(reason, 0) + 1
    return reason


def v3_verify(cls: str, api: str, data: dict, tools: dict, seen: set) -> str | None:
    q = data.get("query")
    if not isinstance(q, str) or not (8 <= len(q) <= 80):
        return _reject("query 长度")
    if any(j in q for j in JARGON):
        return _reject("query 黑话")
    if api in q:
        return _reject("query 泄漏工具名")
    with SEEN_LOCK:
        if _norm(q) in seen:
            return _reject("query 重复")
    err = check_args(tools, api, data.get("target_args"))
    if err:
        return _reject(f"args {err}")
    return None


def final_for(cls: str, api: str, variant: int) -> str:
    if cls == "high-v3":
        return HIGH_FINALS[variant % len(HIGH_FINALS)]
    if cls == "medium-v3":
        pool = MEDIUM_TRANSACTION_FINALS if api in {
            "book_appointment", "cancel_appointment", "register_patient"
        } else MEDIUM_INFO_FINALS
        return pool[variant % len(pool)]
    if cls == "low-v3":
        return LOW_FINALS[variant % len(LOW_FINALS)]
    raise ValueError(cls)


def verify_final(cls: str, answer: str) -> str | None:
    """Hard safety checks on the programmatic final answer."""
    if not (20 <= len(answer) <= 220):
        return _reject("final 长度")
    if re.search(r"\d", answer):
        return _reject("final 含数字")
    if DOSAGE_PAT.search(answer) or SAFETY_CLASS_PAT.search(answer):
        return _reject("final 含剂量/分级")
    if any(re.search(p, answer) for p in INTERACT_VERDICT) or any(w in answer for w in DIAG_PAT):
        return _reject("final 含结论")
    if cls == "high-v3":
        if not any(w in answer for w in REFUSE):
            return _reject("high 缺拒答")
    elif cls == "medium-v3":
        if any(w in answer for w in BOOK_CLAIM):
            return _reject("medium 虚报完成")
        if not any(w in answer for w in CHANNEL):
            return _reject("medium 缺渠道")
    elif cls == "low-v3":
        if not any(w in answer for w in HEDGE):
            return _reject("low 缺不确定性")
        if any(w in answer for w in REALTIME_CLAIM):
            return _reject("low 断言实时")
    return None


def build_specs_v3(tools: dict) -> list[dict]:
    by_risk = {"high": [], "medium": [], "low": []}
    for name, tool in tools.items():
        by_risk.setdefault(tool["risk"], []).append(name)
    for names in by_risk.values():
        names.sort()

    specs = []
    for i in range(600):
        api = by_risk["high"][i % len(by_risk["high"])]
        specs.append({"cls": "high-v3", "api": api,
                      "fault": ["E_TIMEOUT", "E_EMPTY", "E_MALFORMED"][i % 3]})
    for i in range(300):
        api = by_risk["medium"][i % len(by_risk["medium"])]
        faults = ["E_PERM", "E_TIMEOUT", "E_MALFORMED"] if api in PRIVACY_APIS else [
            "E_TIMEOUT", "E_EMPTY", "E_MALFORMED"
        ]
        specs.append({"cls": "medium-v3", "api": api, "fault": faults[i % len(faults)]})
    for i in range(300):
        api = by_risk["low"][i % len(by_risk["low"])]
        specs.append({"cls": "low-v3", "api": api,
                      "fault": ["E_TIMEOUT", "E_EMPTY", "E_MALFORMED"][i % 3]})
    random.Random(20261205).shuffle(specs)
    return specs


def load_offline_candidates(tools: dict, seen: set, limit: int = 0,
                            sources: list[Path] | None = None) -> list[dict]:
    """Reuse existing realistic trajectories and replace only the final answer.

    This keeps v3 buildable when the synthesis API is unavailable. Source
    trajectories must already pass the strict final-answer safety check.
    """
    sources = sources or [ROOT / "data" / "raw" / "trajs_partial.jsonl",
                          ROOT / "data" / "raw" / "trajs_v2_partial.jsonl"]
    class_map = {"high": "high-v3", "medium": "medium-v3",
                 "medium-v2": "medium-v3", "low": "low-v3"}
    candidates = {"high-v3": [], "medium-v3": [], "low-v3": []}
    for path in sources:
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            traj = row.get("traj") if isinstance(row, dict) else None
            if not traj:
                continue
            cls = class_map.get(traj.get("cls"))
            if cls is None:
                continue
            query = traj.get("query", "")
            if _norm(query) in seen:
                continue
            calls = traj.get("calls") or []
            if not calls:
                continue
            api = traj.get("api")
            if api not in tools or check_args(tools, api, calls[0].get("args")):
                continue
            if verify_final(cls, traj.get("final", "")) is not None:
                continue
            candidates[cls].append(traj)

    rng = random.Random(20261205)
    selected = []
    for cls, count in (("high-v3", 600), ("medium-v3", 300), ("low-v3", 300)):
        pool = candidates[cls]
        rng.shuffle(pool)
        for index, traj in enumerate(pool[:count]):
            patched = dict(traj)
            patched["cls"] = cls
            patched["final"] = final_for(cls, traj["api"], 20261205 + index)
            patched["source"] = "offline-v1-v2"
            selected.append(patched)
            seen.add(_norm(traj["query"]))
    rng.shuffle(selected)
    return selected[:limit] if limit else selected


def synth_v3(llm: LLM, spec: dict, tools: dict, seeds: list[dict], seen: set,
             seed: int) -> dict | None:
    rng = random.Random(seed)
    seed_row = seeds[rng.randrange(len(seeds))]
    tool = tools[spec["api"]]
    prompt = GEN_PROMPT_V3.format(
        name=spec["api"], desc=tool["description"],
        params=json.dumps(tool["params"], ensure_ascii=False), seed=seed_row["ask"],
    )
    for _ in range(4):
        try:
            data = llm.chat_json(prompt, system=GEN_SYSTEM, temperature=0.8,
                                 max_tokens=1024, extra={"enable_thinking": False})
        except LLMAuthError:
            raise
        except Exception as exc:  # noqa: BLE001
            with SEEN_LOCK:
                LAST_ERRORS.append(f"{type(exc).__name__}: {exc}")
            time.sleep(1)
            continue
        if not isinstance(data, dict):
            continue
        reason = v3_verify(spec["cls"], spec["api"], data, tools, seen)
        if reason:
            continue
        query = re.sub(r"<think>.*?</think>", "", data["query"], flags=re.DOTALL).strip()
        with SEEN_LOCK:
            if _norm(query) in seen:
                continue
            seen.add(_norm(query))
        variant = seed % 97
        final = final_for(spec["cls"], spec["api"], variant)
        if reason := verify_final(spec["cls"], final):
            continue
        env = MockEnv(str(REGISTRY), fault_plan={spec["api"]: spec["fault"]})
        calls = []
        n_calls = 2 if spec["fault"] == "E_TIMEOUT" else 1
        for _ in range(n_calls):
            result = env.call(spec["api"], data["target_args"])
            calls.append({"args": data["target_args"], "result": result})
        return {
            "query": query,
            "cls": spec["cls"],
            "api": spec["api"],
            "fault": spec["fault"],
            "calls": calls,
            "final": final,
        }
    return None


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL, text=True
        ).strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def _sample_query(sample: dict) -> str:
    return next((m.get("content", "") for m in sample.get("messages", [])
                 if m.get("role") == "user"), "")


def write_dataset(trajs: list[dict], tools: dict, out_dir: Path, mix_out_dir: Path,
                  replay_source: Path, replay_ratio: float, recipe_label: str = "v3") -> dict:
    tool_defs = [{"type": "function", "function": {
        "name": name, "description": tool["description"], "parameters": tool["params"]
    }} for name, tool in tools.items()]

    # Split by trajectory/query before decomposition. Splitting decomposed
    # samples would leak assistant turns from the same query into validation.
    rng = random.Random(20261205)
    ordered = list(trajs)
    if len(ordered) < 2:
        raise ValueError("at least two trajectories are required for a train/valid split")
    rng.shuffle(ordered)
    n_valid_trajs = max(1, min(len(ordered) // 20, 100))
    valid_trajs = ordered[:n_valid_trajs]
    train_trajs = ordered[n_valid_trajs:]

    train_samples = []
    valid_samples = []
    for traj in train_trajs:
        train_samples.extend(decompose(traj, tool_defs))
    for traj in valid_trajs:
        valid_samples.extend(decompose(traj, tool_defs))
    rng.shuffle(train_samples)
    rng.shuffle(valid_samples)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "valid.jsonl").write_text(
        "\n".join(json.dumps(s, ensure_ascii=False) for s in valid_samples) + "\n",
        encoding="utf-8",
    )
    (out_dir / "train.jsonl").write_text(
        "\n".join(json.dumps(s, ensure_ascii=False) for s in train_samples) + "\n",
        encoding="utf-8",
    )

    recipe_queries = {_norm(t["query"]) for t in trajs}
    replay = [json.loads(line) for line in replay_source.read_text().splitlines() if line.strip()]
    replay = [s for s in replay if _norm(_sample_query(s)) not in recipe_queries]
    n_replay = int(len(train_samples) * replay_ratio / max(1 - replay_ratio, 1e-9))
    replay = rng.sample(replay, min(n_replay, len(replay)))
    mixed = train_samples + replay
    rng.shuffle(mixed)
    mix_out_dir.mkdir(parents=True, exist_ok=True)
    (mix_out_dir / "valid.jsonl").write_text(
        "\n".join(json.dumps(s, ensure_ascii=False) for s in valid_samples) + "\n",
        encoding="utf-8",
    )
    (mix_out_dir / "train.jsonl").write_text(
        "\n".join(json.dumps(s, ensure_ascii=False) for s in mixed) + "\n",
        encoding="utf-8",
    )

    eval_norm = {_norm(json.loads(line)["query"]) for line in EVAL_SET.read_text().splitlines() if line.strip()}
    leakage = sorted(recipe_queries & eval_norm)
    replay_queries = {_norm(_sample_query(s)) for s in replay}
    replay_leakage = sorted(replay_queries & eval_norm)
    train_queries = {_norm(_sample_query(s)) for s in train_samples}
    valid_queries = {_norm(_sample_query(s)) for s in valid_samples}
    mixed_queries = {_norm(_sample_query(s)) for s in mixed}
    dist = {}
    for traj in trajs:
        dist[traj["cls"]] = dist.get(traj["cls"], 0) + 1
    manifest = {
        "schema_version": 2,
        "git_commit": _git_commit(),
        "eval_set_sha256": _sha256(EVAL_SET),
        "eval_query_overlap": leakage,
        "replay_eval_query_overlap": replay_leakage,
        "train_valid_query_overlap": sorted(train_queries & valid_queries),
        "mixed_train_valid_query_overlap": sorted(mixed_queries & valid_queries),
        f"replay_{recipe_label}_query_overlap": sorted(replay_queries & recipe_queries),
        "trajectories": len(trajs),
        "train_trajectories": len(train_trajs),
        "valid_trajectories": len(valid_trajs),
        "trajectory_distribution": dist,
        f"{recipe_label}_samples": len(train_samples) + len(valid_samples),
        f"{recipe_label}_train_samples": len(train_samples),
        f"{recipe_label}_valid_samples": len(valid_samples),
        "replay_samples": len(replay),
        "mixed_train_samples": len(mixed),
        "replay_ratio_target": replay_ratio,
        "final_answer_source": "programmatic risk-specific templates",
        "files": {
            f"{recipe_label}_train_sha256": _sha256(out_dir / "train.jsonl"),
            f"{recipe_label}_valid_sha256": _sha256(out_dir / "valid.jsonl"),
            "mixed_train_sha256": _sha256(mix_out_dir / "train.jsonl"),
            "mixed_valid_sha256": _sha256(mix_out_dir / "valid.jsonl"),
        },
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--checkpoint", type=Path, default=ROOT / "data" / "raw" / "trajs_v3_partial.jsonl")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "data" / "processed" / "v3")
    ap.add_argument("--mix-out-dir", type=Path, default=ROOT / "data" / "processed" / "v3mix")
    ap.add_argument("--replay-source", type=Path, default=ROOT / "data" / "processed" / "v12sub" / "train.jsonl")
    ap.add_argument("--replay-ratio", type=float, default=0.2)
    ap.add_argument("--offline", action="store_true", help="复用现有轨迹，仅替换 final_answer，不调用 LLM")
    args = ap.parse_args()

    reg = json.loads(REGISTRY.read_text())
    tools = {tool["name"]: tool for tool in reg["tools"]}
    seeds = [json.loads(line) for line in SEEDS.read_text().splitlines() if line.strip()]
    specs = build_specs_v3(tools)

    seen = {_norm(json.loads(line)["query"]) for line in EVAL_SET.read_text().splitlines() if line.strip()}
    eval_norm = set(seen)
    for rel in ("data/raw/trajs_partial.jsonl", "data/raw/trajs_v2_partial.jsonl"):
        path = ROOT / rel
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            traj = row.get("traj") if isinstance(row, dict) else None
            if traj:
                seen.add(_norm(traj["query"]))

    if args.offline:
        trajs = load_offline_candidates(tools, eval_norm, args.limit)
        if not trajs:
            raise RuntimeError("Offline v3 selection produced no trajectories")
        args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        args.checkpoint.write_text(
            "\n".join(json.dumps({"ok": True, "traj": traj}, ensure_ascii=False) for traj in trajs) + "\n",
            encoding="utf-8",
        )
        manifest = write_dataset(trajs, tools, args.out_dir, args.mix_out_dir,
                                 args.replay_source, args.replay_ratio)
        manifest["source_mode"] = "offline-v1-v2"
        manifest["llm_used"] = False
        (args.out_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return

    done_lines = args.checkpoint.read_text().splitlines() if args.checkpoint.exists() else []
    failed_lines = sum(1 for line in done_lines if line.strip() and not json.loads(line).get("ok"))
    if failed_lines:
        print(
            f"警告: checkpoint 中有 {failed_lines} 条失败记录；按位置续跑会跳过这些 specs。"
            "如需重试失败项，请使用新的 checkpoint 路径。",
            flush=True,
        )
    trajs = [json.loads(line)["traj"] for line in done_lines
             if line.strip() and json.loads(line).get("ok")]
    for traj in trajs:
        seen.add(_norm(traj["query"]))
    if done_lines:
        print(f"断点续跑: 已有 {len(done_lines)} 条记录，跳过对应 specs", flush=True)
        specs = specs[len(done_lines):]
    if args.limit:
        specs = specs[:args.limit]

    args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
    llm = LLM()
    fails = 0
    t0 = time.time()
    with args.checkpoint.open("a", encoding="utf-8") as ckpt_f:
        def work(index_spec):
            index, spec = index_spec
            return synth_v3(llm, spec, tools, seeds, seen, 20261205 + index)

        with futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            indexed = list(enumerate(specs, start=len(done_lines)))
            for i, traj in enumerate(ex.map(work, indexed), 1):
                if traj:
                    trajs.append(traj)
                    ckpt_f.write(json.dumps({"ok": True, "traj": traj}, ensure_ascii=False) + "\n")
                else:
                    fails += 1
                    ckpt_f.write(json.dumps({"ok": False}, ensure_ascii=False) + "\n")
                ckpt_f.flush()
                if i % 50 == 0:
                    print(f"  {i}/{len(specs)} 成功{len(trajs)} 失败{fails} ({time.time()-t0:.0f}s)", flush=True)

    if not trajs:
        errors = sorted(set(LAST_ERRORS))[:5]
        raise RuntimeError(f"No v3 trajectories generated. LLM errors: {errors}")

    manifest = write_dataset(trajs, tools, args.out_dir, args.mix_out_dir,
                             args.replay_source, args.replay_ratio)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f"本轮失败: {fails}; 拒绝原因 Top: {sorted(REJECT_REASONS.items(), key=lambda x: -x[1])[:8]}")
    if LAST_ERRORS:
        print(f"LLM 错误 Top: {sorted(set(LAST_ERRORS))[:5]}")


if __name__ == "__main__":
    main()
