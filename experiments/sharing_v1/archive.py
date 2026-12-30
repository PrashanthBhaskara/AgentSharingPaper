"""Exclusive creation, run provenance and immutable input checks."""

from datetime import datetime, timezone
import json
import platform
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

import numpy as np
import pandas
import scipy
import sklearn

from .tasks import ROOT, sha

RUNS = ROOT / "runs/dhruv_v1"
HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, allow_nan=False, sort_keys=True, indent=2)
        f.write("\n")


def stamp():
    return datetime.now(timezone.utc).isoformat()


def name_for(label):
    return f"{label}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:10]}"


def location(name):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}", name):
        raise ValueError("Use a plain run ID of at most 96 characters")
    if any(p.is_symlink() for p in (ROOT / "runs", RUNS, RUNS / name)):
        raise ValueError("Symlinked run paths are not allowed")
    return RUNS / name


def source_hashes():
    paths = [*HERE.glob("*.py"), *(ROOT / ".claude/agents").glob("*.md")]
    paths.extend(
        ROOT / name
        for name in (
            "dataset/generate.py",
            "dataset/generate_regime.py",
            "harness/evaluate.py",
            "harness/runner.py",
            "harness/checks.py",
            "pilot/core.py",
            "pilot/evaluator.py",
            "pilot/oracle.py",
            "pilot/sandbox.py",
        )
    )
    return {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in sorted(paths)}


def start(name, config):
    path = location(name)
    path.mkdir(parents=True, exist_ok=False)
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    write(
        path / "manifest.json",
        dict(
            created=stamp(),
            id=name,
            config=config,
            stage="development",
            head=head.stdout.strip() or None,
            files=source_hashes(),
            python=sys.version,
            platform=platform.platform(),
            numpy=np.__version__,
            pandas=pandas.__version__,
            sklearn=sklearn.__version__,
            scipy=scipy.__version__,
        ),
    )
    return path


def inventory(path):
    return {
        str(p.relative_to(path)): sha(p.read_bytes())
        for p in sorted(path.rglob("*"))
        if p.is_file() and p != path / "complete.json"
    }


def finish(path):
    write(path / "complete.json", dict(finished=stamp(), hashes=inventory(path)))
    print(f"Completed {path.name} in {path.relative_to(ROOT)}", flush=True)


def verified(name):
    path = location(name)
    if not (path / "complete.json").is_file():
        raise ValueError(f"Incomplete or unknown run {name}")
    if inventory(path) != read(path / "complete.json")["hashes"]:
        raise ValueError("Run file or checksum mismatch")
    return path


def save_task(path, problem):
    t = problem.data
    directory = path / "private" / problem.name
    directory.mkdir(parents=True, exist_ok=False)
    write(
        directory / "task.json",
        dict(
            id=problem.name,
            family=problem.family,
            key=problem.key,
            columns=t.columns,
            fingerprint=problem.fingerprint(),
        ),
    )
    with (directory / "splits.npz").open("xb") as f:
        np.savez(
            f,
            X_train=t.X_train,
            y_train=t.y_train,
            X_val=t.X_val,
            y_val=t.y_val,
            X_test=t.X_test,
            y_test=t.y_test,
            mean=problem.mean,
        )
    return directory
