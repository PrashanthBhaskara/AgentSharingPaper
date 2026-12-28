"""Ground-truth grading from the answer key (analysis only; never shown to agents).

grade_finding:   what a finding really is (true term, right feature / wrong form, spurious, ...)
oracle_features: answer-key versions of the evaluator's features for a (discovery, recipient) pair
terms_found:     which true terms an agent has as `supported` findings
union_utility:   U~ of OLS on the union of true terms found by a set of agents
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dataset"))
from generate import g_std  # noqa: E402

FORM2TYPE = {"linear": "lin", "square": "sq", "interaction": "prod", "threshold": "thr"}


class Truth:
    def __init__(self, task_dir):
        task_dir = Path(task_dir)
        self.key = json.loads((task_dir / "private" / "answer_key.json").read_text())
        self.terms = self.key["terms"]
        self.relevant = set(self.key["relevant_features"])
        tr = pd.read_csv(task_dir / "public" / "train.csv")
        va = pd.read_csv(task_dir / "public" / "val.csv")
        te = pd.read_csv(task_dir / "private" / "test.csv")
        self.cols = [c for c in tr.columns if c != "y"]
        self.Xtr, self.ytr = tr[self.cols].to_numpy(), tr["y"].to_numpy()
        self.Xva, self.yva = va[self.cols].to_numpy(), va["y"].to_numpy()
        self.Xte, self.yte = te[self.cols].to_numpy(), te["y"].to_numpy()
        self.noise_var = self.key["noise_var"]
        self.mse_mean_val = float(np.mean((self.yva - self.ytr.mean()) ** 2))
        self.mse_mean_test = float(np.mean((self.yte - self.ytr.mean()) ** 2))

    def term_name(self, t):
        return f"{t['type']}({','.join(t['feature_names'])})"

    def match(self, finding):
        """True term exactly matching the finding's (form, features), else None."""
        ty, feats = FORM2TYPE.get(finding["form"]), set(finding["features"])
        for t in self.terms:
            if t["type"] == ty and set(t["feature_names"]) == feats:
                return t
        return None

    def overlapping(self, finding):
        feats = set(finding["features"])
        return [t for t in self.terms if feats & set(t["feature_names"])]

    def grade_finding(self, f):
        feats = set(f["features"])
        if f["form"] == "method" or not feats:
            return "method"
        if f["form"] == "irrelevant":
            return "false_negative" if feats & self.relevant else "correct_negative"
        if self.match(f) is not None:
            return "true_term"
        if self.overlapping(f):
            return "wrong_form"
        return "spurious"

    def oracle_features(self, discovery, recipient_findings, recipient_val_preds):
        """Answer-key analogues of the evaluator features.

        o_true:      1 true term / correct negative, 0.5 wrong form, 0 spurious / false negative, nan method
        o_known:     1 if the recipient already has a supported finding on the same features
        o_gap_U:     U~-units of validation MSE the recipient could remove by adding the true term(s)
                     the discovery points at, given its current predictions (0 if none / no model)
        o_conflict:  1 if the discovery says 'irrelevant' about features the recipient marks supported
                     (or vice versa)
        """
        g = self.grade_finding(discovery)
        o_true = {"true_term": 1.0, "correct_negative": 1.0, "wrong_form": 0.5,
                  "spurious": 0.0, "false_negative": 0.0}.get(g, np.nan)
        feats = set(discovery["features"])
        sup = [f for f in recipient_findings if f["status"] == "supported"]
        same = [f for f in sup if set(f["features"]) == feats]
        o_known = float(bool(same))
        o_conflict = float(any((f["form"] == "irrelevant") != (discovery["form"] == "irrelevant") for f in same))
        o_gap = 0.0
        if recipient_val_preds is not None and discovery["form"] != "irrelevant":
            resid = self.yva - recipient_val_preds
            for t in self.overlapping(discovery):
                b = g_std(t, self.Xva)
                b = b - b.mean()
                o_gap += float((resid @ b) ** 2 / (b @ b)) / len(resid)
            o_gap /= (self.mse_mean_val - self.noise_var)
        return dict(grade=g, o_true=o_true, o_known=o_known, o_gap_U=o_gap, o_conflict=o_conflict)

    def terms_found(self, findings):
        out = set()
        for f in findings:
            if f["status"] == "supported":
                t = self.match(f)
                if t is not None:
                    out.add(self.term_name(t))
        return out

    def union_utility(self, term_names):
        """Test U~ of OLS fit on train using exactly these true terms (plus intercept)."""
        ts = [t for t in self.terms if self.term_name(t) in term_names]
        A = lambda X: np.column_stack([np.ones(len(X))] + [g_std(t, X) for t in ts])
        beta, *_ = np.linalg.lstsq(A(self.Xtr), self.ytr, rcond=None)
        mse = float(np.mean((self.yte - A(self.Xte) @ beta) ** 2))
        return (self.mse_mean_test - mse) / (self.mse_mean_test - self.noise_var)
