"""Evaluator-only term diagnostics. Never call this from a selector or a researcher."""

import numpy as np

from dataset.generate import g_std
from dataset.generate_regime import basis
from pilot.oracle import FORM2TYPE


def credit(finding, term, family):
    form, features = finding["form"], set(finding["features"])
    kind, names = term["type"], term["feature_names"]
    if family == "main":
        return float(FORM2TYPE.get(form) == kind and features == set(names))
    if kind == "lin":
        return float(form == "linear" and names[0] in features)
    if kind == "tanh":
        return {"linear": 0.5, "other_nonlinear": 1.0}.get(form, 0.0) if names[0] in features else 0.0
    if kind == "sin_product":
        return float(set(names) <= features and form in ("interaction", "other_nonlinear"))
    if kind not in ("gated_linear", "gated_square"):
        raise ValueError(kind)
    if set(names) <= features:
        return {"threshold": 1.0, "interaction": 0.5}.get(form, 0.0)
    partial = "linear" if kind == "gated_linear" else "square"
    return 0.5 if names[0] in features and form == partial else 0.0


def covered(problem, findings):
    return [
        i
        for i, term in enumerate(problem.key.get("terms", []))
        if any(f["status"] == "supported" and credit(f, term, problem.family) == 1 for f in findings)
    ]


def grade(problem, discovery, notes, val_predictions=None):
    if "terms" not in problem.key:
        return None
    terms, t = problem.key["terms"], problem.data
    features = set(discovery["features"])
    relevant = {name for term in terms for name in term["feature_names"]}
    touched = [term for term in terms if features.intersection(term["feature_names"])]
    supported = [f for f in notes if f["status"] == "supported"]
    negative = discovery["form"] == "irrelevant"
    if discovery["form"] == "method" or not features:
        truth = None
    elif negative:
        truth = float(not touched)
    else:
        truth = sum(credit(discovery, term, problem.family) for term in touched) / (
            len(touched) + len(features - relevant)
        )
    known = [max((credit(f, term, problem.family) for f in supported), default=0.0) for term in touched]
    conflict = any(
        (
            f["status"] == "supported"
            and (f["form"] == "irrelevant") != negative
            and set(f["features"]).intersection(term["feature_names"])
        )
        or (f["status"] == "refuted" and credit(f, term, problem.family) >= 0.5)
        for term in touched
        for f in notes
    )
    gap = 0.0
    if touched and val_predictions is not None:
        transform = g_std if problem.family == "main" else basis
        B = np.column_stack([transform(term, t.X_val) for term in touched])
        B -= B.mean(axis=0)
        projection = B @ np.linalg.lstsq(B, t.y_val - val_predictions, rcond=None)[0]
        denom = t.mse_mean_val - t.noise_var
        gap = float(np.mean(projection**2) / denom) if denom > 1e-12 else None
    return dict(
        o_true=truth,
        o_known=float(np.mean(known)) if known else 0.0,
        o_conflict=int(conflict),
        o_gap_U=gap,
    )
