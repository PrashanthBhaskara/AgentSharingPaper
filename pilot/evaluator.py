"""Transfer Evaluator inputs/outputs. The evaluator itself is the `transfer-evaluator`
subagent defined in .claude/agents/transfer-evaluator.md (rubric and output format live there).

The evaluator sees only: the discovery text, and the recipient's notebook + model.py at the
checkpoint. Never outcomes, the answer key, test scores, or who the source was.
"""
from __future__ import annotations

import json
from pathlib import Path

FEATURES = ["evidence", "novelty", "applicability", "complementarity", "contradiction"]

def discovery_view(d):
    return {k: d[k] for k in ("claim", "form", "features", "evidence", "conditions", "limitations")}


def write_inputs(path, items):
    """items: list of dict(pair_id, discovery, recipient_notebook, recipient_model)."""
    Path(path).write_text(json.dumps({"items": items}, indent=1))


def _in_unit(v):
    """Feature scores are numbers in [0, 1] (Proposal §7.5 features x_k(d, s))."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0.0 <= v <= 1.0


def read_scores(path, pair_ids):
    data = json.loads(Path(path).read_text())
    missing = [p for p in pair_ids if p not in data]
    bad = [p for p in pair_ids if p in data and not all(_in_unit(data[p].get(f)) for f in FEATURES)]
    if missing or bad:
        raise ValueError(f"missing scores for {missing}; invalid scores for {bad}")
    return {p: {f: float(data[p][f]) for f in FEATURES} | {"rationale": data[p].get("rationale", "")} for p in pair_ids}
