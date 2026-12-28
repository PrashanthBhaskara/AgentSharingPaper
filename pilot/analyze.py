"""Pilot analysis: learning curves, discovery overlap, run noise, and the marginal-gain regression."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from evaluator import FEATURES
from oracle import Truth

ORACLE = ["o_true", "o_known", "o_gap_U", "o_conflict"]


def _ols(X, y):
    A = np.column_stack([np.ones(len(X)), X])
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    return b


def _loo_group(df, cols, group):
    yhat = np.full(len(df), np.nan)
    for g in df[group].unique():
        te = (df[group] == g).to_numpy()
        if (~te).sum() <= len(cols) + 1:
            continue
        b = _ols(df.loc[~te, cols].to_numpy(float), df.loc[~te, "tau"].to_numpy(float))
        yhat[te] = np.column_stack([np.ones(te.sum()), df.loc[te, cols].to_numpy(float)]) @ b
    return yhat


def _metrics(y, yhat):
    ok = ~np.isnan(yhat)
    y, yhat = y[ok], yhat[ok]
    if len(y) < 3:
        return {}
    nz = np.abs(y) > 1e-6
    return dict(n=int(len(y)), R2=1 - np.sum((y - yhat) ** 2) / np.sum((y - y.mean()) ** 2),
                RMSE=float(np.sqrt(np.mean((y - yhat) ** 2))),
                sign_acc=float(np.mean(np.sign(y[nz]) == np.sign(yhat[nz]))) if nz.any() else np.nan,
                spearman=float(spearmanr(y, yhat).statistic))


def analyze(run):
    cfg = run.cfg
    truth = Truth(cfg["task"])
    out = run.priv / "analysis"
    out.mkdir(exist_ok=True)
    it = pd.DataFrame([json.loads(l) for l in (run.priv / "iterations.jsonl").read_text().splitlines()])
    main = it[it.kind == "main"]

    print("== Test U~ per main-line iteration (agents never shown this)")
    curve = main.pivot(index="agent", columns="iteration", values="U")
    print(curve.round(3).to_string())
    curve.to_csv(out / "learning_curves.csv")
    best = (main.dropna(subset=["val_mse"]).sort_values("val_mse").groupby("agent").head(1)
            .set_index("agent")[["iteration", "val_mse", "U"]])
    print("\n== Best-by-validation submission per agent\n" + best.round(4).to_string())
    print("\n== Iteration health: status counts, explore runs, notebook written")
    print(main.groupby("status").size().to_string())
    print(f"mean explore runs {main.explore_used.mean():.2f}; notebook written {main.notebook_written.mean():.0%}")

    agents = run.agents()
    print("\n== Findings by grade (final notebooks; answer-key grading)")
    g = pd.DataFrame([dict(agent=n, status=f["status"], grade=truth.grade_finding(f))
                      for n, w in agents.items() for f in w.findings])
    if len(g):
        print(pd.crosstab([g.agent], [g.status, g.grade]).to_string())
    found = {n: truth.terms_found(w.findings) for n, w in agents.items()}
    all_terms = [truth.term_name(t) for t in truth.terms]
    print("\n== True terms found (supported findings)")
    print(pd.DataFrame({n: [int(t in s) for t in all_terms] for n, s in found.items()}, index=all_terms).to_string())
    union = set().union(*found.values())
    print("\nOLS on own found terms, test U~: " +
          ", ".join(f"{n.split('_')[1]}={truth.union_utility(s):.3f}" for n, s in found.items()))
    print(f"OLS on UNION of found terms ({len(union)}/{len(all_terms)}): U~={truth.union_utility(union):.3f}"
          f"   (best single agent's actual best: {best.U.max():.3f})")

    ef = run.priv / "empty_forks.jsonl"
    rows_by = {(r["agent"], r["iteration"]): r for r in it.to_dict("records")}
    if ef.exists():
        diffs = []
        for e in (json.loads(l) for l in ef.read_text().splitlines()):
            f, c = rows_by.get((e["fork"], e["t"] + 1)), rows_by.get((e["recipient"], e["t"] + 1))
            if f and c and f["U"] is not None and c["U"] is not None:
                diffs.append(f["U"] - c["U"])
        if diffs:
            d = np.array(diffs)
            print(f"\n== Run noise from {len(d)} empty forks: sd(U_empty - U_main) = {d.std(ddof=1):.4f} "
                  f"-> per-run sd ~ {d.std(ddof=1) / np.sqrt(2):.4f}; mean diff {d.mean():+.4f}")

    pairs = pd.DataFrame(run.pairs().values())
    if pairs.empty or "tau" not in pairs:
        print("\n(no completed pairs yet)")
        return
    pairs = pairs.dropna(subset=["tau"]).copy()
    for f in FEATURES:
        pairs[f] = pairs["llm"].map(lambda s: s.get(f) if isinstance(s, dict) else np.nan)
    for f in ORACLE:
        pairs[f] = pairs["oracle"].map(lambda s: s[f])
    pairs.drop(columns=["discovery", "oracle", "llm", "fork_new_findings"], errors="ignore").to_csv(
        out / "pairs.csv", index=False)
    print(f"\n== {len(pairs)} completed pairs; tau = U_treat - U_ctrl")
    print(pairs.groupby("grade")["tau"].describe()[["count", "mean", "std", "min", "max"]].round(4).to_string())

    for name, cols in [("LLM evaluator features", FEATURES), ("oracle features", ORACLE)]:
        d = pairs.dropna(subset=cols)
        d = d.loc[:, ~d.columns.duplicated()]
        usable = [c for c in cols if d[c].std() > 0]
        if len(d) < len(usable) + 3:
            print(f"\n-- {name}: too few pairs ({len(d)}) for a regression")
            continue
        b = _ols(d[usable].to_numpy(float), d.tau.to_numpy(float))
        sd = d[usable].std().to_numpy()
        print(f"\n-- Regression on {name} (n={len(d)}); coef and coef*sd:")
        print(pd.DataFrame({"b": b[1:], "b*sd": b[1:] * sd}, index=usable).round(4).to_string())
        res = {grp: _metrics(d.tau.to_numpy(float), _loo_group(d, usable, grp))
               for grp in ("recipient", "source", "t")}
        print("leave-one-group-out:\n" + pd.DataFrame(res).T.round(3).to_string())
    if pairs[FEATURES].notna().all(axis=None):
        print("\n-- Evaluator vs oracle (Spearman)")
        print(pairs[FEATURES + ORACLE].corr(method="spearman").loc[FEATURES, ORACLE].round(2).to_string())
