"""Answer-key diagnostics for a regime_v1 task (coordinator-side only; never show to agents).

Prints, on the test split:
  - U~ of oracle-basis OLS (all true basis functions, coefficients fit on train),
  - dU when each term is dropped from the oracle basis (the value of discovering that term),
  - the top raw pairwise-product correlations with y on train (how visible interactions are
    to a cheap screen; non-terms near the top are natural decoys).

Usage: python dataset/diagnose_regime.py dataset/regime_v1/regime_v1_000
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

try:
    from .generate_regime import basis
except ImportError:
    from generate_regime import basis


def load(path):
    data = np.genfromtxt(path, delimiter=",", names=True)
    cols = [c for c in data.dtype.names if c != "y"]
    return np.column_stack([data[c] for c in cols]), data["y"], cols


def term_name(t):
    return f"{t['type']}({','.join(t['feature_names'])})"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task_dir", type=Path)
    ap.add_argument("--top", type=int, default=8, help="number of pairwise products to list")
    args = ap.parse_args()
    task = args.task_dir
    key = json.loads((task / "private" / "answer_key.json").read_text())
    terms = key["terms"]
    Xtr, ytr, cols = load(task / "public" / "train.csv")
    Xte, yte, _ = load(task / "private" / "test.csv")
    mse_mean = float(np.mean((yte - ytr.mean()) ** 2))
    utility = lambda mse: (mse_mean - mse) / (mse_mean - key["noise_var"])

    Btr = np.column_stack([basis(t, Xtr) for t in terms])
    Bte = np.column_stack([basis(t, Xte) for t in terms])

    def fit_U(idx):
        A = np.column_stack([np.ones(len(Btr))] + [Btr[:, i] for i in idx])
        beta = np.linalg.lstsq(A, ytr, rcond=None)[0]
        At = np.column_stack([np.ones(len(Bte))] + [Bte[:, i] for i in idx])
        return utility(float(np.mean((yte - At @ beta) ** 2)))

    full = fit_U(range(len(terms)))
    print(f"oracle-basis OLS  test U~ = {full:.3f}\n")
    print(f"{'term':32s} {'share':>6s} {'dU if dropped':>14s}")
    for i, t in enumerate(terms):
        rest = [j for j in range(len(terms)) if j != i]
        print(f"{term_name(t):32s} {t['share']:6.3f} {full - fit_U(rest):14.3f}")

    pairs = {tuple(sorted(t["feature_names"])) for t in terms if len(t["features"]) == 2}
    yc = ytr - ytr.mean()
    scores = []
    for a in range(Xtr.shape[1]):
        for b in range(a + 1, Xtr.shape[1]):
            z = Xtr[:, a] * Xtr[:, b]
            z = z - z.mean()
            scores.append((abs(z @ yc) / np.sqrt((z @ z) * (yc @ yc)), cols[a], cols[b]))
    scores.sort(reverse=True)
    print(f"\ntop {args.top} raw pairwise products by |corr(xa*xb, y)| on train:")
    for r, (c, a, b) in enumerate(scores[:args.top], 1):
        tag = "true pair" if (a, b) in pairs else ""
        print(f"  {r}. {a}*{b}  {c:.3f}  {tag}")


if __name__ == "__main__":
    main()
