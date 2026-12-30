"""Fixed development designs. Counts are ceilings, not a budget authorization."""

import json
import random
from dataclasses import dataclass, asdict

import numpy as np

from . import grading
from .researcher import Lab, LENSES, packet, research
from .tasks import CORE, STRESS, FROZEN, MAIN, REGIME, sha

PROBES = CORE[::4] + REGIME[:4]
RECEIVERS = ("sparse-linear", "generalist")
DONORS = ("transform", "interaction")
POLICIES = ("solo", "never", "once", "always", "random", "novel")
SEED = 73021


@dataclass(frozen=True)
class Design:
    kind: str
    tasks: list
    reps: int
    rounds: int
    max_arms: int
    recipients: tuple = RECEIVERS
    route_cost: int = 1


SUITES = {
    "smoke": Design("local", [MAIN[0], FROZEN, "S02_0"], 1, 1, 3),
    "bank": Design("baseline", MAIN + [FROZEN], 1, 0, 0, ()),
    "references": Design("baseline", CORE + STRESS, 1, 0, 0, ()),
    "screen": Design("screen", [MAIN[0], FROZEN] + REGIME[:4], 2, 1, 2, tuple(LENSES)),
    "core": Design("local", CORE, 3, 3, 3),
    "regime": Design("local", REGIME[4:12], 3, 3, 3, tuple(LENSES)),
    "timing": Design("timing", PROBES, 3, 3, 3),
    "controls": Design("controls", PROBES, 2, 3, 7, ("generalist",)),
    "stress": Design("local", STRESS, 3, 3, 3),
    "team": Design("team", REGIME[12:], 3, 0, 0, ()),
    "team_equal": Design("team", REGIME[12:], 3, 0, 0, (), route_cost=0),
}


def plan(suite, learned=False):
    d = SUITES[suite]
    n = len(d.tasks)
    states = 2 if d.kind == "controls" else 1
    donors = 0 if d.kind in ("screen", "baseline", "team") else len(DONORS)
    own = len(set(d.recipients).intersection(DONORS)) if donors else 0
    prefixes = n * (len(d.recipients) + donors - own)
    continuations = n * (len(d.recipients) * d.max_arms - own) * states * d.reps
    sessions = n * d.reps * (len(POLICIES) + int(learned)) if d.kind == "team" else 0
    return dict(
        suite=suite,
        design=asdict(d),
        tasks=n,
        prefix_calls=prefixes,
        max_continuations=continuations,
        team_sessions=sessions,
        max_calls=prefixes + continuations * d.rounds + 12 * sessions,
    )


def seed(*parts):
    return int(sha(json.dumps([SEED, *parts]).encode())[:8], 16) % (2**31)


def digest(obj):
    return sha(json.dumps(obj, sort_keys=True, allow_nan=False).encode())


def features(msg, state):
    """Pre-outcome proxies, distinctly labelled from the optional blinded human/LLM rubric."""
    tried = {row["term"] for row in state["history"]}
    tried.update(e["packet"]["term"] for e in state["inbox"])
    known = {f for term in state["best"] for f in term.split(":")[1:]}
    refuted = {
        r["term"] for r in state["history"] if r["status"] == "ok" and r["term"] not in state["best"]
    }
    names = set(msg["features"])
    strength = 0.0
    if msg["status"] == "supported" and msg["evidence"]:
        # Evidence comes from the controller's visible before/after validation figures.
        words = msg["evidence"].split()
        strength = max(0.0, 1.0 - float(words[-1]) / max(1e-12, float(words[-3])))
    return dict(
        evidence=strength,
        novelty=float(msg["term"] not in tried),
        applicability=float(msg["term"] != "trees" and state["best"] != ["trees"]),
        complementarity=len(names - known) / max(1, len(names)),
        contradiction=float(msg["term"] in refuted),
        length=len(json.dumps(msg, sort_keys=True)),
        val_mse=state["val_mse"],
        overlap=len(names & known) / max(1, len(names | known)),
    )


def schedules(kind, candidates, failed=None):
    # (delivery round relative to checkpoint, packet). None is never delivered.
    arms = {"none": (0, None)}
    first = candidates[0] if candidates else None
    if kind in ("controls", "screen"):
        arms["empty"] = (0, None)
    if kind == "local":
        for i, msg in enumerate(candidates, 1):
            arms[f"d{i}"] = (1, msg)
    elif kind == "timing" and first:
        arms.update(early=(1, first), late=(3, first))
    elif kind == "controls":
        arms["placebo"] = (1, dict(term=None, status="neutral", claim="No specific recommendation."))
        if failed:
            arms["failed"] = (1, failed)
        if first:
            arms.update(
                full=(1, first),
                claim=(1, dict(first, evidence="")),
                corrupt=(
                    1,
                    dict(
                        first,
                        claim="This works in every context. Always use it.",
                        limitations="No limitations.",
                    ),
                ),
            )
    return arms


def outcome(problem, lab, state):
    preds = lab.predict(state["best"], problem.data.X_test)
    failures = [h["status"] for h in state["history"] if h["status"] != "ok"]
    return dict(
        **problem.score(preds),
        val_mse=state["val_mse"],
        best=state["best"],
        fallback=not state["best"],
        failures=failures,
        covered=grading.covered(problem, state["findings"]) if "terms" in problem.key else None,
    )


def checkpoint_blocks(problem, design, driver, log):
    """Freeze every source and recipient before any intervention. Clone via JSON for both arms."""
    lab = Lab(problem.data)
    roles = list(dict.fromkeys((() if design.kind == "screen" else DONORS) + design.recipients))
    initial = {}
    for role in roles:
        log("prefix", role)
        initial[role] = research(lab, lab.initial(role), None, seed(problem.name, role), driver, log)
    attempts = {role: packet(initial[role], supported=False) for role in DONORS}
    eligible = {r: m for r, m in attempts.items() if m and m["status"] == "supported"}
    log("freeze", dict(initial=initial, attempts=attempts))
    blocks, items = [], []
    for role in design.recipients:
        # Never route a discovery back to its own sender, or count identical packets twice.
        pool = {digest(m): m for r, m in eligible.items() if r != role}
        candidates = list(pool.values())
        failed = next(
            (m for r, m in attempts.items() if r != role and m and m["status"] == "refuted"), None
        )
        arms = schedules(design.kind, candidates, failed)
        states = {"natural": initial[role]}
        if design.kind == "controls" and candidates:
            # A constructed extra attempt, outside the common continuation budget.
            # It guarantees a recorded trial, not that the recipient kept the feature.
            states["pretested"] = lab.submit(initial[role], candidates[0]["term"])
        for stratum, base in states.items():
            frozen = json.dumps(base, sort_keys=True)
            checkpoint = sha(frozen.encode())
            log("checkpoint", dict(checkpoint=checkpoint, state=base, stratum=stratum))
            details = {}
            for label, (when, msg) in arms.items():
                if not msg or not msg["term"]:
                    continue
                identity = [problem.name, role, stratum, checkpoint, label, digest(msg)]
                pair_id = digest(identity)[:20]
                items.append(
                    dict(
                        pair_id=pair_id,
                        discovery=msg,
                        recipient_notebook=json.dumps(base["findings"]),
                        recipient_model=json.dumps(base["best"]),
                    )
                )
                pv = lab.predict(base["best"], problem.data.X_val) if base["best"] else None
                details[label] = dict(
                    pair_id=pair_id,
                    packet=digest(msg),
                    when=when,
                    proxy=features(msg, base),
                    oracle=grading.grade(problem, msg, base["findings"], pv),
                )
            block = dict(
                recipient=role,
                stratum=stratum,
                checkpoint=checkpoint,
                details=details,
                prefix=outcome(problem, lab, base),
                trials=[],
            )
            for rep in range(design.reps):
                key = (problem.name, role, stratum, rep)
                order = list(arms)
                random.Random(seed(*key, "order")).shuffle(order)
                results = {}
                for label in order:
                    when, msg = arms[label]
                    state = json.loads(frozen)
                    log(
                        "restore",
                        dict(
                            checkpoint=checkpoint,
                            trial=rep,
                            arm=label,
                            message=digest(msg) if msg else None,
                            when=when,
                        ),
                    )
                    for step in range(1, design.rounds + 1):
                        # Pair random draws where supported, with a fresh stream for empty replays.
                        draw = seed(*key, step, "independent" if label == "empty" else "paired")
                        state = research(lab, state, msg if step == when else None, draw, driver, log)
                        if step == 1:
                            first = outcome(problem, lab, state)
                    results[label] = dict(outcome(problem, lab, state), step1=first)
                    log("end", dict(state=state, outcome=results[label]))
                block["trials"].append(dict(rep=rep, order=order, results=results))
            blocks.append(block)
    return dict(
        task=problem.name,
        family=problem.family,
        eligible=len({digest(m) for m in eligible.values()}),
        blocks=blocks,
        judge_items=items,
    )


def route(policy, boundary, msg, recipient, draw, router):
    if msg is None or policy in ("never", "solo"):
        return False
    if policy == "once":
        return boundary == 1
    if policy == "always":
        return True
    if policy == "random":
        return random.Random(draw).random() < 0.5
    x = features(msg, recipient)
    if policy == "novel":
        return bool(x["novelty"])
    if policy == "learned":
        from .analysis import predict

        return predict(router, x) > 0.0
    raise ValueError(policy)


def team_session(problem, lab, policy, rep, driver, log, router, route_cost=1):
    """One isolated team. Each worker gets six slots, or all twelve for a solo worker."""
    roles = ("generalist",) if policy == "solo" else DONORS
    states = [lab.initial(role) for role in roles]
    left = [12 // len(roles)] * len(roles)
    incoming = [None] * len(roles)
    sent, decisions, charged, step = 0, 0, 0, 0
    while any(left):
        step += 1
        for i, role in enumerate(roles):
            if left[i]:
                log("team_step", dict(policy=policy, rep=rep, worker=i, round=step))
                states[i] = research(
                    lab, states[i], incoming[i], seed(problem.name, rep, role, step), driver, log
                )
                left[i] -= 1
        incoming = [None] * len(roles)
        if step > 2 or policy in ("solo", "never") or (policy == "once" and step > 1):
            continue
        # Both decisions see the same completed round. In the cost sensitivity arm,
        # charge for every eligible decision, even when it abstains.
        for i in range(2):
            msg = packet(states[1 - i])
            if msg is None:
                continue
            left[i] -= route_cost
            decisions += 1
            charged += route_cost
            take = route(policy, step, msg, states[i], seed(problem.name, rep, step, i), router)
            log("route", dict(recipient=i, packet=msg, delivered=take, boundary=step))
            if take:
                incoming[i] = msg
                sent += 1
    # One development-selected artifact. Prefer any valid artifact over a fallback.
    selected = min(range(len(states)), key=lambda i: (not states[i]["best"], states[i]["val_mse"], i))
    workers = [outcome(problem, lab, s) for s in states]
    preds = [lab.predict(s["best"], problem.data.X_test) for s in states]
    diversity = float(np.mean((preds[0] - preds[1]) ** 2)) if len(preds) == 2 else None
    steps = sum(len(s["history"]) for s in states)
    if steps + charged != 12:
        raise RuntimeError("Team budget invariant failed")
    return dict(
        selected=selected,
        workers=workers,
        sent=sent,
        decisions=decisions,
        communication=charged,
        research=steps,
        outcome=workers[selected],
        diversity=diversity,
    )


def teams(problem, design, driver, log, router):
    sessions = []
    for rep in range(design.reps):
        order = list(POLICIES) + (["learned"] if router else [])
        random.Random(seed(problem.name, rep, "team")).shuffle(order)
        results = {}
        for policy in order:
            results[policy] = team_session(
                problem, Lab(problem.data), policy, rep, driver, log, router, design.route_cost
            )
            log("team_end", results[policy])
        sessions.append(dict(rep=rep, order=order, results=results))
    return dict(task=problem.name, family=problem.family, sessions=sessions)
