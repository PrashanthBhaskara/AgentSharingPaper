"""Offline integration gate. No endpoint option, prompt credentials or external workers."""

import argparse
from collections import Counter
from types import SimpleNamespace

from . import archive
from .__main__ import audit, fit_run, run
from .protocol import SUITES


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def rehearse(label):
    # Deliberately use the same CLI implementation, including its run cap and audit.
    summary = dict(
        scope="Scripted integration checks and fixed CPU fits only. No LLM evidence.",
        source=archive.source_hashes(),
        suites={},
        fits={},
    )
    roles = set()
    for suite, d in SUITES.items():
        name = f"{label}-{suite}"
        args = SimpleNamespace(
            suite=suite,
            id=name,
            engine="scripted",
            model=None,
            port=None,
            max_calls=None,
            router=f"{label}-regime-fit" if d.kind == "team" else None,
        )
        run(args)
        audit(name)
        root = archive.verified(name)
        report = archive.read(root / "summary.json")
        config = archive.read(root / "manifest.json")["config"]
        usage = report["usage"]
        check(not usage["unknown_usage"] and usage["billed_usd"] == 0, "Unexpected cost")
        health = report["health"]
        check(
            not any(v["with_failure"] for v in health.values() if isinstance(v, dict)),
            "Fixture produced failure",
        )
        row = dict(
            tasks=len(d.tasks),
            decisions=usage["calls"],
            ceiling=usage["cap"],
            continuations=health["continuations"]["count"],
            team_sessions=0,
            contrasts={k: v["comparisons"] for k, v in report["contrasts"].items()},
            candidate_counts=dict(Counter(report["eligible"].values())),
        )
        check(row["continuations"] <= config["max_continuations"], "Too many continuations")
        summary["suites"][suite] = row
        for task in d.tasks:
            rec = archive.read(root / "private" / task / "outcomes.json")
            for block in rec.get("blocks", []):
                roles.add(block["recipient"])
                check(len(block["trials"]) == d.reps, "Missing repetitions")
                for trial in block["trials"]:
                    check("none" in trial["results"], "Missing control")
                    check(sorted(trial["order"]) == sorted(trial["results"]), "Arm mismatch")
            if "baselines" in rec:
                refs = rec["baselines"]
                check(refs["privileged_function"]["risk"] == 0.0, "Reference mismatch")
                check(refs["mean"]["U"] == 0.0, "Mean normalization mismatch")
                check(refs["mean"]["risk"] > 0.0, "Degenerate task")
            for session in rec.get("sessions", []):
                for result in session["results"].values():
                    check(result["research"] + result["communication"] == 12, "Budget mismatch")
                    check(result["communication"] == result["decisions"] * d.route_cost, "Slot mismatch")
                    check(
                        result["outcome"]["val_mse"] == min(v["val_mse"] for v in result["workers"]),
                        "Selection mismatch",
                    )
                    row["team_sessions"] += 1
        check(row["team_sessions"] == config["team_sessions"], "Policy count mismatch")
        if suite in ("core", "regime"):
            fit_name = f"{name}-fit"
            fit_run(SimpleNamespace(source=name, id=fit_name, scores=None))
            audit(fit_name)
            fit = archive.read(archive.verified(fit_name) / "fit.json")
            summary["fits"][suite] = dict(
                labels=fit["labels"], groups=len(fit["groups"]), ranked_pairs=fit["ranked_pairs"]
            )
    summary["roles"] = sorted(roles)
    check(len(roles) == 5, "Missing persona")
    path = archive.start(label, dict(kind="rehearsal", children=list(SUITES)))
    archive.write(path / "checks.json", summary)
    archive.finish(path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", default=archive.name_for("rehearsal"))
    opts = parser.parse_args()
    if archive.location(opts.id).exists():
        raise SystemExit("ID already exists. Use a new ID.")
    print(rehearse(opts.id) / "checks.json")
