"""Synthetic regression tasks with a hidden data-generating process (DGP).

    y = sum_k c_k * g_k(x) + eps,   x_j ~ N(0, 1) iid,   eps ~ N(0, sigma^2)

Each g_k is standardized to mean 0 and variance 1, and no feature appears in
more than one term, so the terms are uncorrelated and c_k^2 is exactly term
k's share of the signal variance (signal variance = 1).

Usage:
    python dataset/generate.py                 # default bank (see README)
    python dataset/generate.py --n_tasks 3 --p 10 --n_lin 2 --n_sq 1 --n_prod 0 --n_thr 1 --name debug
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import norm


def sample_shares(rng, K, alpha, w_min):
    """Dirichlet variance shares, resampled until every share >= w_min."""
    if K * w_min >= 1:
        raise ValueError("K * w_min must be < 1")
    while True:
        w = rng.dirichlet(alpha * np.ones(K))
        if w.min() >= w_min:
            return w


def make_task(seed, p, n_lin, n_sq, n_prod, n_thr, r2_oracle, alpha, w_min):
    rng = np.random.default_rng(seed)
    types = ["lin"] * n_lin + ["sq"] * n_sq + ["prod"] * n_prod + ["thr"] * n_thr
    K = len(types)
    n_rel = n_lin + n_sq + 2 * n_prod + n_thr
    if n_rel > p:
        raise ValueError(f"need {n_rel} relevant features but p={p}")

    rel = list(rng.choice(p, n_rel, replace=False))  # each feature used in at most one term
    w = sample_shares(rng, K, alpha, w_min)
    signs = rng.choice([-1.0, 1.0], K)

    terms = []
    for k, t in enumerate(types):
        feats = [int(rel.pop()) for _ in range(2 if t == "prod" else 1)]
        term = dict(type=t, features=feats, share=float(w[k]), coef=float(signs[k] * np.sqrt(w[k])))
        if t == "thr":
            a = float(rng.uniform(-0.5, 0.5))
            term.update(threshold=a, p_above=float(norm.sf(a)))
        terms.append(term)

    sigma = float(np.sqrt((1 - r2_oracle) / r2_oracle))
    return terms, sigma, rng


def g_std(term, X):
    """Standardized basis function (mean 0, variance 1 under x ~ N(0,1))."""
    f = term["features"]
    if term["type"] == "lin":
        return X[:, f[0]]
    if term["type"] == "sq":
        return (X[:, f[0]] ** 2 - 1) / np.sqrt(2)
    if term["type"] == "prod":
        return X[:, f[0]] * X[:, f[1]]
    q = term["p_above"]
    return ((X[:, f[0]] > term["threshold"]) - q) / np.sqrt(q * (1 - q))


def signal(terms, X):
    return sum(t["coef"] * g_std(t, X) for t in terms)


def fname(j, p):
    return f"x{j + 1:0{len(str(p))}d}"


def raw_equation(terms, p):
    """Human-readable form: y = b0 + sum b_k * raw_k(x) + eps."""
    b0, parts = 0.0, []
    for t in terms:
        c, f = t["coef"], [fname(j, p) for j in t["features"]]
        if t["type"] == "lin":
            parts.append((c, f[0]))
        elif t["type"] == "sq":
            parts.append((c / np.sqrt(2), f"{f[0]}^2"))
            b0 -= c / np.sqrt(2)
        elif t["type"] == "prod":
            parts.append((c, f"{f[0]}*{f[1]}"))
        else:
            s = np.sqrt(t["p_above"] * (1 - t["p_above"]))
            parts.append((c / s, f"1[{f[0]} > {t['threshold']:.3f}]"))
            b0 -= c * t["p_above"] / s
    eq = f"y = {b0:.4f}"
    for b, name in parts:
        eq += f" {'+' if b >= 0 else '-'} {abs(b):.4f}*{name}"
    return eq + " + eps"


def write_csv(path, X, y, p):
    header = ",".join([fname(j, p) for j in range(p)] + ["y"])
    np.savetxt(path, np.column_stack([X, y]), delimiter=",", header=header, comments="", fmt="%.5f")


TASK_CARD = """# Task {task_id}

Predict `y` from the features `{first}` ... `{last}` ({p} features).

- `train.csv`: {n_train} rows, `val.csv`: {n_val} rows. Columns: the features, then `y`.
- Your model is scored on a held-out test set drawn from the same distribution.
- Metric: mean squared error on the test set (lower is better).

Goal: find out how `y` depends on the features and minimize test error.
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default="main", help="bank name; output goes to dataset/<name>/")
    ap.add_argument("--n_tasks", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0, help="task i uses seed (seed, i)")
    ap.add_argument("--p", type=int, default=100)
    ap.add_argument("--n_lin", type=int, default=5)
    ap.add_argument("--n_sq", type=int, default=2)
    ap.add_argument("--n_prod", type=int, default=2)
    ap.add_argument("--n_thr", type=int, default=1)
    ap.add_argument("--r2_oracle", type=float, default=0.5, help="R^2 of the true function; sets sigma")
    ap.add_argument("--alpha", type=float, default=2.0, help="Dirichlet concentration for variance shares")
    ap.add_argument("--w_min", type=float, default=0.03, help="minimum variance share of any term")
    ap.add_argument("--n_train", type=int, default=1000)
    ap.add_argument("--n_val", type=int, default=500)
    ap.add_argument("--n_test", type=int, default=5000)
    ap.add_argument("--out", default=str(Path(__file__).parent))
    args = ap.parse_args()

    bank = Path(args.out) / args.name
    for i in range(args.n_tasks):
        task_seed = [args.seed, i]
        terms, sigma, rng = make_task(task_seed, args.p, args.n_lin, args.n_sq, args.n_prod,
                                      args.n_thr, args.r2_oracle, args.alpha, args.w_min)
        task_id = f"{args.name}_{i:03d}"
        pub, priv = bank / task_id / "public", bank / task_id / "private"
        pub.mkdir(parents=True, exist_ok=True)
        priv.mkdir(parents=True, exist_ok=True)

        for split, n, d in [("train", args.n_train, pub), ("val", args.n_val, pub), ("test", args.n_test, priv)]:
            X = rng.standard_normal((n, args.p))
            y = signal(terms, X) + sigma * rng.standard_normal(n)
            write_csv(d / f"{split}.csv", X, y, args.p)

        (pub / "task_card.md").write_text(TASK_CARD.format(
            task_id=task_id, first=fname(0, args.p), last=fname(args.p - 1, args.p),
            p=args.p, n_train=args.n_train, n_val=args.n_val))

        for t in terms:
            t["feature_names"] = [fname(j, args.p) for j in t["features"]]
        key = dict(
            task_id=task_id, seed=task_seed,
            generator_args={k: v for k, v in vars(args).items() if k != "out"},
            sigma=sigma, noise_var=sigma ** 2, signal_var=1.0, r2_oracle=args.r2_oracle,
            relevant_features=sorted(n for t in terms for n in t["feature_names"]),
            equation_standardized="y = " + " + ".join(
                f"{t['coef']:.4f}*{t['type']}({','.join(t['feature_names'])})" for t in terms) + " + eps",
            equation_raw=raw_equation(terms, args.p),
            terms=terms,
        )
        (priv / "answer_key.json").write_text(json.dumps(key, indent=2))
        print(f"{task_id}: {key['equation_raw']}")


if __name__ == "__main__":
    main()
