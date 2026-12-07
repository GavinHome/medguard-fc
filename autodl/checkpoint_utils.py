from pathlib import Path


def find_latest_checkpoint(out_dir: str) -> str | None:
    checkpoints = []
    for path in Path(out_dir).glob("checkpoint-*"):
        if not path.is_dir() or not (path / "trainer_state.json").exists():
            continue
        try:
            step = int(path.name.split("-")[-1])
        except ValueError:
            continue
        checkpoints.append((step, path))
    if not checkpoints:
        return None
    return str(max(checkpoints, key=lambda item: item[0])[1])
