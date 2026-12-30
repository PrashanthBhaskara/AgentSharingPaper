"""Portable grader entry point. Run ONLY inside a separately isolated grading environment."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grade(model, output):
    kit = Path(__file__).resolve().parent
    sys.path.insert(0, str(kit))
    from checks import check_source

    model = Path(model).resolve()
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    work = output / "work"
    work.mkdir()
    check_source(model.read_text())
    data = kit / "data.npz"
    predictions = output / "predictions.npz"
    identity = dict(model=sha(model), data=sha(data))
    env = {k: os.environ[k] for k in ("PATH", "LANG") if k in os.environ}
    env.update(
        {
            k: "2"
            for k in (
                "OMP_NUM_THREADS",
                "OPENBLAS_NUM_THREADS",
                "MKL_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS",
                "NUMEXPR_NUM_THREADS",
            )
        }
    )
    command = [
        sys.executable,
        "-I",
        "-B",
        str(kit / "runner.py"),
        str(model),
        str(data),
        str(predictions),
    ]
    with (output / "stdout").open("xb") as out, (output / "stderr").open("xb") as err:
        subprocess.run(command, env=env, cwd=work, stdout=out, stderr=err, timeout=30, check=True)
    with (output / "receipt.json").open("x") as f:
        json.dump(dict(identity, predictions=sha(predictions)), f)


if __name__ == "__main__":
    grade(*sys.argv[1:])
