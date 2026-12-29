"""Orchestrator for the 5-agent pilot with one-step sharing tests (driven from Claude Code).

Agents are Claude Code subagents defined in .claude/agents/ (researcher-<persona>.md,
transfer-evaluator.md). Per iteration t:
    begin  --t T   open iteration T for all main agents (+ forks created at T-1); prints who to spawn
    (spawn one researcher subagent per listed workspace)
    end    --t T   close iteration T; records results; fills tau for pairs whose fork ran at T
    fork   --t T   (T < n_iterations) create treatment forks (each new supported finding x each other
                   agent) and one empty fork per agent, all opened at T+1; writes evaluator inputs
    (spawn the Transfer Evaluator subagent on evaluator/inputs_tT.json -> evaluator/scores_tT.json)
    evals  --t T   validate + record evaluator scores
Then:
    analyze        learning curves, overlap / union oracle, noise, regression

Layout under runs/<run>/:
    agents/<name>/            main-line workspaces (never receive discoveries)
    forks/t<T>_<...>/         one-iteration side branches (discarded after scoring)
    evaluator/                evaluator inputs and scores
    private/                  harness logs, results, preds, pairs.json, iterations.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import ROOT, Workspace  # noqa: E402
from evaluator import discovery_view, read_scores, write_inputs  # noqa: E402
from oracle import Truth  # noqa: E402

PERSONA_ORDER = ["sparse-linear", "transform", "interaction", "black-box", "generalist"]  # .claude/agents/researcher-<persona>.md


class Run:
    def __init__(self, run):
        self.root = (ROOT / "runs" / run).resolve()
        self.priv = self.root / "private"
        self.cfg_path = self.priv / "run_config.json"

    @property
    def cfg(self):
        return json.loads(self.cfg_path.read_text())

    def agents(self):
        return {n: Workspace(self.root / "agents" / n) for n in self.cfg["agents"]}

    def pairs(self):
        p = self.priv / "pairs.json"
        return json.loads(p.read_text()) if p.exists() else {}

    def save_pairs(self, pairs):
        (self.priv / "pairs.json").write_text(json.dumps(pairs, indent=1))

    def log(self, name, row):
        with open(self.priv / name, "a") as f:
            f.write(json.dumps(row) + "\n")


def cmd_init(a):
    r = Run(a.run)
    if r.root.exists():
        sys.exit(f"{r.root} already exists")
    task = (ROOT / a.task).resolve()
    names = [f"agent_{i}_{p}" for i, p in enumerate(PERSONA_ORDER[:a.n_agents])]
    r.priv.mkdir(parents=True)
    for n, p in zip(names, PERSONA_ORDER):
        Workspace.create(r.root / "agents" / n, name=n, persona=p, task_dir=task,
                         private_dir=r.priv / "agents" / n, run_root=r.root,
                         n_iterations=a.iters, max_explore=a.max_explore)
    r.cfg_path.write_text(json.dumps(dict(task=str(task), agents=names, n_iterations=a.iters,
                                          max_explore=a.max_explore, empty_forks=not a.no_empty_forks), indent=1))
    (r.root / "evaluator").mkdir()
    print(f"initialized {r.root} with {names}")


def open_workspaces(r, t):
    """All workspaces whose iteration t is open: main agents + forks targeting t."""
    out = [(n, w) for n, w in r.agents().items()]
    fdir = r.root / "forks"
    if fdir.exists():
        for p in sorted(fdir.glob(f"t{t - 1}_*")):
            out.append((p.name, Workspace(p)))
    return out


def cmd_begin(a):
    r = Run(a.run)
    for _, w in r.agents().items():
        w.begin_iteration(a.t)
    spawn = [dict(name=n, workspace=str(w.ws), kind=w.cfg["kind"], subagent_type=f"researcher-{w.cfg['persona']}")
             for n, w in open_workspaces(r, a.t)]
    print(json.dumps(spawn, indent=1))


def cmd_end(a):
    r = Run(a.run)
    pairs = r.pairs()
    rows = {}
    for n, w in open_workspaces(r, a.t):
        row = w.end_iteration()
        rows[n] = row
        r.log("iterations.jsonl", row)
    # fill outcomes for forks that ran at t (created at checkpoint t-1)
    for pid, p in pairs.items():
        if p["t_fork"] == a.t and p.get("U_treat") is None and p["fork"] in rows:
            f, c = rows[p["fork"]], rows[p["recipient"]]
            p.update(U_treat=f["U"], U_ctrl=c["U"], status_treat=f["status"], status_ctrl=c["status"],
                     tau=(f["U"] - c["U"]) if f["U"] is not None and c["U"] is not None else None,
                     fork_new_findings=f["new_findings"])
    r.save_pairs(pairs)
    print(f"{'workspace':34s} {'status':10s} {'val_mse':>8s} {'U':>7s} expl nb new")
    for n, row in rows.items():
        U = f"{row['U']:.3f}" if row["U"] is not None else "-"
        print(f"{n:34s} {row['status']:10s} {str(row['val_mse']):>8s} {U:>7s} {row['explore_used']:4d} "
              f"{'y' if row['notebook_written'] else 'n':>2s} {len(row['new_findings']):3d}")


def cmd_fork(a):
    r = Run(a.run)
    cfg = r.cfg
    if a.t >= cfg["n_iterations"]:
        sys.exit("no forks after the last iteration")
    truth = Truth(cfg["task"])
    agents = r.agents()
    rows = [json.loads(l) for l in (r.priv / "iterations.jsonl").read_text().splitlines()]
    new = {row["agent"]: [f for f in row["new_findings"] if f["status"] == "supported"]
           for row in rows if row["iteration"] == a.t and row["kind"] == "main"}
    pairs, items, spawn = r.pairs(), [], []
    for rec, w in agents.items():
        for src, finds in new.items():
            if src == rec:
                continue
            for f in finds:
                pid = f"t{a.t}_{rec}__{src}__{f['id']}"
                fname = f"t{a.t}_{rec.split('_')[0]}{rec.split('_')[1]}_from_{src.split('_')[1]}_{f['id']}"
                fork = w.fork(r.root / "forks" / fname, name=fname, private_dir=r.priv / "forks" / fname,
                              kind="treatment")
                disc = discovery_view(f)
                fork.begin_iteration(a.t + 1, colleague_report=disc)
                pairs[pid] = dict(pair_id=pid, t=a.t, t_fork=a.t + 1, recipient=rec, source=src, fork=fname,
                                  discovery=f, grade=truth.grade_finding(f),
                                  oracle=truth.oracle_features(f, w.findings, w.last_val_preds()))
                items.append(dict(pair_id=pid, discovery=disc, recipient_notebook=w.notebook_text(),
                                  recipient_model=w.model_source()))
                spawn.append(fname)
        if cfg["empty_forks"]:
            fname = f"t{a.t}_{rec.split('_')[0]}{rec.split('_')[1]}_empty"
            fork = w.fork(r.root / "forks" / fname, name=fname, private_dir=r.priv / "forks" / fname, kind="empty")
            fork.begin_iteration(a.t + 1)
            r.log("empty_forks.jsonl", dict(t=a.t, recipient=rec, fork=fname))
            spawn.append(fname)
    r.save_pairs(pairs)
    if items:
        write_inputs(r.root / "evaluator" / f"inputs_t{a.t}.json", items)
    print(json.dumps(dict(new_pairs=len(items), forks=spawn,
                          evaluator_inputs=str(r.root / "evaluator" / f"inputs_t{a.t}.json") if items else None),
                     indent=1))


def cmd_evals(a):
    r = Run(a.run)
    pairs = r.pairs()
    ids = [p for p, v in pairs.items() if v["t"] == a.t]
    scores = read_scores(r.root / "evaluator" / f"scores_t{a.t}.json", ids)
    for p in ids:
        pairs[p]["llm"] = scores[p]
    r.save_pairs(pairs)
    print(f"recorded evaluator scores for {len(ids)} pairs at t={a.t}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--run", required=True)
    p.add_argument("--task", default="dataset/main/main_000")
    p.add_argument("--iters", type=int, default=10)
    p.add_argument("--max_explore", type=int, default=3)
    p.add_argument("--n_agents", type=int, default=5)
    p.add_argument("--no_empty_forks", action="store_true")
    for c in ("begin", "end", "fork", "evals"):
        p = sub.add_parser(c)
        p.add_argument("--run", required=True)
        p.add_argument("--t", type=int, required=True)
    p = sub.add_parser("analyze")
    p.add_argument("--run", required=True)
    a = ap.parse_args()
    if a.cmd == "analyze":
        from analyze import analyze
        analyze(Run(a.run))
    else:
        globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    main()
