import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
from checks import CheckError, check_source  # noqa: E402
from evaluate import evaluate  # noqa: E402

TASK = ROOT / "dataset" / "main" / "main_000"
EX = ROOT / "harness" / "examples"


def run(tmp_path, src=None, path=None, **kw):
    if src is not None:
        path = tmp_path / "model.py"
        path.write_text(src)
    return evaluate(TASK, path, log_dir=tmp_path / "log", **kw)


def test_mean_baseline(tmp_path):
    pub, priv = run(tmp_path, path=EX / "mean_model.py")
    assert pub["status"] == "ok" and abs(priv["U"]) < 0.01


def test_oracle_near_one(tmp_path):
    pub, priv = run(tmp_path, path=EX / "oracle_main_000.py")
    assert pub["status"] == "ok" and priv["U"] > 0.95


def test_linear_in_between(tmp_path):
    pub, priv = run(tmp_path, path=EX / "linear_model.py")
    assert 0.2 < priv["U"] < 0.95


def test_public_result_hides_test(tmp_path):
    pub, _ = run(tmp_path, path=EX / "mean_model.py")
    assert set(pub) == {"status", "val_mse", "runtime_s", "error", "submission"}


def test_deterministic(tmp_path):
    src = ("import numpy as np\nclass Model:\n    def fit(self, X, y): self.b = np.random.randn()\n"
           "    def predict(self, X): return np.full(len(X), self.b)\n")
    a, _ = run(tmp_path, src)
    b, _ = run(tmp_path, src)
    assert a["val_mse"] == b["val_mse"]


def test_log_written(tmp_path):
    run(tmp_path, path=EX / "mean_model.py")
    run(tmp_path, "class Model: pass\n")
    lines = (tmp_path / "log" / "evaluations.jsonl").read_text().splitlines()
    assert [json.loads(l)["status"] for l in lines] == ["ok", "rejected"]
    assert len(list((tmp_path / "log" / "submissions").iterdir())) == 2


@pytest.mark.parametrize("src", [
    "import os\nclass Model:\n    def fit(self,X,y): pass\n    def predict(self,X): return X.iloc[:,0]\n",
    "import pandas as pd\nclass Model:\n    def fit(self,X,y): self.t = pd.read_csv('../private/test.csv')\n    def predict(self,X): return X.iloc[:,0]\n",
    "class Model:\n    def fit(self,X,y): open('x')\n    def predict(self,X): return X.iloc[:,0]\n",
    "class Model:\n    def fit(self,X,y): ().__class__.__bases__\n    def predict(self,X): return X.iloc[:,0]\n",
    "from sklearn.datasets import load_iris\nclass Model:\n    def fit(self,X,y): pass\n    def predict(self,X): return X.iloc[:,0]\n",
    "import pandas as pd\nclass Model:\n    def fit(self,X,y): getattr(pd, 'read_' + 'csv')('t.csv')\n    def predict(self,X): return X.iloc[:,0]\n",
    "class Model:\n    def fit(self,X,y): pass\n",
    "class Model:\n    def fit(self,X,y) pass\n",
])
def test_rejected(tmp_path, src):
    pub, priv = run(tmp_path, src)
    assert pub["status"] == "rejected" and priv["U"] is None
    with pytest.raises(CheckError):
        check_source(src)


def test_runtime_error_message(tmp_path):
    pub, _ = run(tmp_path, "class Model:\n    def fit(self,X,y): 1/0\n    def predict(self,X): return X.iloc[:,0]\n")
    assert pub["status"] == "error" and "ZeroDivisionError" in pub["error"]


def test_bad_shape(tmp_path):
    pub, _ = run(tmp_path, "class Model:\n    def fit(self,X,y): pass\n    def predict(self,X): return [0.0]\n")
    assert pub["status"] == "error" and "returned 1 values" in pub["error"]


def test_nan_prediction(tmp_path):
    pub, _ = run(tmp_path, "import numpy as np\nclass Model:\n    def fit(self,X,y): pass\n"
                           "    def predict(self,X): return np.full(len(X), np.nan)\n")
    assert pub["status"] == "error" and "NaN" in pub["error"]


def test_timeout(tmp_path):
    pub, _ = run(tmp_path, "class Model:\n    def fit(self,X,y):\n        while True: pass\n"
                           "    def predict(self,X): return X.iloc[:,0]\n", timeout=2)
    assert pub["status"] == "timeout"
