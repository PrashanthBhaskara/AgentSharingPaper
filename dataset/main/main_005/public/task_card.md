# Task main_005

Predict `y` from the features `x001` ... `x100` (100 features).

- `train.csv`: 1000 rows, `val.csv`: 500 rows. Columns: the features, then `y`.
- Your model is scored on a held-out test set drawn from the same distribution.
- Metric: mean squared error on the test set (lower is better).

Goal: find out how `y` depends on the features and minimize test error.
