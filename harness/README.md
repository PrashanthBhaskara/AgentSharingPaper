# Evaluation harness

Agents can explore `public/` freely, but their **only scored artifact is one file, `model.py`**:

```python
class Model:
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None: ...
    def predict(self, X: pd.DataFrame):  # array-like, shape (n,)
        ...
```

`evaluate.py` scores a submission:

1. **Static check** (`checks.py`): imports limited to numpy / pandas / scipy / sklearn and safe stdlib modules. No file, network or process access (`open`, `pd.read_*`, `np.load`, `os`, `getattr`, dunder tricks, ...). There must be a top-level `Model` with `fit` and `predict`.
2. **Isolated run** (`runner.py`): a separate `python -I` process in an empty temp directory. It fits on train and predicts val and test X; it never receives val or test `y`. Seeds are fixed (0), BLAS is limited to 2 threads, and the default timeout is 30 s.
3. **Scoring** in the parent process:
   - **public result**, returned to the agent: `status` (`ok` / `rejected` / `error` / `timeout`), `val_mse`, `runtime_s`, `error`, `submission` hash.
   - **private result**, logged only: `test_mse`, normalized utility `U` (see main README), and `val_U`.
4. **Log**: each call appends to `<log_dir>/evaluations.jsonl` and snapshots the file to `<log_dir>/submissions/NNN_<hash>.py`. Keep `log_dir` outside any directory an agent can read.

```bash
python harness/evaluate.py --task dataset/main/main_000 --model harness/examples/linear_model.py --private
python -m pytest tests/ -q
```

Reference points on `main_000` (test U~): mean 0.00, lasso on raw features 0.65, oracle basis 1.02. The oracle can exceed 1 because the realized test noise is slightly below sigma^2.

**Limitation:** the static check is best-effort, not a security boundary. Before running untrusted agents at scale, also run the child process under an OS sandbox (e.g. `sandbox-exec` / a container) with no read access to `private/`.
