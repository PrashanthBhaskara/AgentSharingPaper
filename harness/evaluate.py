"""Fixed evaluation harness: score an agent's single submission file, model.py.

The agent submits exactly one file defining

    class Model:
        def fit(self, X: pd.DataFrame, y: pd.Series) -> None: ...
        def predict(self, X: pd.DataFrame) -> array-like of shape (n,): ...

The harness fits on public train.csv and predicts val.csv and the private
test.csv in a separate process (timeout, fixed seeds, fixed thread count).

  * public result  -> returned to the agent: status, val MSE, runtime, error text
  * private result -> written to a log directory the agent cannot read:
                      also test MSE and normalized utility U~ (README "Scoring")

Usage:
    python harness/evaluate.py --task dataset/main/main_000 --model path/to/model.py \
        --log_dir runs/demo/private/agent_0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checks import CheckError, check_source  # noqa: E402

DEFAULT_TIMEOUT = 30.0
DEFAULT_THREADS = 2
MAX_ERROR_CHARS = 2000


@dataclass
class Task:
    task_id: str
    columns: list
    X_train: np.ndarray
    y_train: np.ndarray
    X_val: np.ndarray
    y_val: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    noise_var: float

    @property
    def mse_mean_test(self):
        return float(np.mean((self.y_test - self.y_train.mean()) ** 2))

    @property
    def mse_mean_val(self):
        return float(np.mean((self.y_val - self.y_train.mean()) ** 2))

    def utility(self, mse_test):
        m = self.mse_mean_test
        return (m - mse_test) / (m - self.noise_var)


_TASK_CACHE: dict = {}


def load_task(task_dir) -> Task:
    task_dir = Path(task_dir).resolve()
    if task_dir not in _TASK_CACHE:
        tr = pd.read_csv(task_dir / "public" / "train.csv")
        va = pd.read_csv(task_dir / "public" / "val.csv")
        te = pd.read_csv(task_dir / "private" / "test.csv")
        key = json.loads((task_dir / "private" / "answer_key.json").read_text())
        cols = [c for c in tr.columns if c != "y"]
        _TASK_CACHE[task_dir] = Task(
            key["task_id"], cols,
            tr[cols].to_numpy(), tr["y"].to_numpy(),
            va[cols].to_numpy(), va["y"].to_numpy(),
            te[cols].to_numpy(), te["y"].to_numpy(),
            float(key["noise_var"]),
        )
    return _TASK_CACHE[task_dir]


def evaluate(task_dir, model_path, log_dir=None, timeout=DEFAULT_TIMEOUT, threads=DEFAULT_THREADS, meta=None,
             keep_preds=False):
    """Score one submission. Returns (public, private) dicts; appends private to log_dir.

    keep_preds=True adds private["preds"] = {"val": array, "test": array} (not written to the log).
    """
    task = load_task(task_dir)
    src = Path(model_path).read_text()
    sha = hashlib.sha256(src.encode()).hexdigest()[:12]
    public = dict(status="ok", val_mse=None, runtime_s=None, error=None, submission=sha)
    private = dict(test_mse=None, U=None, val_U=None)

    try:
        check_source(src)
    except CheckError as e:
        public.update(status="rejected", error=str(e)[:MAX_ERROR_CHARS])
        return _finish(task, public, private, src, log_dir, meta)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "model.py").write_text(src)
        np.savez(tmp / "data.npz", columns=np.array(task.columns), X_train=task.X_train,
                 y_train=task.y_train, X_val=task.X_val, X_test=task.X_test)
        run_dir = tmp / "cwd"
        run_dir.mkdir()
        env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
        env.update({v: str(threads) for v in
                    ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                     "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS")})
        env["PYTHONHASHSEED"] = "0"
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(HERE / "runner.py"), str(tmp / "model.py"),
                 str(tmp / "data.npz"), str(tmp / "out.npz")],
                cwd=run_dir, env=env, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            public.update(status="timeout", runtime_s=round(time.perf_counter() - t0, 2),
                          error=f"fit + predict exceeded the {timeout:.0f}s limit")
            return _finish(task, public, private, src, log_dir, meta)
        public["runtime_s"] = round(time.perf_counter() - t0, 2)
        if proc.returncode != 0:
            public.update(status="error", error=(proc.stderr.strip() or "unknown error")[-MAX_ERROR_CHARS:])
            return _finish(task, public, private, src, log_dir, meta)
        out = np.load(tmp / "out.npz")
        p_val, p_test = out["val"], out["test"]

    val_mse = float(np.mean((task.y_val - p_val) ** 2))
    test_mse = float(np.mean((task.y_test - p_test) ** 2))
    public["val_mse"] = round(val_mse, 6)
    private.update(
        test_mse=test_mse,
        U=task.utility(test_mse),
        val_U=(task.mse_mean_val - val_mse) / (task.mse_mean_val - task.noise_var),
    )
    if keep_preds:
        private["preds"] = {"val": p_val, "test": p_test}
    return _finish(task, public, private, src, log_dir, meta)


def _finish(task, public, private, src, log_dir, meta):
    if log_dir is not None:
        log_dir = Path(log_dir)
        (log_dir / "submissions").mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "evaluations.jsonl"
        n = sum(1 for _ in open(log_path)) if log_path.exists() else 0
        (log_dir / "submissions" / f"{n:03d}_{public['submission']}.py").write_text(src)
        rec = dict(n=n, time=time.strftime("%Y-%m-%dT%H:%M:%S"), task=task.task_id,
                   **public, **{k: v for k, v in private.items() if k != "preds"}, meta=meta or {})
        with open(log_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
    return public, private


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--task", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--log_dir", default=None)
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    ap.add_argument("--private", action="store_true", help="also print test MSE / U~ (never show to agents)")
    args = ap.parse_args()
    public, private = evaluate(args.task, args.model, args.log_dir, args.timeout)
    print(json.dumps({**public, **(private if args.private else {})}, indent=2))


if __name__ == "__main__":
    main()
