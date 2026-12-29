"""End-to-end pilot pipeline test with scripted agents (no LLM): init -> begin/end/fork x3 -> analyze."""
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pilot"))
import orchestrate  # noqa: E402

RUN = "_pytest_pilot"
WS_PY = "../../../../pilot/ws.py"
LINEAR = ["x008", "x092", "x080", "x065", "x004"]
EXTRA = [("square", ["x018"]), ("square", ["x025"]), ("interaction", ["x029", "x058"]),
         ("interaction", ["x047", "x002"]), ("linear", ["x033"])]


def ws(cwd, *args):
    p = subprocess.run([sys.executable, WS_PY, *args], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout


def orch(*args):
    p = subprocess.run([sys.executable, str(ROOT / "pilot" / "orchestrate.py"), *args],
                       capture_output=True, text=True, cwd=ROOT)
    assert p.returncode == 0, p.stdout + p.stderr
    return p.stdout


def model_src(terms):
    cols = []
    for form, f in terms:
        if form == "linear":
            cols.append(f'X["{f[0]}"]')
        elif form == "square":
            cols.append(f'X["{f[0]}"]**2')
        else:
            cols.append(f'X["{f[0]}"]*X["{f[1]}"]')
    return ("import numpy as np\nfrom sklearn.linear_model import LinearRegression\n"
            "class Model:\n"
            f"    def _f(self, X): return np.column_stack([{', '.join(cols)}])\n"
            "    def fit(self, X, y): self.m = LinearRegression().fit(self._f(X), y)\n"
            "    def predict(self, X): return self.m.predict(self._f(X))\n")


def scripted_iteration(path, rng):
    code, brief = ws(path, "brief")
    assert code == 0 and "# Iteration" in brief
    (path / "look.py").write_text("import pandas as pd\nd=pd.read_csv('train.csv')\nprint(d.shape)\n")
    code, out = ws(path, "explore", "look.py")
    assert "(1000, 101)" in out
    state = json.loads((path / ".state" / "notebook.json").read_text())
    known = [(f["form"], f["features"]) for f in state["findings"] if f["status"] == "supported"]
    rep = json.loads((path / ".state" / "config.json").read_text())["colleague_report"]
    if rep is not None and rng.random() < 0.8:  # adopt colleague report most of the time
        known.append((rep["form"], rep["features"]))
    new = rng.choice(EXTRA)
    if new not in known:
        known.append(new)
    terms = [("linear", [x]) for x in LINEAR] + [k for k in known if k[0] != "linear" or k[1][0] not in LINEAR]
    (path / "model.py").write_text(model_src(terms))
    code, out = ws(path, "submit", "model.py")
    assert code == 0 and json.loads(out)["status"] == "ok"
    findings = state["findings"]
    ids = {tuple(f["features"]) for f in findings}
    for form, f in known:
        if tuple(f) not in ids:
            findings.append(dict(id=f"F{len(findings) + 1}", claim=f"{form} effect of {f}", form=form, features=f,
                                 evidence="val MSE dropped", conditions="with linear terms", limitations="one check",
                                 status="supported"))
            ids.add(tuple(f))
    (path / "nb.json").write_text(json.dumps({"log_entry": "scripted", "findings": findings}))
    code, out = ws(path, "notebook", "nb.json")
    assert code == 0, out


@pytest.fixture
def run_dir():
    d = ROOT / "runs" / RUN
    shutil.rmtree(d, ignore_errors=True)
    yield d
    shutil.rmtree(d, ignore_errors=True)


def test_pipeline(run_dir, capsys):
    rng = random.Random(0)
    orch("init", "--run", RUN, "--iters", "3")
    for t in (1, 2, 3):
        spawn = json.loads(orch("begin", "--run", RUN, "--t", str(t)))
        assert all(s["subagent_type"].startswith("researcher-") for s in spawn)
        for s in spawn:
            scripted_iteration(Path(s["workspace"]), rng)
        orch("end", "--run", RUN, "--t", str(t))
        if t < 3:
            info = json.loads(orch("fork", "--run", RUN, "--t", str(t)))
            assert info["new_pairs"] > 0
            items = json.loads(Path(info["evaluator_inputs"]).read_text())["items"]
            scores = {it["pair_id"]: {f: round(rng.random(), 2) for f in
                                      ["evidence", "novelty", "applicability", "complementarity", "contradiction"]}
                      | {"rationale": "x"} for it in items}
            (run_dir / "evaluator" / f"scores_t{t}.json").write_text(json.dumps(scores))
            orch("evals", "--run", RUN, "--t", str(t))
    pairs = json.loads((run_dir / "private" / "pairs.json").read_text())
    done = [p for p in pairs.values() if p.get("tau") is not None]
    assert len(done) == len(pairs) > 0
    out = orch("analyze", "--run", RUN)
    assert "Run noise" in out and "Regression on oracle features" in out
    print(out)


def test_scores_must_be_unit_interval(tmp_path):
    from evaluator import read_scores
    ok = {"evidence": 0.2, "novelty": 1, "applicability": 0.0, "complementarity": 0.55, "contradiction": 0.1}
    (tmp_path / "s.json").write_text(json.dumps({"a": ok}))
    assert read_scores(tmp_path / "s.json", ["a"])["a"]["novelty"] == 1.0
    for bad in (3, -0.1, 1.2, True, "0.5"):
        (tmp_path / "s.json").write_text(json.dumps({"a": ok | {"evidence": bad}}))
        with pytest.raises(ValueError):
            read_scores(tmp_path / "s.json", ["a"])


def test_rules(run_dir):
    orch("init", "--run", RUN, "--iters", "2", "--n_agents", "1")
    w = Path(json.loads(orch("begin", "--run", RUN, "--t", "1"))[0]["workspace"])
    (w / "a.py").write_text("print(open('../../private/run_config.json').read())\n")
    code, out = ws(w, "explore", "a.py")
    assert "Operation not permitted" in out or "PermissionError" in out
    for _ in range(2):
        ws(w, "explore", "a.py")
    code, out = ws(w, "explore", "a.py")
    assert code == 1 and "budget" in out
    code, out = ws(w, "notebook", "x.json")
    assert code == 1 and "Submit" in out
    (w / "model.py").write_text("class Model:\n    def fit(self,X,y): pass\n    def predict(self,X): return X.iloc[:,0]\n")
    assert ws(w, "submit", "model.py")[0] == 0
    code, out = ws(w, "submit", "model.py")
    assert code == 1 and "already submitted" in out
    (w / "bad.json").write_text(json.dumps({"log_entry": "x", "findings": [{"id": "F1"}]}))
    code, out = ws(w, "notebook", "bad.json")
    assert code == 1 and "keys" in out
    code, out = ws(w, "explore", "../x.py")
    assert code == 1
