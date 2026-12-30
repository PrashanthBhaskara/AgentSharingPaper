"""Independently score the archived dev_00 predictions. Run from the repository root.

python -B research/reports/2026-12-30/dev00_v1/verify.py
No model calls, model code execution, refitting, or disk writes. The local runs/
archives are required. Compare stdout to metrics.json when sharing locally.
"""
from pathlib import Path
import hashlib
import itertools
import json
import math
import sys

import numpy as np

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from dataset.generate_regime import make_task

BASE = ROOT / "runs/dhruv_v1"
RUN = "dev00-codex-20261230-v1"
WORK = BASE / RUN
PREFIX = BASE / "dhruv-prefix-20261230-v1"
FORK = BASE / (RUN + "-forks")
FINAL = BASE / (RUN + "-report")
EPS = 1e-10
FIELDS = ("risk", "test_mse", "U", "val_mse")


def read(file):
    return json.loads(file.read_bytes())


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def audit(path):
    hashes = read(path / "complete.json")["hashes"]
    actual = {str(p.relative_to(path)): sha(p) for p in path.rglob("*")
              if p.is_file() and p != path / "complete.json"}
    assert hashes == actual
    assert read(path / "manifest.json")["config"]["fingerprint"] == read(WORK / "design.json")["fingerprint"]


def error(x, y):
    assert x.shape == y.shape and np.isfinite(x).all() and np.isfinite(y).all()
    d = x - y
    return float(d @ d / len(d))


def assert_close(a, b):
    assert math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-12), (a, b)


def truth():
    # Recreate splits independently of the scoring and task adapter code.
    terms = make_task([20261230, 0, 0])
    records = {}
    for k, n in enumerate([1500, 750, 10000], 1):
        rng = np.random.default_rng([20261230, 0, k])
        x = rng.normal(size=(n, 100))
        signal = np.zeros(n)
        for t in terms:
            kind = t["type"]
            cols = t["features"]
            a = x[:, cols[0]]
            if kind == "lin":
                value = a
            elif kind == "tanh":
                value = np.tanh(a * t["scale"]) / t["std"]
            elif kind == "sin_product":
                value = np.sin(t["scale"] * a * x[:, cols[1]]) / t["std"]
            else:
                assert kind in ("gated_linear", "gated_square")
                b = x[:, cols[1]]
                payload = a if kind == "gated_linear" else (a*a-1) / math.sqrt(2)
                gate = (b > t["threshold"]) == t["above"]
                value = np.where(gate, payload, 0.0) / math.sqrt(t["gate_probability"])
            signal += t["coef"] * value
        records[k] = x, signal + rng.normal(scale=math.sqrt(3/7), size=n), signal
    for stage in (PREFIX, FORK):
        with np.load(stage / "grader/data.npz", allow_pickle=False) as d:
            assert set(d.files) == {"columns", "X_train", "X_val", "X_test", "y_train"}
            assert list(d["columns"]) == [f"x{i:03d}" for i in range(1, 101)]
            for i, label in enumerate(["train", "val", "test"], 1):
                assert np.array_equal(d["X_" + label], records[i][0])
            np.testing.assert_allclose(d["y_train"], records[1][1], rtol=0, atol=1e-13)
    return records[1][1], records[2][1], records[3][1], records[3][2]


def average(values):
    values = list(values)
    return math.fsum(values) / len(values) if values else None


def signs(values):
    values = list(values)
    return dict(helped=sum(v > EPS for v in values), hurt=sum(v < -EPS for v in values),
                tied=sum(abs(v) <= EPS for v in values))


def group(rows):
    if not rows:
        return dict(n=0)
    cols = ("control", "message", "gain", "replay_gain", "midpoint_gain", "step1_gain",
            "mse_reduction", "delta_U", "noisy_control", "noisy_message")
    result = {k: average(r[k] for r in rows) for k in cols}
    result["reduction_pct"] = 100 * result["gain"] / result["control"]
    return dict(n=len(rows), **result, **signs(r["gain"] for r in rows))


def verify():
    for archive in (PREFIX, FORK, FINAL):
        audit(archive)
    y_tr, y_va, y_te, mean = truth()
    null = error(y_te, np.full_like(y_te, y_tr.mean()))
    initial, replies = read(FORK / "responses.json"), read(FINAL / "responses.json")
    details = read(FORK / "details.json")
    blocks = {b["recipient"]: b for b in read(FINAL / "outcomes.json")["blocks"]}
    pairs = {(p["recipient"], p["arm"]): p for p in read(FINAL / "paired.json")}
    attempts, costs, counts = {}, [], {}
    model_hashes, pred_hashes, ids = [], [], set()
    exploration_errors, submission_errors, job_times = [], [], []
    for stage, target, label in [(PREFIX, FORK, "prefix"), (FORK, FINAL, "forks")]:
        assignments = read(stage / "assignments.json")
        records = read(WORK / (label + "_audit.json"))
        counts[label] = len(assignments)
        assert {j["id"] for j in assignments} == set(records)
        for j in assignments:
            role, arm, uid = j["role"], j["arm"], j["id"]
            assert uid not in ids and (role, arm) not in attempts
            ids.add(uid)
            rec = initial[role] if label == "prefix" else replies[uid]
            seen = read(stage / "jobs" / uid / "checkpoint.json")
            assert seen == {"state": j["state"], "message": j["message"]}
            assert j["state"] == (None if label == "prefix" else initial[role]["state"])
            if arm.startswith("d"):
                donor = details[role][arm]["sender"]
                assert role != donor and donor in {"transform", "interaction"}
                report = next(f for f in initial[donor]["state"]["notebook"]["findings"]
                              if f["status"] == "supported")
                keys = ("claim", "form", "features", "evidence", "conditions", "limitations")
                assert j["message"] == {k: report[k] for k in keys}
            else:
                assert j["message"] is None
            raw = target / "raw" / uid
            usage = read(raw / "usage.json")
            assert usage == rec["usage"] == records[uid]["usage"]
            assert sha(raw / "trace.json") == records[uid]["trace"]
            assert usage["usd"] == 0 and usage["model"] == "gpt-6.3-astra"
            assert len(read(raw / "trace.json")["turns"]) == 2
            costs.append(usage)
            if records[uid]["explore_exit"] != 0:
                exploration_errors.append([role, arm])
            failed = usage["status"] != "ok"
            if failed:
                submission_errors.append([role, arm, usage["status"]])
                va, te = np.full_like(y_va, y_tr.mean()), np.full_like(y_te, y_tr.mean())
            else:
                pred = raw / "grade/predictions.npz"
                assert read(raw / "grade/receipt.json") == dict(model=sha(raw / "model.py"),
                    data=sha(stage / "grader/data.npz"), predictions=sha(pred))
                model_hashes.append(sha(raw / "model.py"))
                with np.load(pred, allow_pickle=False) as data:
                    va, te = data["val"], data["test"]
                    job_times.append(float(data["t_total"]))
                    pred_hashes.append(hashlib.sha256(va.tobytes() + te.tobytes()).hexdigest())
            mse = error(te, y_te)
            score = dict(val_mse=error(va, y_va), test_mse=mse, risk=error(te, mean),
                         U=(null - mse) / (null - 3/7), failed=failed)
            for key in FIELDS:
                assert_close(score[key], rec["outcome"][key])
            attempts[role, arm] = score
    assert len(initial) == len(blocks) == 5
    comparisons, roles, chosen = [], {}, {}
    for role, block in blocks.items():
        prefix = attempts[role, "prefix"]
        assert len(block["trials"]) == 1
        arms = block["trials"][0]["results"]
        assert set(arms) == {"none", "empty"} | set(details[role])
        for arm, stored in arms.items():
            attempt = attempts[role, arm]
            keep = not prefix["failed"] and (attempt["failed"] or prefix["val_mse"] <= attempt["val_mse"])
            result = prefix if keep else attempt
            assert keep == stored["retained_prefix"]
            for key in FIELDS:
                assert_close(stored[key], result[key])
                assert_close(stored["step1"][key], attempt[key])
            chosen[role, arm] = result
        base, replay = chosen[role, "none"], chosen[role, "empty"]
        assert_close(base["risk"] - replay["risk"], pairs[role, "empty"]["gain"])
        roles[role] = dict(prefix=prefix["risk"], control=base["risk"], replay=replay["risk"],
                           replay_difference=base["risk"] - replay["risk"],
                           retained=[a for a in arms if arms[a]["retained_prefix"]])
        for arm, meta in details[role].items():
            tr = chosen[role, arm]
            gain = base["risk"] - tr["risk"]
            alt = replay["risk"] - tr["risk"]
            row = dict(sender=meta["sender"], recipient=role, arm=arm, control=base["risk"],
                       message=tr["risk"], gain=gain, replay_gain=alt, midpoint_gain=(gain+alt)/2,
                       step1_gain=attempts[role, "none"]["risk"]-attempts[role, arm]["risk"],
                       noisy_control=base["test_mse"], noisy_message=tr["test_mse"],
                       mse_reduction=base["test_mse"]-tr["test_mse"], delta_U=tr["U"]-base["U"],
                       retained_prefix=arms[arm]["retained_prefix"])
            for key in ("gain", "step1_gain", "delta_U", "mse_reduction"):
                assert_close(row[key], pairs[role, arm][key])
            comparisons.append(row)
    assert len(pairs) == len(comparisons) + 5
    by_role = {k: group([x for x in comparisons if x["recipient"] == k]) for k in roles}
    by_sender = {k: group([x for x in comparisons if x["sender"] == k])
                 for k in ("transform", "interaction")}
    sensitivity = {k: group([x for x in comparisons if x["recipient"] != k])["gain"] for k in roles}
    # Enumerate every consistent assignment of which independent no-send draw to use per role.
    selections = []
    for bits in itertools.product(("gain", "replay_gain"), repeat=len(roles)):
        arm = dict(zip(roles, bits))
        selections.append(average(x[arm[x["recipient"]]] for x in comparisons))
    totals = {k:sum(r[k] for r in costs) for k in
              ("input_tokens", "cached_tokens", "output_tokens", "usd", "seconds", "explorations")}
    totals.update(jobs=len(ids), turns=2*len(ids), distinct_sources=len(set(model_hashes)),
                  distinct_predictions=len(set(pred_hashes)), fit_predict_s=sum(job_times),
                  exploration_errors=exploration_errors, submission_errors=submission_errors)
    return dict(run=RUN, counts=counts, cost=totals, overall=group(comparisons), checkpoints=roles,
                rms_replay=math.sqrt(average(v["replay_difference"]**2 for v in roles.values())),
                by_sender=by_sender, by_recipient=by_role, comparisons=comparisons,
                equal_recipient_gain=average(x["gain"] for x in by_role.values() if x["n"]),
                leave_recipient_out=sensitivity,
                alternative_controls=dict(min=min(selections), max=max(selections), **signs(selections)),
                against_both=dict(helped=sum(min(r["gain"], r["replay_gain"])>EPS for r in comparisons),
                                  hurt=sum(max(r["gain"], r["replay_gain"])<-EPS for r in comparisons)),
                attempts={k+"/"+a: v for (k,a),v in attempts.items()})


if __name__ == "__main__":
    assert __debug__, "Checks must be enabled"
    print(json.dumps(verify(), indent=2, sort_keys=True, allow_nan=False))
