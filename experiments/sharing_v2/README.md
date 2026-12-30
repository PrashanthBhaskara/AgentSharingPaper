# Sharing v2

[Local design lock](../../research/plans/2026-12-30/TEST_PLAN_v2.md) · [Statistical model](../../research/plans/2026-12-30/MODELING_v2.md) · [Observed results](../../research/reports/2026-12-30/sharing_v2/README.md) · [Open-ended registry](../../research/plans/2026-12-30/NATIVE_BANK_v2.json)

## Reproduce the controlled study without model calls

Run at the repository root with the original numerical environment. The compact results retain exact receiver choices, job IDs, model settings, token counts, prompt hashes, case seeds, the design lock and all computed tables. These commands only read files and use the CPU.

```sh
python -B -m unittest experiments.sharing_v2.test_study experiments.sharing_v2.test_native -v
python -B -m experiments.sharing_v2.analyze verify research/reports/2026-12-30/sharing_v2
python -B -m experiments.sharing_v2.independent research/reports/2026-12-30/sharing_v2
```

The exact rebuild checks serialized scores and hashes. Numerical library, hardware or RNG changes can affect the last bits. The independent check uses tolerances, reconstructs the regression design separately, fits the adjustment by SVD least squares, recomputes actual test losses, and checks statistical comparisons against SciPy and statsmodels.

- [design.py](design.py) defines 48 six-problem task blocks, the seed space and the prompts. Each residual signal is a mixture of two candidate terms. A separate calibration draw scales it to approximately unit population variance. Fit, validation and test use disjoint draws of 192, 128 and 4,096 rows. The population target is the analytic conditional mean of the generator.
- [dispatch.py](dispatch.py) is the local text-only Codex operator. No generated program executes in this controlled experiment. It records six choices per response, observable events, timings and token counts. API keys and user configuration are excluded. Control the actual account and credit checks **outside** this script. Its numerical arguments merely record the monitor readings. They cannot enforce a provider billing cap on their own.
- [records.py](records.py) checks the frozen questionnaires, data hashes, assignments and observed public responses. [analyze.py](analyze.py) averages replicas within case before forming each contrast. [inference.py](inference.py) contains the paired estimates, bootstrap and Holm adjustment. Use [sizing.py](sizing.py) for numerical power calculations. [policy.py](policy.py) fits and evaluates the conditional sharing rule.
- [plot.py](plot.py) renders the figure with Pillow to a new path only. Never rerun a writer against an existing release. Retain the original in place and create a new version for a revised figure.
- The full local trace tree is under `runs/dhruv_v2/sharing-20261230-b48-v1/`. Every live assignment creates its own directory. The model sees text in an isolated working directory. No analysis prompt includes the answer keys or held-out outcomes. The generator and limited interface make this an internal, reproducible development comparison.

## Avoid duplicate inference

The frozen 496-job schedule belongs to the run above. Do not resubmit it. A verified receipt takes priority over re-execution. One sender serves all models, effort levels and draws within its block. Replaying the same starting text is deliberate only across the named model and effort settings and for the eight scheduled repeat blocks. Check team branches, run IDs, task fingerprints and assignments before scheduling any new collection. Private runs on other machines require a shared reservation record to exclude overlap with certainty.

## Open-ended experiments

The native extension builds on the original single-file researcher interface. It accepts the existing grade receipts and adds mandatory model and effort fields to assignments and usage. Operators must enforce actual runtime settings and record them. Keep grading, credentials, sibling jobs, hidden targets and private source files outside researcher access. Follow the [isolation and return contract](../sharing_v1/README.md) for generated code.

The three bridge inputs are already prepared locally under `runs/dhruv_v1/`. Each contains five independent role requests. Do not prepare them again.

| Task | Existing ID | Status |
| --- | --- | --- |
| dev_01 | `bridge-20261230-dev_01-v2` | Five inputs prepared, no model responses |
| dev_02 | `bridge-20261230-dev_02-v2` | Five inputs prepared, no model responses |
| dev_03 | `bridge-20261230-dev_03-v2` | Five inputs prepared, no model responses |

[Native bank](native_bank.py) commands perform **local preparation and collection only**. The following illustrates a separate unused bank task. First reserve the task with the team and choose unique IDs. A new directory is required at every stage. The prefix collector needs five external submission folders. The final collector needs all assigned continuation folders.

```sh
python -B -m experiments.sharing_v2.native_bank prepare wide_000 --id example-wide000-prefix
python -B -m experiments.sharing_v2.native_bank collect example-wide000-prefix runs/fresh-prefix-returns --id example-wide000-forks --factorial
python -B -m experiments.sharing_v2.native_bank collect example-wide000-forks runs/fresh-fork-returns --id example-wide000-report
```

Omit `--factorial` when collecting bridge prefixes to keep the initial Astra-medium receiver condition. With the flag, the same checkpoint and donor report go to Luna and Astra at low and high effort. Every recipient gets two fresh silent draws and two draws per eligible peer packet. Senders never receive their own report. Exact duplicates are removed before dispatch. The first supported finding rule is fixed. Zero-eligible recipients abstain with zero policy gain and remain in the role denominator. Their missing conditional message effects do not become evidence that a particular message failed.

The native collector requires a literal `effort` field beside `model` in each usage record. It uses the same best-by-validation selection as v1. Each role averages over its available reports first. Average the five roles equally within condition, then use independent tasks for uncertainty. This estimand differs from the equal-directed-pair average in the first exploratory pilot.

The self-contained exchange check in [check_exchange.py](check_exchange.py) makes an isolated synthetic fixture containing invalid submissions, with no model calls. Its artifacts are labeled and excluded from all pilot statistics. The bank keeps the earlier project seeds and versioned artifacts intact.
