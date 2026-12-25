"""Generate the experimental regime-regression bank; separate from the original DGP.

All inputs are independent standard Gaussians. Basis functions have population
mean zero and variance one. Different terms are uncorrelated, including the
conditional terms that share a gate (their payloads are independent and centered).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import roots_hermitenorm
from scipy.stats import norm

try:
    from .generate import TASK_CARD, fname, write_csv
except ImportError:
    from generate import TASK_CARD, fname, write_csv


def basis(term, X):
    f = term["features"]
    kind = term["type"]
    if kind == "lin":
        return X[:, f[0]]
    if kind == "tanh":
        return np.tanh(term["scale"] * X[:, f[0]]) / term["std"]
    if kind == "sin_product":
        return np.sin(term["scale"] * X[:, f[0]] * X[:, f[1]]) / term["std"]
    gate = X[:, f[1]] > term["threshold"]
    if not term["above"]:
        gate = ~gate
    payload = X[:, f[0]]
    if kind == "gated_square":
        payload = (payload ** 2 - 1) / np.sqrt(2)
    return payload * gate / np.sqrt(term["gate_probability"])


def signal(terms, X):
    return sum(t["coef"] * basis(t, X) for t in terms)


def make_task(seed, p=100):
    if p < 14:
        raise ValueError("need at least 14 features")
    rng = np.random.default_rng(seed)
    f = [int(j) for j in rng.choice(p, 14, replace=False)]
    nodes, weights = roots_hermitenorm(160)
    terms = []

    def add(kind, features, share, **kwargs):
        terms.append(dict(type=kind, features=features, share=share,
                          coef=float(rng.choice([-1, 1]) * np.sqrt(share)), **kwargs))

    for j in f[:2]:
        add("lin", [j], .075)
    for j in f[2:4]:
        scale = float(rng.uniform(1, 2))
        std = float(np.sqrt(np.dot(weights, np.tanh(scale * nodes) ** 2) / np.sqrt(2 * np.pi)))
        add("tanh", [j], .075, scale=scale, std=std)
    for a, b in [(f[4], f[5]), (f[6], f[7])]:
        scale = float(rng.uniform(.8, 1.4))
        std = float(np.sqrt((1 - 1 / np.sqrt(1 + 4 * scale ** 2)) / 2))
        add("sin_product", [a, b], .10, scale=scale, std=std)
    for payload, square, gate_feature in [(f[8], f[10], f[12]), (f[9], f[11], f[13])]:
        threshold = float(rng.uniform(-.5, .5))
        q = float(norm.sf(threshold))
        add("gated_linear", [payload, gate_feature], .125, threshold=threshold,
            above=True, gate_probability=q)
        add("gated_square", [square, gate_feature], .125, threshold=threshold,
            above=False, gate_probability=1 - q)
    for t in terms:
        t["feature_names"] = [fname(j, p) for j in t["features"]]
    return terms


def generate(out, name="regime_v1", seed=20261223, n_tasks=1, p=100,
             n_train=1500, n_val=750, n_test=10000, r2_oracle=.7):
    if not 0 < r2_oracle < 1:
        raise ValueError("r2_oracle must lie strictly between 0 and 1")
    bank = Path(out) / name
    # Refuse accidental replacement of datasets or results from an earlier pilot.
    if bank.exists():
        raise FileExistsError(bank)
    for i in range(n_tasks):
        task_id = f"{name}_{i:03d}"
        terms = make_task([seed, i, 0], p)
        noise_var = (1 - r2_oracle) / r2_oracle
        pub, priv = bank / task_id / "public", bank / task_id / "private"
        pub.mkdir(parents=True)
        priv.mkdir(parents=True)
        for k, (split, n, dest) in enumerate([
            ("train", n_train, pub), ("val", n_val, pub), ("test", n_test, priv)
        ]):
            rng = np.random.default_rng([seed, i, k + 1])
            X = rng.standard_normal((n, p))
            y = signal(terms, X) + np.sqrt(noise_var) * rng.standard_normal(n)
            write_csv(dest / f"{split}.csv", X, y, p)
        (pub / "task_card.md").write_text(TASK_CARD.format(
            task_id=task_id, first=fname(0, p), last=fname(p - 1, p),
            p=p, n_train=n_train, n_val=n_val))
        key = dict(task_id=task_id, seed=seed, task_index=i, family="regime_v1",
                   p=p, n_train=n_train, n_val=n_val, n_test=n_test,
                   noise_var=noise_var, sigma=float(np.sqrt(noise_var)), signal_var=1.,
                   r2_oracle=r2_oracle, terms=terms,
                   relevant_features=sorted({n for t in terms for n in t["feature_names"]}),
                   generator="dataset/generate_regime.py",
                   notes="Use basis() for exact functions; original pilot/oracle.py does not grade this family.")
        (priv / "answer_key.json").write_text(json.dumps(key, indent=2) + "\n")
        print(f"Created {bank / task_id}")
    return bank


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path(__file__).parent)
    ap.add_argument("--name", default="regime_v1")
    ap.add_argument("--seed", type=int, default=20261223)
    ap.add_argument("--n_tasks", type=int, default=1)
    args = ap.parse_args()
    generate(**vars(args))
