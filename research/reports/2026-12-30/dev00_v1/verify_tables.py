"""Recheck the small, shareable tables with Python's standard library only.

Run with python -B verify_tables.py from any directory. To check the raw predictions
and labels independently on the original machine, use verify.py at the repo root.
"""
from collections import Counter, defaultdict
import csv
import itertools
import json
import math
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parent


def rows(name):
    with (BASE / name).open(newline="") as f:
        return list(csv.DictReader(f))


def equal(x, y):
    assert math.isclose(float(x), float(y), abs_tol=1e-11, rel_tol=1e-11), (x, y)


def verify():
    jobs = rows("dispatch.csv")
    edges = rows("comparisons.csv")
    agg = json.loads((BASE / "metrics.json").read_text())
    run = json.loads((BASE / "run_record.json").read_text())
    assert len(jobs) == len({r["job_id"] for r in jobs}) == run["unique_jobs"] == 23
    assert len({r["final_prompt_sha256"] for r in jobs}) == len(jobs)
    assert len({r["model"] for r in jobs}) == 1
    assert run["completed_turns"] == 46 and run["account"]["credits_unchanged"]
    for key in ("input_tokens", "output_tokens", "cached_tokens", "usd"):
        equal(sum(float(r[key]) for r in jobs), agg["cost"][key])
    grouped = defaultdict(dict)
    initial = defaultdict(list)
    for r in jobs:
        who, arm = r["recipient"], r["arm"]
        assert arm not in grouped[who]
        grouped[who][arm] = r
        initial[r["first_prompt_sha256"]].append((who, arm))
    assert len(grouped) == 5 and len(initial) == len(jobs) - 5
    assert Counter(len(v) for v in initial.values()) == {1: 13, 2: 5}
    for pair in initial.values():
        if len(pair) == 2:
            assert pair[0][0] == pair[1][0] and {x[1] for x in pair} == {"none", "empty"}
    assert len(edges) == len({(e["sender"], e["recipient"]) for e in edges}) == 8
    assert Counter(r["sender"] for r in edges) == {"transform": 4, "interaction": 4}
    assert all(e["recipient"] != e["sender"] for e in edges)
    assert len({r["packet_sha256"] for r in jobs if r["sender"]}) == 2
    for role, arms in grouped.items():
        assert len({r["checkpoint_sha256"] for a, r in arms.items() if a != "prefix"}) == 1
        assert {"prefix", "none", "empty"} <= set(arms)
        assert arms["none"]["first_prompt_sha256"] == arms["empty"]["first_prompt_sha256"]

    def selected(role, arm):
        before = grouped[role]["prefix"]
        after = grouped[role][arm]
        if before["status"] == "ok" and (after["status"] != "ok" or
                float(before["val_mse"]) <= float(after["val_mse"])):
            return before
        return after

    def risk(role, arm):
        return float(selected(role, arm)["risk"])

    by_role = defaultdict(list)
    for e in edges:
        r, a = e["recipient"], e["arm"]
        assert grouped[r][a]["sender"] == e["sender"]
        delta = risk(r, "none") - risk(r, a)
        equal(e["gain"], delta)
        equal(e["control"], risk(r, "none"))
        equal(e["message"], risk(r, a))
        equal(e["replay_gain"], risk(r, "empty") - risk(r, a))
        equal(e["delta_U"], float(selected(r, a)["U"]) - float(selected(r, "none")["U"]))
        equal(e["mse_reduction"], float(selected(r, "none")["test_mse"]) - float(selected(r, a)["test_mse"]))
        equal(e["step1_gain"], float(grouped[r]["none"]["risk"]) - float(grouped[r][a]["risk"]))
        by_role[r].append(delta)
    for key in ("gain", "control", "message", "replay_gain", "midpoint_gain", "delta_U", "step1_gain", "mse_reduction"):
        equal(agg["overall"][key], mean(float(e[key]) for e in edges))
    equal(mean(mean(group) for group in by_role.values()), agg["equal_recipient_gain"])
    equal(math.sqrt(mean((risk(r, "none")-risk(r, "empty"))**2 for r in grouped)), agg["rms_replay"])
    choices = []
    for pick in itertools.product(["none", "empty"], repeat=len(grouped)):
        match = dict(zip(grouped, pick))
        choices.append(mean(risk(e["recipient"], match[e["recipient"]]) - float(e["message"]) for e in edges))
    equal(min(choices), agg["alternative_controls"]["min"])
    equal(max(choices), agg["alternative_controls"]["max"])
    print("Verified 23 jobs, five matched replay pairs, eight distinct directed comparisons and 32 control selections.")


if __name__ == "__main__":
    assert __debug__, "Checks must be enabled"
    verify()
