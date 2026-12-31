# Run the expected-gain decision rule

[Protocol and population](../../research/plans/2026-12-31/GAIN_PLAN_v5.md) · [Study results](../../research/reports/2026-12-31/gain_v5/README.md) · [Frozen model](../../research/reports/2026-12-31/gain_v5/fit/model.json) · [Code for deciding whether to send](router.py)

The caller has one candidate, two active model terms and a notebook entry at a single handoff. The fitted model forecasts the change in the receiver's mean squared error if the caller delivers that candidate. It can send a reminder or withhold a new report. Every decision concerns one offer at a time.

## Use without a model service

From the repository root with Python 3.10 or newer, the following commands read the same [example](../../research/reports/2026-12-31/gain_v5/fit/example.json). The second requires more than 0.02 MSE of predicted benefit. The router itself uses only the Python standard library.

```sh
python -B -m experiments.sharing_v5.router research/reports/2026-12-31/gain_v5/fit/example.json
python -B -m experiments.sharing_v5.router --cost 0.02 research/reports/2026-12-31/gain_v5/fit/example.json
```

For an application, read the model once and call `route` for each incoming candidate.

```python
import json
from experiments.sharing_v5.router import FIT, route

model = json.loads((FIT / "model.json").read_text())
case = json.loads((FIT / "example.json").read_text())
decision = route(case, model, cost=0.0)
if decision["send"]:
    print(case["inbound"])
```

Supply exactly six input fields. The report fields accept the two fixed layouts in [router.py](router.py). An example standard line is `x023 linear r1=+0.2800 r2=+0.2150 n=150 each`. The input must already follow this study's sampling convention. Validate sample identity upstream. The same numbers from different sources may constitute new evidence.

| Field | Meaning |
| --- | --- |
| model | Assigned receiver, `gpt-6-luna` or `gpt-6.3-astra` |
| effort | `low` or `high` |
| base_one, base_two | The two terms used by the starting predictor |
| note | One known, additional association |
| inbound | Candidate report available at the sender before routing |

The form is linear, square (x² − 1), or tanh__ (tanh of 1.5x). Two separate samples, each with 150 or 375 observations, supply screening and replication correlations. All entries refer to the same pair of samples. The router rejects unsupported formats, missing information and inconsistent measurements of a known column. Its parser has no general natural-language duplicate detector.

`expected_gain` has units of conditional-mean MSE. Positive values favor sending. `net_gain` subtracts the chosen cost, and `send` is true only when the result exceeds zero. The `policies` object includes all six fixed comparisons. Only the ridge decision changes with the cost argument. `support_z` is signed minimum absolute correlation times square root of sample size, a ranking heuristic with no p-value interpretation. The intercept plus the sum of `contributions` equals the forecast. Coefficients and contributions are predictive associations. They do not measure causal effects of individual fields. Decisions beyond the sampled bank and model versions require new validation.

## Reproduce from public measurements

Use Python 3.12 with the NumPy, SciPy, scikit-learn, pandas and statsmodels dependencies available to the original harness. Versions from the run are in the [execution record](../../research/reports/2026-12-31/gain_v5/run_record.json). These commands require neither model access nor raw archives. None submits jobs, executes generated model code or writes derived tables.

```sh
python -B -m unittest discover -s experiments/sharing_v5 -t .
python -B -m experiments.sharing_v5.fit verify
python -B -m experiments.sharing_v5.analyze verify
python -B -m experiments.sharing_v5.independent
```

1. Tests cover disjoint fingerprints, balanced folds, assignment counts, message controls, support thresholds, rejection of privileged fields and synthetic end-to-end examples.
2. [fit.py](fit.py) reads both pre-delivery menus, the calibration receiver scores and the registry. It refits only on calibration labels. It verifies hashes in [seal.json](../../research/reports/2026-12-31/gain_v5/fit/seal.json) and checks each out-of-fold prediction, each held-out forecast and every send decision.
3. [analyze.py](analyze.py) joins frozen decisions to the observed counterfactuals. It reconstructs all tables and paired comparisons with whole-task resampling. Only the test split is for evaluating the frozen model.
4. [independent.py](independent.py) rebuilds prompts from the published scout fields, checks the order of the calibration seal and test calls, recomputes validation choices from ten additive error sums per metric, verifies coefficients with a separate SVD solver, and checks risks, intervals and Holm correction with a second implementation. These checks use the reported error sums as measured data.

## Local provenance

The original immutable run is under `runs/dhruv_v5/gain-20261231-v5/`. Only the originating workspace has the full archive. The following local checks additionally compare the raw prompts, outputs, prediction arrays, input matrices, program hashes, timing gates, failure statuses and test losses to the public summaries. They never execute the generated programs.

```sh
python -B -m experiments.sharing_v5.score verify calibration
python -B -m experiments.sharing_v5.score verify test
```

[design.py](design.py) selects the complement of v4, assigns jobs and freezes messages using the prior study's panel and checkpoint helpers. [operator_cli.py](operator_cli.py) records a new folder per job, requires an external live allowance check and verifies the fitted artifact seal before a held-out receiver can start. The numerical percentage argument alone cannot verify a live allowance. [score.py](score.py) verifies the local archive and computes additive loss summaries. Each export uses a new path and exclusive file creation. The original collection is complete. Subsequent experiments need a fresh bank, versioned paths, a separate protocol and a new cost check.
