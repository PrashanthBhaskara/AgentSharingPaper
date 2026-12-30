"""Development tasks, hidden references, and the two scoring conventions."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np

from dataset import generate, generate_regime
from harness.evaluate import Task, load_task

ROOT = Path.cwd()
MAIN = [f"main_{i:03d}" for i in range(10)]
FROZEN = "regime_v1_000"
CORE = [f"S{i:02d}_{j}" for i in range(1, 7) for j in range(4)]
STRESS = [f"S{i:02d}_0" for i in range(7, 13)]
REGIME = [f"dev_{i:02d}" for i in range(16)]
TASK_IDS = MAIN + [FROZEN] + CORE + STRESS + REGIME
# (signal multiplier, noise sd). Variant 0 implements the reference card.
VARIANTS = [(1.0, 0.5), (-0.75, 0.35), (1.25, 0.75), (-1.5, 1.0)]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def mse(y, p):
    p = np.asarray(p)
    if p.shape != y.shape or not np.isfinite(p).all():
        raise ValueError("Invalid prediction vector")
    return float(np.mean(np.square(y - p)))


@dataclass
class Problem:
    data: Task
    mean: np.ndarray
    key: dict
    family: str

    @property
    def name(self):
        return self.data.task_id

    def fingerprint(self):
        t = self.data
        h = hashlib.sha256(json.dumps([t.columns, self.key], sort_keys=True).encode())
        for a in (t.X_train, t.y_train, t.X_val, t.y_val, t.X_test, t.y_test, self.mean):
            h.update(str((a.shape, a.dtype)).encode())
            h.update(a.tobytes())
        return h.hexdigest()

    def score(self, preds):
        t = self.data
        loss = mse(t.y_test, preds)
        denom = t.mse_mean_test - t.noise_var
        return dict(
            risk=mse(self.mean, preds), test_mse=loss, U=float(t.utility(loss)) if denom > 1e-12 else None
        )


def card_sample(i, rng, n, scale, sigma, order, target):
    """S10 changes only the test joint law. S12 integrates out the missing variable."""
    x = rng.standard_normal((n, len(order)))
    if i in (5, 7):
        x = rng.uniform(-1, 1, x.shape)
    if i == 6:
        x[:, 0] = rng.uniform(-np.pi, np.pi, n)
    if i == 8:
        x[:, 1] = 0.95 * x[:, 0] + np.sqrt(1 - 0.95**2) * x[:, 1]
    if i == 10:
        x[:, 1] = np.sqrt(1.01) * x[:, 1] if target else x[:, 0] + 0.1 * x[:, 1]
    if i == 11:
        x = rng.integers(0, 2, x.shape).astype(float)
    a, b = x[:, 0], x[:, 1]
    if i == 1:
        f = 2 * a - b
    elif i == 2:
        f = 2 * a + 3 * b**2 + 1.5 * x[:, 2] * x[:, 3]
    elif i == 3:
        f = 3 * (a**2 - 1)
    elif i == 4:
        f = 2 * a * b
    elif i == 5:
        f = 2 * np.sign(a)
    elif i == 6:
        f = 2 * np.sin(a)
    elif i in (7, 8, 9, 10):
        f = 2 * a
    elif i == 11:
        f = 2.0 * (a != b)
    elif i == 12:
        mask = rng.integers(0, 2, n)
        observed = np.column_stack([a, mask * b, mask])
        conditional = 2 * a + 3 * (mask * b**2 + 1 - mask)
        return observed, 2 * a + 3 * b**2 + sigma * rng.standard_normal(n), conditional
    else:
        raise ValueError(i)
    f = scale * f
    noise = sigma * rng.standard_normal(n)
    if i == 7:
        noise *= np.sqrt(1 + 3 * b**2)
    return x[:, order], f + noise, f


def create(name):
    if name not in TASK_IDS:
        raise ValueError(f"Unregistered development task: {name}")
    if name in MAIN or name == FROZEN:
        family = "main" if name in MAIN else "regime_v1"
        folder = ROOT / "dataset" / family / name
        t = load_task(folder)
        key = json.loads((folder / "private/answer_key.json").read_text())
        signal = generate.signal if family == "main" else generate_regime.signal
        return Problem(t, signal(key["terms"], t.X_test), key, family)

    if name in REGIME:
        index = REGIME.index(name)
        seed = [20261230, index]
        terms = generate_regime.make_task(seed + [0])
        family, p, noise = "regime_v1", 100, 3 / 7
        key = dict(seed=seed, terms=terms, noise_var=noise, family=family)
        splits = []
        for k, n in enumerate((1500, 750, 10000), 1):
            rng = np.random.default_rng(seed + [k])
            x = rng.standard_normal((n, p))
            f = generate_regime.signal(terms, x)
            splits.append((x, f + np.sqrt(noise) * rng.standard_normal(n), f))
    else:
        family, j = name.split("_")
        i, variant = int(family[1:]), int(j)
        seed = [20261230, i, variant]
        p = {9: 24, 12: 3}.get(i, 6)
        scale, sigma = VARIANTS[variant]
        order = np.arange(p) if not variant else np.random.default_rng(seed).permutation(p)
        noise = {7: 0.5, 12: 9.25}.get(i, sigma**2)
        key = dict(
            seed=seed, family=family, scale=scale, sigma=sigma, order=order.tolist(), noise_var=noise
        )
        sizes = (32 if i == 9 else 256, 128, 4096)
        splits = [
            card_sample(i, np.random.default_rng(seed + [k]), n, scale, sigma, order, k == 3)
            for k, n in enumerate(sizes, 1)
        ]
    (xt, yt, _), (xv, yv, _), (xe, ye, fe) = splits
    t = Task(name, [f"x{k + 1:03d}" for k in range(p)], xt, yt, xv, yv, xe, ye, noise)
    return Problem(t, fe, key, family)


def baselines(problem):
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.linear_model import LassoCV, LinearRegression

    t = problem.data
    rows = {}

    def record(name, val, test):
        rows[name] = dict(val_mse=mse(t.y_val, val), **problem.score(test))

    record("mean", np.full_like(t.y_val, t.y_train.mean()), np.full_like(t.y_test, t.y_train.mean()))
    for name, reg in [
        ("lasso", LassoCV(cv=5, random_state=0)),
        ("trees", GradientBoostingRegressor(n_estimators=40, max_depth=3, random_state=0)),
    ]:
        reg.fit(t.X_train, t.y_train)
        record(name, reg.predict(t.X_val), reg.predict(t.X_test))
    if "terms" in problem.key:
        transform = generate.g_std if problem.family == "main" else generate_regime.basis

        def design(x):
            return np.column_stack([transform(term, x) for term in problem.key["terms"]])

        fitted = LinearRegression().fit(design(t.X_train), t.y_train)
        record("privileged_basis_ols", fitted.predict(design(t.X_val)), fitted.predict(design(t.X_test)))
    rows["privileged_function"] = problem.score(problem.mean)
    return rows
