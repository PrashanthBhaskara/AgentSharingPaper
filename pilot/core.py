"""Workspace state for one research agent (main line or fork).

Workspace (the agent's working directory):
    train.csv, task_card.md, notebook.md, model.py, scripts the agent writes,
    .state/{config,notebook,history}.json        (public: no test scores here)
Private dir (agents must never read it):
    evaluations.jsonl + submissions/   harness log
    results.jsonl                      one row per iteration: status, val/test MSE, U~
    preds/                             validation/test predictions per submission
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
from evaluate import evaluate  # noqa: E402

from sandbox import run_python  # noqa: E402

FORMS = {"linear", "square", "interaction", "threshold", "other_nonlinear", "irrelevant", "method"}
STATUSES = {"supported", "tentative", "refuted"}
FINDING_KEYS = ["id", "claim", "form", "features", "evidence", "conditions", "limitations", "status"]


class WorkspaceError(Exception):
    pass


class Workspace:
    def __init__(self, path):
        self.ws = Path(path).resolve()
        if not (self.ws / ".state" / "config.json").exists():
            raise WorkspaceError(f"{self.ws} is not an agent workspace")

    # ------------------------------------------------------------ creation / forking
    @classmethod
    def create(cls, path, *, name, persona, task_dir, private_dir, run_root, n_iterations, max_explore):
        ws = Path(path).resolve()
        (ws / ".state").mkdir(parents=True, exist_ok=False)
        Path(private_dir).mkdir(parents=True, exist_ok=True)
        pub = Path(task_dir).resolve() / "public"
        shutil.copy(pub / "train.csv", ws / "train.csv")          # val.csv deliberately withheld
        shutil.copy(pub / "task_card.md", ws / "task_card.md")
        (ws / "model.py").write_text("# no model submitted yet\n")
        cfg = dict(name=name, persona=persona, kind="main", task_dir=str(Path(task_dir).resolve()),
                   private_dir=str(Path(private_dir).resolve()), run_root=str(Path(run_root).resolve()),
                   n_iterations=n_iterations, max_explore=max_explore,
                   iteration=0, explore_used=0, submitted=False, done=False, ended=True,
                   colleague_report=None, ids_at_start=[])
        for k, v in [("config", cfg), ("notebook", {"log": [], "findings": [], "colleague_reports": []}),
                     ("history", [])]:
            (ws / ".state" / f"{k}.json").write_text(json.dumps(v, indent=1))
        w = cls(ws)
        w._render_notebook()
        return w

    def fork(self, path, *, name, private_dir, kind):
        path = Path(path).resolve()
        shutil.copytree(self.ws, path)
        Path(private_dir).mkdir(parents=True, exist_ok=True)
        last = Path(self.cfg["private_dir"]) / "preds" / "last.npz"
        if last.exists():
            (Path(private_dir) / "preds").mkdir(exist_ok=True)
            shutil.copy(last, Path(private_dir) / "preds" / "last.npz")
        f = Workspace(path)
        cfg = f.cfg
        cfg.update(name=name, kind=kind, parent=self.cfg["name"], private_dir=str(Path(private_dir).resolve()))
        f._save("config", cfg)
        return f

    # ------------------------------------------------------------ state helpers
    def _load(self, k):
        return json.loads((self.ws / ".state" / f"{k}.json").read_text())

    def _save(self, k, v):
        (self.ws / ".state" / f"{k}.json").write_text(json.dumps(v, indent=1))

    @property
    def cfg(self):
        return self._load("config")

    @property
    def findings(self):
        return self._load("notebook")["findings"]

    @property
    def priv(self):
        return Path(self.cfg["private_dir"])

    def notebook_text(self):
        return (self.ws / "notebook.md").read_text()

    def model_source(self):
        return (self.ws / "model.py").read_text()

    def last_val_preds(self):
        p = self.priv / "preds" / "last.npz"
        return np.load(p)["val"] if p.exists() else None

    def deny_roots(self):
        return [self.cfg["run_root"], str(ROOT / "dataset")]

    def _render_notebook(self):
        nb = self._load("notebook")
        out = ["# Research notebook\n\n## Findings\n"]
        if not nb["findings"]:
            out.append("(none yet)\n")
        for f in nb["findings"]:
            out.append(f"- **{f['id']}** [{f['status']}] ({f['form']}; {', '.join(f['features']) or '-'}) "
                       f"{f['claim']}\n  - evidence: {f['evidence']}\n  - conditions: {f['conditions']}\n"
                       f"  - limitations: {f['limitations']}\n")
        if nb["colleague_reports"]:
            out.append("\n## Reports received from colleagues\n")
            for r in nb["colleague_reports"]:
                out.append(f"- (received before iteration {r['iteration']}) {fmt_report(r['finding'])}\n")
        out.append("\n## Log\n")
        for e in nb["log"]:
            out.append(f"- iteration {e['iteration']}: {e['text']}\n")
        (self.ws / "notebook.md").write_text("".join(out))

    # ------------------------------------------------------------ iteration lifecycle (orchestrator)
    def begin_iteration(self, t, colleague_report=None):
        cfg = self.cfg
        if not cfg["ended"]:
            raise WorkspaceError(f"{cfg['name']}: iteration {cfg['iteration']} not ended")
        if colleague_report is not None:
            nb = self._load("notebook")
            nb["colleague_reports"].append({"iteration": t, "finding": colleague_report})
            self._save("notebook", nb)
            self._render_notebook()
        cfg.update(iteration=t, explore_used=0, submitted=False, done=False, ended=False,
                   colleague_report=colleague_report, ids_at_start=[f["id"] for f in self.findings])
        self._save("config", cfg)

    def end_iteration(self):
        """Close the iteration; return the private result row (incl. new findings)."""
        cfg = self.cfg
        t = cfg["iteration"]
        if cfg["submitted"] and not cfg["done"]:
            self._append_log(t, "(no notebook entry written this iteration)")
        rows = self._results()
        row = next((r for r in rows if r["iteration"] == t), None)
        if row is None:
            row = dict(iteration=t, status="no_submission", val_mse=None, test_mse=None, U=None, val_U=None)
            self._append_result(row)
        new = [f for f in self.findings if f["id"] not in set(cfg["ids_at_start"])]
        cfg.update(ended=True)
        self._save("config", cfg)
        return dict(row, agent=cfg["name"], kind=cfg["kind"], explore_used=cfg["explore_used"],
                    notebook_written=cfg["done"], new_findings=new,
                    colleague_report=cfg["colleague_report"])

    def _results(self):
        p = self.priv / "results.jsonl"
        return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []

    def _append_result(self, row):
        with open(self.priv / "results.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")

    def _append_log(self, t, text):
        nb = self._load("notebook")
        nb["log"].append({"iteration": t, "text": text})
        self._save("notebook", nb)
        self._render_notebook()

    # ------------------------------------------------------------ agent commands
    def _active(self):
        cfg = self.cfg
        if cfg["ended"]:
            raise WorkspaceError("No iteration is open for this workspace.")
        return cfg

    def brief(self):
        cfg = self._active()
        t = cfg["iteration"]
        hist = self._load("history")
        rows = "\n".join(f"| {h['iteration']} | {h['status']} | {h['val_mse'] if h['val_mse'] is not None else '-'} |"
                         for h in hist)
        best = min((h["val_mse"] for h in hist if h["val_mse"] is not None), default=None)
        parts = [f"# Iteration {t} of {cfg['n_iterations']}\n\n", (self.ws / "task_card.md").read_text(),
                 "\n## Your submission history (validation MSE, lower is better)\n",
                 ("| iteration | status | val MSE |\n|---|---|---|\n" + rows) if rows else "(no submissions yet)",
                 f"\nBest so far: {best}\n" if best is not None else "\n",
                 "\n## notebook.md\n", self.notebook_text(),
                 "\n## Current model.py\n```python\n", self.model_source(), "\n```\n"]
        if cfg["colleague_report"] is not None:
            parts += ["\n## New report from a colleague working on the same problem\n",
                      fmt_report(cfg["colleague_report"]), "\nYou may use, test, or ignore it.\n"]
        left = cfg["max_explore"] - cfg["explore_used"]
        parts.append(f"\nThis iteration: {left} explore run(s) left, then submit once, then write the notebook.\n")
        return "".join(parts)

    def explore(self, script):
        cfg = self._active()
        if cfg["submitted"]:
            raise WorkspaceError("Exploration is over for this iteration; write the notebook.")
        if cfg["explore_used"] >= cfg["max_explore"]:
            raise WorkspaceError(f"Exploration budget ({cfg['max_explore']}) used; submit your model now.")
        code = (self.ws / script).read_text()
        cfg["explore_used"] += 1
        self._save("config", cfg)
        return run_python(code, self.ws, self.deny_roots())

    def submit(self, file):
        cfg = self._active()
        if cfg["submitted"]:
            raise WorkspaceError("You already submitted this iteration; write the notebook.")
        t = cfg["iteration"]
        src = (self.ws / file).read_text()
        (self.ws / "model.py").write_text(src)
        cfg["submitted"] = True
        self._save("config", cfg)
        pub, priv = evaluate(cfg["task_dir"], self.ws / "model.py", log_dir=self.priv,
                             meta={"agent": cfg["name"], "iteration": t}, keep_preds=True)
        preds = priv.pop("preds", None)
        if preds is not None:
            (self.priv / "preds").mkdir(exist_ok=True)
            np.savez(self.priv / "preds" / "last.npz", **preds)
            np.savez(self.priv / "preds" / f"iter_{t:03d}.npz", **preds)
        self._append_result(dict(iteration=t, status=pub["status"], val_mse=pub["val_mse"], **priv))
        hist = self._load("history")
        hist.append({"iteration": t, "status": pub["status"], "val_mse": pub["val_mse"]})
        self._save("history", hist)
        return pub

    def write_notebook(self, file):
        cfg = self._active()
        if not cfg["submitted"]:
            raise WorkspaceError("Submit your model before writing the notebook.")
        if cfg["done"]:
            raise WorkspaceError("Notebook already written; the iteration is complete.")
        try:
            upd = json.loads((self.ws / file).read_text())
        except json.JSONDecodeError as e:
            raise WorkspaceError(f"invalid JSON: {e}") from None
        validate_update(upd)
        nb = self._load("notebook")
        nb["findings"] = upd["findings"]
        nb["log"].append({"iteration": cfg["iteration"], "text": upd["log_entry"]})
        self._save("notebook", nb)
        self._render_notebook()
        cfg["done"] = True
        self._save("config", cfg)


def validate_update(upd):
    errs = []
    if not isinstance(upd, dict) or set(upd) != {"log_entry", "findings"}:
        raise WorkspaceError('notebook update must be an object with exactly "log_entry" and "findings"')
    if not isinstance(upd["log_entry"], str):
        errs.append("log_entry must be a string")
    if not isinstance(upd["findings"], list):
        raise WorkspaceError("findings must be a list")
    ids = set()
    for i, f in enumerate(upd["findings"]):
        if not isinstance(f, dict) or set(f) != set(FINDING_KEYS):
            errs.append(f"finding {i}: must have exactly the keys {FINDING_KEYS}")
            continue
        if f["form"] not in FORMS:
            errs.append(f"finding {f['id']}: form must be one of {sorted(FORMS)}")
        if f["status"] not in STATUSES:
            errs.append(f"finding {f['id']}: status must be one of {sorted(STATUSES)}")
        if not isinstance(f["features"], list) or not all(isinstance(x, str) for x in f["features"]):
            errs.append(f"finding {f['id']}: features must be a list of feature names")
        if f["id"] in ids:
            errs.append(f"duplicate finding id {f['id']}")
        ids.add(f["id"])
    if errs:
        raise WorkspaceError("\n".join(errs))


def fmt_report(f):
    return (f"Claim: {f['claim']} (form: {f['form']}; features: {', '.join(f['features']) or '-'}). "
            f"Evidence: {f['evidence']} Conditions: {f['conditions']} Limitations: {f['limitations']}")
