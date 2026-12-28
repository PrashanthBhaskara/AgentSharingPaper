"""Read-only import checks and fixed CPU baselines; no agents, APIs, or file writes.

Run with python -B. This deliberately does not invoke the upstream evaluator,
pytest fixtures, dataset generators, or pilot workflows that delete/overwrite files.
"""
import ast
import hashlib
import json
from pathlib import Path
import platform
import sys
import warnings

import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LassoCV, LinearRegression

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from dataset.generate import g_std
from dataset.generate_regime import basis
from harness.checks import CheckError, check_source


def verify():
    manifest = json.loads((Path(__file__).parent / "IMPORT_MANIFEST.json").read_text())
    for rel, entry in manifest["files"].items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == entry["sha256"], rel
    for rel, digest in manifest["original_files_sha256"].items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == digest, rel
    sources = [p for p in ROOT.rglob("*.py") if ".git" not in p.parts]
    for path in sources:
        ast.parse(path.read_text(), filename=str(path))
    good = sorted((ROOT / "harness/examples").glob("*.py"))
    for path in good:
        check_source(path.read_text())
    tree = ast.parse((ROOT / "tests/test_harness.py").read_text())
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "parametrize" and node.args and isinstance(node.args[0], ast.Constant):
                if node.args[0].value == "src":
                    bad.extend(ast.literal_eval(node.args[1]))
    assert len(bad) == 8
    for source in bad:
        try:
            check_source(source)
        except CheckError:
            pass
        else:
            raise AssertionError("Invalid fixture unexpectedly accepted")
    tasks = []
    for key_path in sorted((ROOT / "dataset").glob("*/*/private/answer_key.json")):
        task = key_path.parents[1]
        key = json.loads(key_path.read_text())
        expected = key.get("generator_args", key)
        record = {"task": str(task.relative_to(ROOT)), "rows": {}}
        for split in ["train", "val", "test"]:
            folder = "private" if split == "test" else "public"
            frame = pd.read_csv(task / folder / (split + ".csv"))
            assert frame.shape == (expected["n_" + split], expected["p"] + 1)
            assert frame.columns[-1] == "y" and frame.columns.is_unique
            assert np.isfinite(frame.to_numpy()).all()
            record["rows"][split] = len(frame)
        tasks.append(record)
    assert len(tasks) == 11
    metrics = []
    for rel in ["dataset/main/main_000", "dataset/regime_v1/regime_v1_000"]:
        task = ROOT / rel
        key = json.loads((task / "private/answer_key.json").read_text())
        frames = {s: pd.read_csv(task / ("private" if s == "test" else "public") / (s + ".csv"))
                  for s in ["train", "val", "test"]}
        x = {s: f.drop(columns="y").to_numpy() for s, f in frames.items()}
        y = {s: f["y"].to_numpy() for s, f in frames.items()}
        base_test = float(np.mean((y["test"] - y["train"].mean()) ** 2))
        denom = base_test - key["noise_var"]
        assert denom > 0
        rows = []
        def score(name, val, test, privileged=False):
            vm = float(np.mean((y["val"] - val) ** 2))
            tm = float(np.mean((y["test"] - test) ** 2))
            assert np.isfinite([vm, tm]).all()
            rows.append({"model": name, "validation_mse": vm, "test_mse": tm,
                         "test_U": (base_test - tm) / denom, "oracle_privileged": privileged})
        score("training_mean", np.full(len(y["val"]), y["train"].mean()),
              np.full(len(y["test"]), y["train"].mean()))
        model = LassoCV(cv=5, random_state=0).fit(x["train"], y["train"])
        score("raw_feature_lasso_cv5", model.predict(x["val"]), model.predict(x["test"]))
        if key.get("family") == "regime_v1":
            model = GradientBoostingRegressor(n_estimators=250, max_depth=3, random_state=0).fit(x["train"], y["train"])
            score("gradient_boosting_250_depth3_seed0", model.predict(x["val"]), model.predict(x["test"]))
        transform = basis if key.get("family") == "regime_v1" else g_std
        b = {s: np.column_stack([transform(t, a) for t in key["terms"]]) for s, a in x.items()}
        model = LinearRegression().fit(b["train"], y["train"])
        score("exact_answer_key_basis_ols", model.predict(b["val"]), model.predict(b["test"]), True)
        metrics.append({"task": rel, "noise_variance": key["noise_var"], "models": rows})
    return {"verification_date": "2026-12-28", "status": "passed",
            "scope": "Import hashes, AST parsing, static checker fixtures, CSV integrity, and direct CPU reference fits; not agent or sharing results",
            "upstream_unit_tests_executed": False,
            "reason": "Stock evaluator/pytest/pilot cleanup and overwrite behavior conflicts with preservation instructions",
            "imported_file_hashes_verified": len(manifest["files"]),
            "original_file_hashes_verified": len(manifest["original_files_sha256"]),
            "python_sources_parsed": len(sources), "valid_sources_accepted": len(good),
            "invalid_sources_rejected": len(bad), "datasets": tasks, "fixed_baseline_replays": metrics,
            "versions": {"python": platform.python_version(), "numpy": np.__version__,
                         "pandas": pd.__version__, "scipy": scipy.__version__, "scikit_learn": sklearn.__version__}}


if __name__ == "__main__":
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = verify()
        result["warnings"] = sorted(set(str(w.message) for w in caught))
    print(json.dumps(result, indent=2))
