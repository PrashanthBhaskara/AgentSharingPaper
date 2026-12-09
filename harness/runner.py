"""Child process: import the agent's Model, fit on train, predict val and test X.

Invoked by evaluate.py as
    python -I runner.py <model.py> <data.npz> <out.npz>
from an empty temporary working directory. It never sees val or test y.
"""
import importlib.util
import random
import sys
import time
import traceback

import numpy as np
import pandas as pd


def main(model_path, data_path, out_path):
    d = np.load(data_path, allow_pickle=False)
    cols = [str(c) for c in d["columns"]]
    Xtr = pd.DataFrame(d["X_train"], columns=cols)
    ytr = pd.Series(d["y_train"], name="y")
    Xva = pd.DataFrame(d["X_val"], columns=cols)
    Xte = pd.DataFrame(d["X_test"], columns=cols)
    del d

    random.seed(0)
    np.random.seed(0)

    spec = importlib.util.spec_from_file_location("agent_model", model_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    t0 = time.perf_counter()
    model = mod.Model()
    model.fit(Xtr, ytr)
    t_fit = time.perf_counter() - t0
    p_val = model.predict(Xva)
    p_te = model.predict(Xte)
    t_total = time.perf_counter() - t0
    np.savez(out_path, val=_as_pred(p_val, len(Xva), "val"), test=_as_pred(p_te, len(Xte), "test"),
             t_fit=t_fit, t_total=t_total)


def _as_pred(p, n, split):
    p = np.asarray(p, dtype=float).reshape(-1)
    if p.shape[0] != n:
        raise ValueError(f"predict() returned {p.shape[0]} values for {n} rows")
    if not np.all(np.isfinite(p)):
        raise ValueError("predict() returned NaN or inf values")
    return p


if __name__ == "__main__":
    try:
        main(*sys.argv[1:4])
    except Exception:
        # keep traceback short and free of harness paths
        tb = traceback.format_exc().splitlines()
        user = [l for l in tb if "agent_model" in l or "model.py" in l]
        sys.stderr.write("\n".join(user[-6:] + tb[-1:]) + "\n")
        sys.exit(1)
