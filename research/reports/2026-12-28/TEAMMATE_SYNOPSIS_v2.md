# Teammate work: imported branches, implementation, and evidence

**Version:** 2. **Review/import date:** 28 December 2026. **Repository:** [PrashanthBhaskara/AgentSharingPaper](https://github.com/PrashanthBhaskara/AgentSharingPaper). **Integration branch:** `dhruv/import-teammate-work-2026-12-28`.

The project now has a concrete implementation of the proposed synthetic research setting: two dataset banks, a single-file model evaluator, five researcher personas, a separate transfer-feature evaluator, and orchestration for one-step sharing experiments. The new harder bank was motivated by reported rapid saturation on the original tasks. The implementation collects transfer labels and fits diagnostic regressions; it does not yet deploy a learned sharing selector.

The branches include source code, generated datasets, tests, and documented observations. They do **not** include the saved agent runs underlying the saturation/probe claims. Fixed CPU baselines were independently replayed during this import; those are distinct from LLM-agent or communication results.

## 1. What was imported

| Source | Pinned commit | Contribution | Relationship |
| --- | --- | --- | --- |
| `main` | [b9d68e3](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/b9d68e35c00c8f7f21a2c546ddc78f07bf585907) | Original synthetic generator, ten task datasets, and proposal. | Base of the teammate work. |
| `evaluation-harness` | [8383374](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/838337452ca69b82ed441b9da4914c32639cb54e) | Model interface, execution/scoring harness, baseline models, and tests. | Extends teammate main; [PR 1](https://github.com/PrashanthBhaskara/AgentSharingPaper/pull/1) was open at inspection. |
| `pilot-agents` | [0b035d5](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/0b035d58f2fcbf2fc4f0e6d6bd0faea7c3e2c5b9) | Researcher prompts, transfer evaluator, workspaces, forks, and post-hoc analysis. | Builds on evaluation-harness; [PR 3](https://github.com/PrashanthBhaskara/AgentSharingPaper/pull/3) targets that branch. |
| `regime-v1-dataset` | [e6bb0b9](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/e6bb0b9111189d0381d49c6c632cf3083682cce8) | A harder generator, one frozen dataset, diagnostics, tests, and reported probe. | Separate extension of teammate main; [PR 2](https://github.com/PrashanthBhaskara/AgentSharingPaper/pull/2) was open. |

Git attributes these contribution commits to `frank22lin`, with the original bank dated 7 December, the harness 9 December, and the pilot/new bank 24 December. This is Git metadata, not independent authentication of authorship or run provenance.

All three topic branches have local tracking branches under `teammates/`. Their contents are combined in the integration branch. **All 16 pre-existing project files remain byte-identical.** Ninety-one upstream files were materialized and checked against their Git blob hashes. The active harness is the pilot-compatible version; its older evaluator is preserved under `research/imports/2026-12-28/upstream-variants/`. Upstream README versions are preserved separately because our existing README already occupied that path. The historical compiled cache is preserved as bytes rather than activated.

The [import manifest](../../imports/2026-12-28/IMPORT_MANIFEST.json) records every source commit, original path, destination, and hash. Source ancestry is retained after the additive content import so the combined work can be compared with the shared repository's main branch. No teammate source branch or main branch is rewritten.

## 2. The datasets

### Original bank: ten randomized problems

[dataset/generate.py](../../../dataset/generate.py) produces `main_000` through `main_009`. Each committed problem has **100 features, 1,000 training rows, 500 validation rows, and 5,000 test rows**. Twelve features enter ten signal terms: five linear terms, two centered squares, two products, and a threshold indicator. The other 88 features are distractors.

Inputs are independent standard Gaussians. Each basis term has mean zero and variance one, with signed coefficients controlling its signal-variance share. Signal variance is one and noise variance is one, giving oracle population R-squared 0.5. The ten tasks have different equations and seeds, but share the same mechanism family. Train, validation, and test are iid within a problem.

The generator writes a public training/validation/task-card directory and a private test/answer-key directory. The existing generator can overwrite a bank, so its default regeneration command must not be run in place under this project's preservation instructions.

### New bank: one harder conditional-structure problem

[dataset/generate_regime.py](../../../dataset/generate_regime.py) adds `regime_v1_000`: **100 features, 1,500 training rows, 750 validation rows, and 10,000 test rows**. Fourteen features enter ten terms: two linear, two tanh, two sine-of-product, two gated-linear, and two gated-square terms.

Each gate switches between different payload terms above and below a threshold. The bank is designed to be harder through joint-feature structure and conditional regimes. **It does not introduce train/test distribution shift.** Noise variance is 3/7 and oracle population R-squared is 0.7. Only one new task is committed; the generator can create more and refuses an existing bank.

The combined import contains **11 tasks and 77,250 data rows**. These support within-family experiments; they do not establish generalization to unseen mechanism families. [docs/regime_v1.md](../../../docs/regime_v1.md) gives the design and diagnostic details.

## 3. How the evaluator works

A researcher submits one `model.py` defining `Model.fit(X, y)` and `Model.predict(X)`. [harness/checks.py](../../../harness/checks.py) first checks its syntax, allowed imports, interface, and selected prohibited operations. [harness/runner.py](../../../harness/runner.py) fits the model on training data and obtains validation/test predictions in a separate Python process. Defaults include a 30-second timeout, fixed seeds, and two BLAS threads.

[harness/evaluate.py](../../../harness/evaluate.py) computes MSE in the parent process. Researchers receive validation MSE and execution status. Private records retain test MSE and normalized utility,

\[
\widetilde U=\frac{\operatorname{MSE}_{mean}-\operatorname{MSE}_{model}}
{\operatorname{MSE}_{mean}-\sigma^2}.
\]

The reference mean model uses the training mean. Utility zero matches that model; utility one corresponds to the population noise floor. Finite-sample values can exceed one and are not automatically erroneous. This implementation scores noisy targets, rather than the noiseless mean-function error proposed as an additional synthetic endpoint in our December plan.

The pilot adds an option to retain validation/test predictions privately, needed for diagnostics. Otherwise the harness files match the evaluation branch. The root public dataset includes validation labels, while pilot workspaces expose training data and validation scores through submissions. Development feedback is reusable; test outcomes must remain sealed.

## 4. The agents and sharing experiment

The five researcher definitions are in [.claude/agents](../../../.claude/agents):

| Persona | Research lens |
| --- | --- |
| Sparse linear | Lasso, sparse feature selection, and linear structure. |
| Transform | Per-feature shapes such as squares, thresholds, and splines. |
| Interaction | Joint-feature and interaction search. |
| Black box | Boosting/forests and feature importance. |
| Generalist | No prescribed methodological lens. |

A sixth file defines the **Transfer Evaluator**, which scores evidence, novelty, applicability, complementarity, and contradiction from a discovery and recipient-visible state. All profiles use `model: inherit`; five personas do not by themselves demonstrate different model providers or versions.

The Python code provides mechanics rather than provider calls. A Claude Code coordinator must spawn the named subagents. Default configuration is five researchers on `main_000`, ten iterations, with three exploration scripts and one model submission per researcher per iteration.

The loop in [pilot/orchestrate.py](../../../pilot/orchestrate.py) is:

1. Run each main researcher independently and record its notebook, model, and validation feedback.
2. Collect findings with new IDs that the researcher has labeled supported.
3. Copy each other recipient's workspace and give each fork one discovery.
4. Continue each fork for one iteration; continue the recipient's independent main line too.
5. Compute one-step tau as the fork's test utility minus the main line's next-iteration utility.
6. Add an empty fork for every recipient to estimate continuation noise.
7. Score transfer features without providing outcomes, then analyze the paired labels.

With five researchers and F new discoveries at a checkpoint, there are **4F treatment forks plus five empty forks**. The cost can grow rapidly. Main lines never receive discoveries, which avoids accumulated treatment contamination in the source trajectories.

[pilot/analyze.py](../../../pilot/analyze.py) produces learning curves, term coverage, an oracle fit on the union of discovered terms, empty-fork noise, and regressions using evaluator or privileged oracle features. Its leave-recipient/source/checkpoint-out diagnostics are not held-out-task validation. Main-line controls also have a different restore history from copied treatment forks; empty forks are useful diagnostics, while symmetric restored send/withhold arms would better match the causal design in our proposal.

**No learned deployment policy is implemented yet.** Every eligible discovery is tested against every other researcher. Evaluator features are explanatory covariates and regression inputs, not an online send/withhold decision.

## 5. What results are available

### Freshly reproduced CPU reference results

The following values were recomputed directly from the imported CSVs using fixed models. These runs use the inspected basis functions but bypass the upstream evaluator's destructive temporary-directory lifecycle. They are reference fits, not LLM-agent results or causal sharing effects.

| Task | Model | Validation MSE | Test MSE | Test utility |
| --- | --- | ---: | ---: | ---: |
| main_000 | Training mean | 2.1185 | 2.0692 | 0.0000 |
| main_000 | Raw-feature LassoCV | 1.4951 | 1.3785 | 0.6460 |
| main_000 | Privileged true-basis OLS | 1.0194 | 0.9781 | 1.0205 |
| regime_v1_000 | Training mean | 1.4689 | 1.4748 | 0.0000 |
| regime_v1_000 | Raw-feature LassoCV | 1.0059 | 1.0460 | 0.4099 |
| regime_v1_000 | Gradient boosting, 250 depth-3 trees, seed 0 | 0.8956 | 0.9208 | 0.5295 |
| regime_v1_000 | Privileged true-basis OLS | 0.4128 | 0.4361 | 0.9928 |

The lasso and true-basis values match the upstream documentation to its printed precision. The original task's oracle value above one reflects realized noise, not a hard scoring ceiling violation.

**Gradient-boosting discrepancy:** upstream regime documentation gives test MSE 0.9090 and utility 0.541. The explicit local configuration here gives test MSE 0.9208 and utility 0.5295. The committed docs do not supply a saved fitted artifact and complete configuration/environment that resolves this difference. Treat it as a reproducibility discrepancy, not proof that either computation is wrong. Exact constructor settings are in the [read-only verifier](../../imports/2026-12-28/verify_import_readonly.py), with results and library versions in [LOCAL_VERIFICATION.json](LOCAL_VERIFICATION.json).

### Teammate-reported agent observations

[The regime design document](../../../docs/regime_v1.md) reports:

- Original pilot agents reached test utility around 0.95-1.0 after one iteration, leaving little room for helpful messages.
- One transform-persona probe on the new bank reached validation MSE 0.668, test MSE 0.676, and utility 0.764 after three explorations and one submission.
- That probe found the gates but missed the sine-product terms. The oracle utility is about 0.993, leaving roughly 0.23 utility headroom.
- The probe used a Codex engine, unlike the reported original Claude pilot, so it is not a controlled cross-bank comparison.

These are **documentation claims**. None of the inspected branch trees contains saved pilot runs, evaluation JSONL, paired outcomes, evaluator score files, transcripts, or the probe's model/predictions. Ignored local runs may exist on teammates' machines. The correct status is that the evidence is not available in these commits, rather than a claim that the runs never happened.

The docs also say a cheap pairwise-product screen finds the main interaction pairs near the top. Whether this harder bank stays difficult for an interaction specialist across seeds remains open. An oracle term-drop gap measures idealized modeling headroom, not the benefit of sending a packet.

## 6. Gaps that matter for the paper

1. **Recover run evidence.** Obtain original model artifacts, task/model versions, prompts, notebooks, budgets, and pair-level outcomes before treating the reported probe/saturation as paper evidence. No such records were invented during import.
2. **Protect evaluator information.** Answer keys, explicit equations, oracle examples, and test labels are in the repository. Unrestricted access to the checkout or Git history defeats the hidden-DGP premise. Public-only filesystem isolation must cover the whole agent, not only exploration subprocesses.
3. **Preserve all versions.** Stock pilot/tests contain recursive deletion and repeated overwrites, while the evaluator deletes temporary artifacts. These workflows conflict with current project instructions and were not launched. A versioned, append-only adapter is needed before running the full pilot.
4. **Extend regime grading.** `pilot/oracle.py` supports the original lin/sq/prod/thr terms. The richer term-credit rubric in regime documentation is a specification, not implemented grader support. Do not use the old coverage/oracle grading unchanged on regime_v1.
5. **Strengthen transfer identification.** Use symmetric restored controls, repeated stochastic trials, longer prespecified horizons when needed, exact cost accounting, and prospective whole-policy comparisons. One-step tau is narrower than final-workflow gain.
6. **Train and test an actual selector.** Collect multiple independent tasks and use task/ancestry splits, then evaluate send/withhold policies. Current post-hoc fits on one task cannot establish H2/H3.
7. **Fix measurement details.** Existing tentative findings upgraded under the same ID are not treated as new supported findings. Pair IDs reveal source/recipient names despite the evaluator's intended blinding. Researcher-assigned supported status is not independent evidence validation. Full transcripts, exact model versions, token costs, and total budget caps are absent.

## 7. Checks completed during this import

- Verified all 91 materialized upstream files against source blob/hash records, and all 16 pre-existing project files unchanged.
- Parsed 22 Python sources without executing their workflows.
- Exercised the static checker on three valid source examples and eight invalid fixtures; all behaved as expected.
- Validated all 33 CSV files for expected row/column counts, numeric finiteness, and a target column, covering 11 tasks and 77,250 rows.
- Replayed seven fixed CPU baseline fits across the two representative tasks. No model API calls or new agent-sharing experiments were run.

The upstream pytest suite was **not** run: its pilot fixture recursively deletes `runs/_pytest_pilot`, some tests overwrite generated model files, and harness `TemporaryDirectory` removes intermediate data. These are observed code behaviors, not hypothetical warnings. Static/source/data checks and direct reference fits supplied verification without modifying the imported implementations.

The first verification attempt used a Python installation lacking NumPy; that failed attempt is preserved in [VERIFICATION_ATTEMPT_01.json](VERIFICATION_ATTEMPT_01.json). The installed scientific interpreter then completed the checks; no dependencies were installed. The read-only verifier can be rerun with that environment:

```bash
/opt/anaconda3/bin/python -B research/imports/2026-12-28/verify_import_readonly.py
```

The most useful next step is to obtain the teammates' raw probe/pilot artifacts and make the workspace/evaluator lifecycle preserve every version. Then test complementary personas on several untouched regime tasks before scaling transfer-label collection.
