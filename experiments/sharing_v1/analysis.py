"""Paired analysis, grouped development diagnostics and frozen positive-gain selection."""

from collections import defaultdict

import numpy as np
from pilot.evaluator import FEATURES

from .protocol import SEED

COLUMNS = FEATURES + ["length", "val_mse", "overlap"]


def average(xs):
    return float(np.mean(xs)) if len(xs) else None


def interval(values):
    """Descriptive paired bootstrap on task means, conditional on this task mix."""
    if len(values) < 2:
        return None
    draws = np.random.default_rng(SEED).choice(values, (2000, len(values)), replace=True)
    return np.percentile(draws.mean(axis=1), [2.5, 97.5]).tolist()


def delta(treat, ctrl):
    return dict(
        gain=ctrl["risk"] - treat["risk"],
        mse_reduction=ctrl["test_mse"] - treat["test_mse"],
        delta_U=None if ctrl["U"] is None else treat["U"] - ctrl["U"],
    )


def paired(records):
    """No-message controls remain within their checkpoint and repetition."""
    for rec in records:
        for b in rec.get("blocks", []):
            for trial in b["trials"]:
                arms = trial["results"]
                for arm, score in sorted(arms.items()):
                    if arm == "none":
                        continue
                    base = arms["none"]
                    yield dict(
                        task=rec["task"],
                        family=rec["family"],
                        recipient=b["recipient"],
                        stratum=b["stratum"],
                        checkpoint=b["checkpoint"],
                        arm=arm,
                        rep=trial["rep"],
                        **delta(score, base),
                        step1_gain=base["step1"]["risk"] - score["step1"]["risk"],
                    )
                for left, right in (
                    ("early", "late"),
                    ("full", "claim"),
                    ("corrupt", "full"),
                    ("full", "placebo"),
                ):
                    if left in arms and right in arms:
                        yield dict(
                            task=rec["task"],
                            family=rec["family"],
                            recipient=b["recipient"],
                            stratum=b["stratum"],
                            checkpoint=b["checkpoint"],
                            arm=f"{left}_minus_{right}",
                            rep=trial["rep"],
                            **delta(arms[left], arms[right]),
                            step1_gain=arms[right]["step1"]["risk"] - arms[left]["step1"]["risk"],
                        )
        for session in rec.get("sessions", []):
            arms = session["results"]
            for arm, score in sorted(arms.items()):
                if arm == "never":
                    continue
                yield dict(
                    task=rec["task"],
                    family=rec["family"],
                    stratum="team",
                    arm=arm,
                    rep=session["rep"],
                    **delta(score["outcome"], arms["never"]["outcome"]),
                )
            if "learned" in arms:
                for reference in ("always", "novel", "random"):
                    yield dict(
                        task=rec["task"],
                        family=rec["family"],
                        stratum="team",
                        arm="learned_minus_" + reference,
                        rep=session["rep"],
                        **delta(arms["learned"]["outcome"], arms[reference]["outcome"]),
                    )


def health(records):
    """Report failures and denominator changes even if no message is eligible."""
    arms, workers, prefixes = [], [], []
    for rec in records:
        for block in rec.get("blocks", []):
            prefixes.append(block["prefix"])
            for trial in block["trials"]:
                arms.extend(trial["results"].values())
        for session in rec.get("sessions", []):
            for value in session["results"].values():
                workers.extend(value["workers"])

    def count(values):
        return dict(
            count=len(values),
            fallback=sum(v["fallback"] for v in values),
            with_failure=sum(bool(v["failures"]) for v in values),
        )

    return dict(
        checkpoints=count(prefixes),
        continuations=count(arms),
        team_workers=count(workers),
        zero_eligible_tasks=sum(r.get("eligible") == 0 for r in records),
    )


def summary(records):
    groups = defaultdict(lambda: defaultdict(list))
    for row in paired(records):
        groups[row["stratum"] + "/" + row["arm"]][row["task"]].append(row)
    result = {}
    for label, tasks in groups.items():
        gains = [average([r["gain"] for r in rows]) for rows in tasks.values()]
        flat = [r for rows in tasks.values() for r in rows]
        stats = dict(
            tasks=len(tasks),
            comparisons=len(flat),
            gain=average(gains),
            task_bootstrap_95=interval(gains),
            positive_tasks=sum(g > 0 for g in gains),
            negative_tasks=sum(g < 0 for g in gains),
        )
        for metric in ("delta_U", "mse_reduction", "step1_gain"):
            means = [
                average([r[metric] for r in rows if r.get(metric) is not None]) for rows in tasks.values()
            ]
            stats[metric] = average([x for x in means if x is not None])
        if label.endswith("/empty"):
            stats["rms_noise"] = float(np.sqrt(np.mean([r["gain"] ** 2 for r in flat])))
        result[label] = stats
    return result


def labels(records, ratings=None):
    for rec in records:
        for block in rec["blocks"]:
            for arm, info in block["details"].items():
                if arm not in ("d1", "d2"):
                    continue
                trials = [t["results"] for t in block["trials"]]
                changes = [delta(t[arm], t["none"])["gain"] for t in trials]
                obs = dict(info["proxy"])
                if ratings is not None:
                    obs.update({key: ratings[info["pair_id"]][key] for key in FEATURES})
                yield dict(
                    task=rec["task"],
                    checkpoint=block["checkpoint"],
                    arm=arm,
                    group=rec["family"] if rec["family"].startswith("S") else rec["task"],
                    features=obs,
                    gain=average(changes),
                    repetitions=len(changes),
                    pair_id=info["pair_id"],
                )


def fit(rows, columns=COLUMNS):
    # Fit standardization on training groups only. Fixed alpha=1, unpenalized intercept.
    x = np.array([[r["features"][k] for k in columns] for r in rows], dtype=float)
    y = np.array([r["gain"] for r in rows])
    mu, sd = x.mean(axis=0), x.std(axis=0)
    sd[sd < 1e-10] = 1.0
    z = (x - mu) / sd
    beta = np.linalg.solve(z.T @ z + np.eye(len(columns)), z.T @ (y - y.mean()))
    return dict(
        columns=columns,
        mean=mu.tolist(),
        sd=sd.tolist(),
        weights=beta.tolist(),
        intercept=float(y.mean()),
        alpha=1.0,
        threshold=0.0,
    )


def predict(model, obs):
    x = np.array([obs[k] for k in model["columns"]])
    return float(model["intercept"] + ((x - model["mean"]) / model["sd"]) @ model["weights"])


def diagnostics(records, ratings=None):
    rows = list(labels(records, ratings))
    groups = sorted({r["group"] for r in rows})
    if len(groups) < 3:
        raise ValueError("Need at least three eligible source groups for held-out diagnostics")
    for group in groups:
        train = [r for r in rows if r["group"] != group]
        full, agnostic = fit(train), fit(train, ["evidence", "length"])
        for r in rows:
            if r["group"] == group:
                r["predictions"] = dict(
                    ridge=predict(full, r["features"]),
                    source_only=predict(agnostic, r["features"]),
                    constant=full["intercept"],
                    zero=0.0,
                )
    y = np.array([r["gain"] for r in rows])
    diagnostics = {}
    for k in rows[0]["predictions"]:
        p = np.array([r["predictions"][k] for r in rows])
        err = float(np.mean((p - y) ** 2))
        diagnostics[k] = dict(
            rmse=float(np.sqrt(err)), R2=1 - err / float(y.var()) if y.var() > 1e-14 else None
        )
    # Each policy sees at most two messages and a common zero-gain abstention.
    # Include zero-candidate checkpoints with gain zero, including failed donors.
    by_checkpoint = defaultdict(list)
    for r in rows:
        by_checkpoint[r["task"], r["checkpoint"]].append(r)
    policies = defaultdict(list)
    ranks = []
    for rec in records:
        per_task = defaultdict(list)
        for b in rec["blocks"]:
            opts = by_checkpoint[rec["task"], b["checkpoint"]]
            per_task["never"].append(0.0)
            per_task["uniform_send"].append(average([o["gain"] for o in opts]) or 0.0)
            for k in ("novelty", "overlap", "ridge", "source_only", "constant"):

                def value(o):
                    return o["predictions"][k] if k in o["predictions"] else o["features"][k]

                best = max(opts, key=value, default=None)
                per_task[k].append(best["gain"] if best and value(best) > 0 else 0.0)
            if len(opts) == 2 and opts[0]["gain"] != opts[1]["gain"]:
                a, b2 = opts
                d = (a["predictions"]["ridge"] - b2["predictions"]["ridge"]) * (a["gain"] - b2["gain"])
                ranks.append(1.0 if d > 0 else 0.5 if d == 0 else 0.0)
        for name, vals in per_task.items():
            policies[name].append(average(vals))
    ordered = sorted(rows, key=lambda r: r["predictions"]["ridge"])
    bins = [
        dict(
            n=len(idx),
            predicted=average([ordered[i]["predictions"]["ridge"] for i in idx]),
            observed=average([ordered[i]["gain"] for i in idx]),
        )
        for idx in np.array_split(np.arange(len(rows)), min(4, len(rows)))
    ]
    return dict(
        groups=groups,
        labels=len(rows),
        rows=rows,
        predictive=diagnostics,
        local_gain={k: average(v) for k, v in policies.items()},
        calibration=bins,
        rank_accuracy=average(ranks),
        ranked_pairs=len(ranks),
        model=fit(rows),
    )
