# Reproducing the novelty crossover

[Study plan](../../research/plans/2026-12-30/NOVELTY_PLAN_v4.md) · [Reserved task IDs](../../research/plans/2026-12-30/RESERVED_v4.json) · [Results](../../research/reports/2026-12-30/novelty_v4/README.md) · [Exploratory feature check](../../research/plans/2026-12-30/FEATURE_RESPONSE_v4.md)

The five roles comprise four GPT-6 Luna scouts assigned disjoint feature groups and one generalist who writes Python models. Two held-out messages exchange roles across two recipient notebooks. This makes the content, length and quality of the messages identical in aggregate for new and repeated delivery. All 64 reserved task IDs are used. Keep them out of future independent samples even when a particular worker failed. The [bank](../../research/plans/2026-12-30/NATIVE_BANK_v2.json) has 192 unreserved tasks after this study.

## Public, read-only checks

Run the following from the repository root in the [numerical environment](../sharing_v1/requirements.txt) with statsmodels installed. The public audits read text, regenerate synthetic arrays and calculate statistics. They do not call a provider, import any proposed predictor or write under the run directories.

```sh
python -B -m unittest experiments.sharing_v4.test_design experiments.sharing_v4.test_analysis -v
python -B -m experiments.sharing_v4.analyze verify
python -B -m experiments.sharing_v4.independent
python -B -m experiments.sharing_v4.projection
```

Use Python 3.12 and the study versions recorded in the report for exact numerical replay. The main verifier checks byte-level reproduction of the reported analysis. The separate verifier uses numerical tolerances. To draw a fresh figure, pass an unused PNG path to `python -B -m experiments.sharing_v4.plot` with Pillow available.

## What each release file contains

| File in the results directory | Interpretation |
| --- | --- |
| `tasks.csv` | Task fingerprint, stratum, training and fit sizes, reference errors and number of supported paired reports |
| `scouts.csv` | Four candidates per scout, reported choice, prompt and response hashes, usage, timing and identity |
| `packets.csv` | Pair member 0 or 1, common base terms, two measured correlations, support check and single-addition diagnostic |
| `continuations.csv` | One row per model call. Includes notebook side, delivery, program status, validation decision, attempted and selected errors, checksums and usage |
| `squared_errors.json` | Sums of squared errors in ten consecutive equal blocks of each scored split. Task keys identify the starting predictors. Task keys plus a side suffix identify the two mechanical addition checks. Job keys identify submitted predictors with the specified failure fallback |
| `matched.csv` | One row per task, model, effort and orientation with all three job IDs, errors and paired gains |
| `task_effects.csv` | One record per independent seed. Errors are averaged over four settings and two orientations |
| `metrics.json` | Policy means, paired intervals, adjusted tests, subgroups, assignment sensitivities and usage |
| `response_to_features.csv` and `.json` | Signed prediction projections and their exploratory task-level contrasts |
| `lock.json` and `run_record.json` | Code and input hashes, reviewed allowance checks, run identifiers, environment and overlap checks |

The score sums use 75 validation or 1,000 test examples per block. Add the ten entries and divide by 750 or 10,000. Blocks are for verification only. Treat each task seed as one statistical unit. A rejected or invalid submission retains the base under the final policy. A rejected but valid program has its own score under the submitted-program diagnostic. Invalid programs fall back to the starting predictor in both views.

## Local audit and data preservation

`design.py` constructs the sample and renders text, `operator_cli.py` dispatches a frozen range through the signed-in client, and `isolate.py` applies a macOS sandbox profile to the external runner. The operator excludes API keys from its environment, requires a ChatGPT login and checks a recent allowance observation. The external monitor handled balance comparisons and authorized each bounded range. A numeric timestamp in a shell command cannot enforce a billing cap. Do not use the dispatcher to reproduce completed results.

All original prompts, model code, response events, grade logs, private input matrices and per-row predictions remain in the local Git-ignored `runs/dhruv_v4/novelty-20261230-v4/` archive. The following stronger read-only checks use that archive. They verify exact inputs, traces and submission receipts and recompute loss and projection exports from saved predictions without rerunning the generated code.

```sh
python -B -m experiments.sharing_v4.score verify
python -B -m experiments.sharing_v4.projection audit
```

A later replication needs a new versioned design, new run location, disjoint task reservations and fresh provider allowance checks. The v2 native dispatcher predates these reservations. Check the published reservation file before preparing any future wide task.
