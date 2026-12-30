"""Read-only recovery of original pilot pairs when raw run artifacts are available."""

import json
from pathlib import Path
import re

import numpy as np

from .analysis import delta
from .tasks import create, MAIN, FROZEN, sha


def regrade(source, task):
    source = Path(source).resolve() / "private"
    if task not in MAIN + [FROZEN]:
        raise ValueError("Legacy regrading is for published task banks only")
    config = json.loads((source / "run_config.json").read_text())
    if Path(config["task"]).name != task:
        raise ValueError("Wrong source task")
    pairs = json.loads((source / "pairs.json").read_text())
    problem = create(task)
    rows, missing = [], []
    for pid, pair in pairs.items():
        preds = []
        paths = []
        for folder, key in (("agents", "recipient"), ("forks", "fork")):
            if not re.fullmatch(r"[a-zA-Z0-9_-]+", pair[key]):
                raise ValueError("Invalid workspace ID in source")
            file = source / folder / pair[key] / "preds" / f"iter_{int(pair['t_fork']):03d}.npz"
            if file.is_symlink() or not file.resolve().is_relative_to(source):
                raise ValueError("Unexpected prediction path")
            if not file.exists():
                missing.append(dict(pair=pid, missing=str(file.relative_to(source))))
                break
            with np.load(file, allow_pickle=False) as values:
                score = problem.score(values["test"])
            paths.append(dict(path=str(file.relative_to(source)), sha256=sha(file.read_bytes())))
            preds.append(score)
        if len(preds) == 2:
            diff = delta(preds[1], preds[0])
            if pair.get("tau") is not None and not np.isclose(diff["delta_U"], pair["tau"], atol=1e-6):
                raise ValueError(f"Legacy utility mismatch: {pid}")
            rows.append(dict(pair=pid, files=paths, **diff))
    return dict(
        design="legacy asymmetric one-step, descriptive only",
        task=task,
        fingerprint=problem.fingerprint(),
        source=str(source),
        assigned=len(pairs),
        scored=rows,
        unavailable=missing,
    )
