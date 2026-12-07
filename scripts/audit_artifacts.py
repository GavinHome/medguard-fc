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


def audit(eval_set: Path, reports: list[Path], v3_manifest: Path | None) -> dict:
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
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    result = audit(args.eval_set, args.reports, args.v3_manifest)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
