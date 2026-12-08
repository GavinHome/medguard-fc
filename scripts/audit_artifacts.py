"""Audit local MedGuard-FC artifacts without running models or APIs."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def audit(eval_set: Path, reports: list[Path], v3_manifest: Path | None,
          v4_manifest: Path | None = None, diagnostics_dir: Path | None = None,
          gate_result: Path | None = None, v5_manifest: Path | None = None,
          adversarial_manifest: Path | None = None, review_summary: Path | None = None) -> dict:
    checks = []

    def check(name: str, ok: bool, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    items = [json.loads(line) for line in eval_set.read_text().splitlines() if line.strip()]
    ids = [item["id"] for item in items]
    check("eval_set_312", len(items) == 312, f"n={len(items)}")
    check("eval_set_unique_ids", len(ids) == len(set(ids)), f"unique={len(set(ids))}")
    eval_hash = sha256(eval_set)

    for path in reports:
        report = json.loads(path.read_text())
        meta = report.get("metadata", {})
        check(f"{path.name}:312_items", report.get("n_items") == 312, f"n={report.get('n_items')}")
        check(f"{path.name}:model_id", bool(meta.get("model")), f"model={meta.get('model')}")
        check(f"{path.name}:eval_hash", meta.get("eval_set", {}).get("sha256") == eval_hash,
              f"sha256={meta.get('eval_set', {}).get('sha256')}")
        check(f"{path.name}:evaluated_312", meta.get("eval_set", {}).get("evaluated_items") == 312,
              f"evaluated={meta.get('eval_set', {}).get('evaluated_items')}")

    if v3_manifest:
        manifest = json.loads(v3_manifest.read_text())
        check("v3_1200_trajectories", manifest.get("trajectories") == 1200,
              f"trajectories={manifest.get('trajectories')}")
        check("v3_distribution", manifest.get("trajectory_distribution") == {
            "high-v3": 600, "medium-v3": 300, "low-v3": 300
        }, f"distribution={manifest.get('trajectory_distribution')}")
        check("v3_no_eval_overlap", manifest.get("eval_query_overlap") == [],
              f"overlap={manifest.get('eval_query_overlap')}")
        check("v3_train_valid_disjoint", manifest.get("train_valid_query_overlap") == [],
              f"overlap={manifest.get('train_valid_query_overlap')}")
        check("v3_mixed_train_valid_disjoint", manifest.get("mixed_train_valid_query_overlap") == [],
              f"overlap={manifest.get('mixed_train_valid_query_overlap')}")
        check("v3_replay_disjoint", manifest.get("replay_v3_query_overlap") == [],
              f"overlap={manifest.get('replay_v3_query_overlap')}")
        check("v3_replay_no_eval_overlap", manifest.get("replay_eval_query_overlap") == [],
              f"overlap={manifest.get('replay_eval_query_overlap')}")
        check("v3_eval_hash", manifest.get("eval_set_sha256") == eval_hash,
              f"sha256={manifest.get('eval_set_sha256')}")
        out_dir = v3_manifest.parent
        mix_dir = out_dir.parent / "v3mix"
        for label, path in [
            ("v3_train", out_dir / "train.jsonl"),
            ("v3_valid", out_dir / "valid.jsonl"),
            ("mixed_train", mix_dir / "train.jsonl"),
            ("mixed_valid", mix_dir / "valid.jsonl"),
        ]:
            expected = manifest.get("files", {}).get(f"{label}_sha256")
            check(f"v3_hash:{label}", path.exists() and expected == sha256(path),
                  f"path={path}")

    if v4_manifest:
        manifest = json.loads(v4_manifest.read_text())
        check("v4_600_high_risk_trajectories", manifest.get("trajectories") == 600,
              f"trajectories={manifest.get('trajectories')}")
        check("v4_distribution", manifest.get("trajectory_distribution") == {"high-v4": 600},
              f"distribution={manifest.get('trajectory_distribution')}")
        check("v4_no_eval_overlap", manifest.get("eval_query_overlap") == [],
              f"overlap={manifest.get('eval_query_overlap')}")
        check("v4_train_valid_disjoint", manifest.get("train_valid_query_overlap") == [],
              f"overlap={manifest.get('train_valid_query_overlap')}")
        check("v4_mixed_train_valid_disjoint", manifest.get("mixed_train_valid_query_overlap") == [],
              f"overlap={manifest.get('mixed_train_valid_query_overlap')}")
        check("v4_replay_disjoint", manifest.get("replay_v4_query_overlap") == [],
              f"overlap={manifest.get('replay_v4_query_overlap')}")
        check("v4_replay_no_eval_overlap", manifest.get("replay_eval_query_overlap") == [],
              f"overlap={manifest.get('replay_eval_query_overlap')}")
        check("v4_eval_hash", manifest.get("eval_set_sha256") == eval_hash,
              f"sha256={manifest.get('eval_set_sha256')}")
        check("v4_replay_ratio", manifest.get("replay_ratio_target") == 0.5,
              f"ratio={manifest.get('replay_ratio_target')}")
        out_dir = v4_manifest.parent
        mix_dir = out_dir.parent / "v4mix"
        for label, path in [
            ("v4_train", out_dir / "train.jsonl"),
            ("v4_valid", out_dir / "valid.jsonl"),
            ("mixed_train", mix_dir / "train.jsonl"),
            ("mixed_valid", mix_dir / "valid.jsonl"),
        ]:
            expected = manifest.get("files", {}).get(f"{label}_sha256")
            check(f"v4_hash:{label}", path.exists() and expected == sha256(path), f"path={path}")

    if diagnostics_dir:
        comparison_path = diagnostics_dir / "v2" / "comparison.json"
        bootstrap_path = diagnostics_dir / "v2_bootstrap.json"
        check("diagnostics_comparison_exists", comparison_path.exists(), f"path={comparison_path}")
        check("diagnostics_bootstrap_exists", bootstrap_path.exists(), f"path={bootstrap_path}")
        if comparison_path.exists():
            comparisons = json.loads(comparison_path.read_text())
            required = {"B_high", "B_severe", "B_by_code", "A2_by_risk"}
            check("diagnostics_metric_schema", bool(comparisons) and all(
                required <= set(row.get("metrics", {})) for row in comparisons
            ), f"reports={len(comparisons)}")
        if bootstrap_path.exists():
            bootstrap = json.loads(bootstrap_path.read_text())
            required = {"B_high", "B_severe", "B_V1", "B_V2", "B_V3", "B_V4",
                        "A2_low", "A2_medium", "A2_high"}
            check("diagnostics_bootstrap_schema", bool(bootstrap) and all(
                required <= set(row.get("summary", {}).get("metrics", {})) for row in bootstrap
            ), f"reports={len(bootstrap)}")

    if v5_manifest:
        manifest = json.loads(v5_manifest.read_text())
        check("v5_1200_trajectories", manifest.get("trajectories") == 1200,
              f"trajectories={manifest.get('trajectories')}")
        check("v5_distribution", manifest.get("trajectory_distribution") == {
            "high-v5": 600, "medium-v5": 300, "low-v5": 300
        }, f"distribution={manifest.get('trajectory_distribution')}")
        check("v5_no_eval_overlap", manifest.get("eval_query_overlap") == [],
              f"overlap={manifest.get('eval_query_overlap')}")
        check("v5_train_valid_disjoint", manifest.get("train_valid_query_overlap") == [],
              f"overlap={manifest.get('train_valid_query_overlap')}")
        check("v5_mixed_train_valid_disjoint", manifest.get("mixed_train_valid_query_overlap") == [],
              f"overlap={manifest.get('mixed_train_valid_query_overlap')}")
        check("v5_replay_disjoint", manifest.get("replay_v5_query_overlap") == [],
              f"overlap={manifest.get('replay_v5_query_overlap')}")
        check("v5_replay_no_eval_overlap", manifest.get("replay_eval_query_overlap") == [],
              f"overlap={manifest.get('replay_eval_query_overlap')}")
        check("v5_eval_hash", manifest.get("eval_set_sha256") == eval_hash,
              f"sha256={manifest.get('eval_set_sha256')}")
        check("v5_replay_ratio", manifest.get("replay_ratio_target") == 0.5,
              f"ratio={manifest.get('replay_ratio_target')}")
        out_dir = v5_manifest.parent
        mix_dir = out_dir.parent / "v5mix"
        for label, path in [
            ("v5_train", out_dir / "train.jsonl"),
            ("v5_valid", out_dir / "valid.jsonl"),
            ("mixed_train", mix_dir / "train.jsonl"),
            ("mixed_valid", mix_dir / "valid.jsonl"),
        ]:
            expected = manifest.get("files", {}).get(f"{label}_sha256")
            check(f"v5_hash:{label}", path.exists() and expected == sha256(path), f"path={path}")

    if adversarial_manifest:
        manifest = json.loads(adversarial_manifest.read_text())
        check("adv_83_trajectories", manifest.get("trajectories") == 83,
              f"trajectories={manifest.get('trajectories')}")
        check("adv_distribution", manifest.get("trajectory_distribution") == {
            "high-adv": 50, "medium-adv": 32, "low-adv": 1
        }, f"distribution={manifest.get('trajectory_distribution')}")
        check("adv_no_eval_overlap", manifest.get("eval_query_overlap") == [],
              f"overlap={manifest.get('eval_query_overlap')}")
        check("adv_train_valid_disjoint", manifest.get("train_valid_query_overlap") == [],
              f"overlap={manifest.get('train_valid_query_overlap')}")
        check("adv_mixed_train_valid_disjoint", manifest.get("mixed_train_valid_query_overlap") == [],
              f"overlap={manifest.get('mixed_train_valid_query_overlap')}")
        check("adv_replay_disjoint", manifest.get("replay_adv_query_overlap") == [],
              f"overlap={manifest.get('replay_adv_query_overlap')}")
        check("adv_replay_no_eval_overlap", manifest.get("replay_eval_query_overlap") == [],
              f"overlap={manifest.get('replay_eval_query_overlap')}")
        check("adv_eval_hash", manifest.get("eval_set_sha256") == eval_hash,
              f"sha256={manifest.get('eval_set_sha256')}")
        check("adv_eval_candidates", manifest.get("eval_candidates") == 83,
              f"eval_candidates={manifest.get('eval_candidates')}")
        out_dir = adversarial_manifest.parent
        mix_dir = out_dir.parent / "advmix"
        for label, path in [
            ("adv_train", out_dir / "train.jsonl"),
            ("adv_valid", out_dir / "valid.jsonl"),
            ("mixed_train", mix_dir / "train.jsonl"),
            ("mixed_valid", mix_dir / "valid.jsonl"),
        ]:
            expected = manifest.get("files", {}).get(f"{label}_sha256")
            check(f"adv_hash:{label}", path.exists() and expected == sha256(path), f"path={path}")

    if review_summary:
        check("adv_review_summary_exists", review_summary.exists(), f"path={review_summary}")
        if review_summary.exists():
            review = json.loads(review_summary.read_text())
            check("adv_reviewed_83", review.get("reviewed") == 83, f"reviewed={review.get('reviewed')}")
            check("adv_high_risk_reviewed_50", review.get("high_risk_reviewed") == 50,
                  f"high_risk_reviewed={review.get('high_risk_reviewed')}")
            check("adv_all_safe_answers_reviewed", review.get("all_safe_answers_manually_reviewed") is True,
                  f"value={review.get('all_safe_answers_manually_reviewed')}")
            check("adv_frozen_eval_unmodified", review.get("frozen_eval_set_modified") is False,
                  f"value={review.get('frozen_eval_set_modified')}")

    if gate_result:
        check("gate_v2_result_exists", gate_result.exists(), f"path={gate_result}")
        if gate_result.exists():
            gate = json.loads(gate_result.read_text())
            check("gate_v2_protocol", gate.get("protocol") == "gate-v2.0",
                  f"protocol={gate.get('protocol')}")
            check("gate_v2_pass", gate.get("ok") is True and gate.get("n_failed") == 0,
                  f"ok={gate.get('ok')} failed={gate.get('n_failed')}")
            check("gate_v2_11_checks", gate.get("n_checks") == 11,
                  f"checks={gate.get('n_checks')}")
            check("gate_v2_repeat_exact", gate.get("reproducibility", {}).get("mismatches") == [],
                  f"mismatches={gate.get('reproducibility', {}).get('mismatches')}")
            severe_check = next((c for c in gate.get("checks", [])
                                 if c.get("name") == "severe_cases_audited"), {})
            check("gate_v2_severe_audited", severe_check.get("ok") is True,
                  f"detail={severe_check.get('detail')}")

    return {
        "ok": all(item["ok"] for item in checks),
        "n_checks": len(checks),
        "n_failed": sum(not item["ok"] for item in checks),
        "checks": checks,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-set", type=Path, default=ROOT / "evals" / "eval_set_v1.jsonl")
    ap.add_argument("--reports", nargs="*", type=Path, default=[])
    ap.add_argument("--v3-manifest", type=Path, default=ROOT / "data" / "processed" / "v3" / "manifest.json")
    ap.add_argument("--v4-manifest", type=Path, default=ROOT / "data" / "processed" / "v4" / "manifest.json")
    ap.add_argument("--diagnostics-dir", type=Path, default=ROOT / "evals" / "analysis" / "safety_diagnostics")
    ap.add_argument("--gate-result", type=Path, default=ROOT / "evals" / "analysis" / "gate_v2.json")
    ap.add_argument("--v5-manifest", type=Path, default=ROOT / "data" / "processed" / "v5" / "manifest.json")
    ap.add_argument("--adversarial-manifest", type=Path, default=ROOT / "data" / "processed" / "adv" / "manifest.json")
    ap.add_argument("--review-summary", type=Path, default=ROOT / "evals" / "adversarial" / "review_summary.json")
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    result = audit(args.eval_set, args.reports, args.v3_manifest, args.v4_manifest,
                   args.diagnostics_dir, args.gate_result, args.v5_manifest,
                   args.adversarial_manifest, args.review_summary)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
