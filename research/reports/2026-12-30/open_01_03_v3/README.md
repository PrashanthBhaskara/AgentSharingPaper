# Does a peer message help when five agents write their own models?

**The average benefit was small and depended on the task.** On `dev_01`–`dev_03`, sending a single report reduced prediction error from 0.301534 to 0.300079 after validation, a **0.48% reduction**. Without `dev_01`, the reduction was **0.015%**. Every model and effort combination had at least one task on which sharing hurt.

**The messages mostly repeated what recipients already had.** All 20 feature reports concerned a term already documented or present in the receiving model. Four other reports offered advice about a method. These data give little evidence about delivering a genuinely missing discovery.

**Development results · 30 December 2026 · `Dhruv_tests` · 327 jobs · 654 completed turns · $0 additional spend observed**

[Results](metrics.json) · [All jobs](jobs.csv) · [Paired differences](comparisons.csv) · [Message audit](packets.csv) · [Run record](run_record.json) · [Reproduction](#reproduction)

## What carried over

The [earlier controlled experiment](../sharing_v2/README.md) showed a 9.28% error reduction when agents chose among five candidate terms. The signs of all four model-by-effort averages repeated here, but the size of the improvement did not carry over. Luna at high effort was effectively flat, and even its direction changed when scoring against noisy outcomes. Astra achieved lower average error than Luna on each task when averaged over effort and delivery. **A stronger receiver can perform better overall without obtaining a reliable benefit from a message.**

Here each agent wrote a complete Python predictor. The donor, prompts, data, task difficulty and validation regime also differed from the controlled experiment. These differences prevent attributing the smaller gain to the open-ended action space alone. The original [`dev_00` pilot](../dev00_v1/README.md) had a 0.65% improvement against its designated control and reversed on a no-message replay. It used one Astra-medium continuation setting and unequal repetition counts. Its results stay separate.

![Task-level gains and mean silent and shared errors by receiver and reasoning effort. Each setting changes direction across tasks.](sharing_by_task.png)

### Sharing gain by receiver

Positive gain means lower test mean squared error against the true conditional mean. Each percentage divides mean gain by the corresponding silent error. The figure rounds to four decimals. The tables retain smaller effects.

| Receiver | Effort | Silent | With report | Gain | Error reduction | Earlier controlled gain |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GPT-6 Luna | Low | 0.305573 | 0.305745 | −0.000172 | −0.056% | −0.00326 |
| GPT-6 Luna | High | 0.305517 | 0.305491 | +0.000026 | +0.009% | +0.06843 |
| GPT-6.3 Astra | Low | 0.298883 | 0.294886 | +0.003997 | +1.337% | +0.05136 |
| GPT-6.3 Astra | High | 0.296162 | 0.294196 | +0.001966 | +0.664% | +0.04691 |
| **Equal-weight average** | | **0.301534** | **0.300079** | **+0.001454** | **+0.482%** | **+0.04086** |

Astra low had the largest observed sharing benefit. Astra high had the lowest shared error. Increasing effort raised the sharing gain by 0.000198 on Luna and lowered it by 0.002031 on Astra. The difference between those changes, Astra minus Luna, was −0.002229. Across tasks it was −0.011364, +0.011167 and −0.006491. The earlier controlled interaction was −0.07614. Three tasks cannot establish stable model or effort rankings.

### Where the mean came from

| Task | Luna low | Luna high | Astra low | Astra high | Mean gain | Error reduction | Silent replay RMS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dev_01` | −0.000800 | +0.000020 | +0.014209 | +0.003665 | +0.004273 | +1.443% | 0.004535 |
| `dev_02` | −0.000035 | +0.000523 | −0.007899 | +0.003826 | −0.000896 | −0.310% | 0.039087 |
| `dev_03` | +0.000319 | −0.000465 | +0.005683 | −0.001592 | +0.000986 | +0.309% | 0.005228 |

- `dev_01` contributed 97.9% of the net mean gain. Leaving out one task at a time produced gains from +0.000045 to +0.002630. Excluding `dev_01` changed the Astra-low estimate from +0.003997 to −0.001108.
- The two draw-specific grand means were +0.001488 and +0.001421. **Every task changed sign between draws.** For example, Astra low receiving a Transform report in the Interaction role on `dev_01` gained 0.13351 on its first draw and tied on its second. On `dev_02` that same route lost 0.09705 and then gained 0.00869.
- Across 192 matched differences there were **45 improvements, 41 losses and 106 ties** within 1e−10. Both arms kept the original predictor in 105 ties. After averaging both draws there were 29 wins, 26 losses and 41 ties among 96 recipient–packet–setting combinations. In eight combinations both message draws beat both silent draws. In six, both lost to both.
- The root mean square difference between two independent silent attempts after validation was 0.022918 across 60 task–role–setting combinations. It describes replay variability. Uncertainty in the grand mean uses the variation across task means. Equal weighting over all directed messages instead of recipients gave +0.001509.

**The independent sample is three generated tasks.** The same checkpoints, data and controls enter many comparisons. A descriptive 95% t interval across the three task gains is −0.00505 to +0.00795 with two degrees of freedom. Its normality assumption is unverifiable here. A two-sided exact sign test gives p = 1.00 for two positive and one negative task. With three nonzero task differences even unanimous signs give p = 0.25. All model, effort and content contrasts are exploratory. See [uncertainty and weighting checks](diagnostics.json).

## What validation changed

| Outcome | Silent | With report | Gain | Error reduction |
| --- | ---: | ---: | ---: | ---: |
| New submission alone | 0.308870 | 0.323695 | −0.014824 | −4.80% |
| Validation-selected predictor, primary | 0.301534 | 0.300079 | +0.001454 | +0.48% |
| Validation-selected predictor, noisy test targets | 0.730484 | 0.728992 | +0.001492 | +0.20% |

Without the option of retaining the starting model, the average message submission performed worse. The largest negative difference was at Luna low, where the new submission gain was −0.071595. Two shared Luna-low submissions on `dev_03` had test risk above 1.0. Validation rejected both. The exact job IDs are in [diagnostics](diagnostics.json).

Validation kept the prefix for **196 of 312** continuations, including 78 of 120 silent runs and 118 of 192 message runs. Luna kept 130 of 156 starts and Astra kept 66 of 156. This matters when comparing receivers. A weak update often produces a tie under the retention policy. Validation makes accepting a new program optional. These two scores describe different policies for using the same submissions.

## What was actually shared

The two designated donors were Transform and Interaction. Each sent its first supported finding to each of the other four roles. The recipient received one report at a time. There were six donor findings, 24 directed deliveries before model and draw replication and 192 message jobs.

| Task | Transform reported | Interaction reported |
| --- | --- | --- |
| `dev_01` | Positive curvature in x037 | Negative product of x032 and x057 |
| `dev_02` | Positive marginal association with x021 | Positive product of x040 and x069 |
| `dev_03` | Decreasing marginal trend in x046 | Quadratic expansion improved Lasso |

The pre-score [notebook and code audit](packets.csv) found 12 exact matches of form and feature set and four matches within bundled feature lists. Three other reports described product terms explicitly constructed in the receiving code. The fourth was included in a search over all products by Black-box on `dev_02`. Its notebook omitted the selected set.

**The last product was already active.** For this one uncertain case, the [post-run check](feature_check.json) isolated the coefficient of x040 × x069 from 10,000 previously saved predictions. The coefficient was +0.20091. The audit constructs a weight vector that returns one on that product and zero on the other 5,850 possible design columns, including the intercept. Maximum deviation was below 7 × 10⁻¹⁴. The full design reproduced predictions to within 7 × 10⁻¹³. This used neither outcome labels nor a new model execution. The original audit label in the CSV records the uncertainty before that check.

For the four method reports the Generalist had already documented the quadratic Lasso result. The other three recipients had different or absent supported method claims. All four came from the same sender on the same task. They cannot establish a separate causal effect of methodological advice.

The feature audit concerns overlap in the proposed terms. A message can still add precision, corroboration or a different interpretation. A marginal trend can also miss its underlying gate or saturation. None of the six reports identified a missing gating condition. Recipient roles are prompts on models sharing the same training set, so substantial overlap is plausible.

## How the comparison works

The [existing plan](../../../plans/2026-12-30/MODELING_v2.md) specified the three development tasks, frozen starting models, two draws per arm and receiver comparison. I used the full factorial option of [the team adapter](../../../../experiments/sharing_v2/native_bank.py) to answer the model and effort question in a single run. The [study record](study.json) carries the protocol, input fingerprints and later review notes. The original local `design.json` was written before dispatch. This was an internal development study.

1. Each task has 100 features, 1,500 training examples, 750 validation examples and 10,000 test examples with a known conditional mean. The five role prompts are Sparse linear, Transform, Interaction, Black-box and Generalist. All 15 starting agents used `gpt-6.3-astra` at medium effort.
2. Each role worked independently through a text-only operator. The agent wrote one training-only exploration and then a full Python model and notebook. The operator ran the exploration in isolation for up to 25 seconds and supplied the observed output or error. A second isolated process graded the submission with a 30-second runner limit. The brief allows up to three explorations. The operator fixed the actual budget at one for everyone. Compared with `dev_00`, the prompts encouraged shorter scripts and answers.
3. Each fresh receiver got its own role brief, saved model, notebook and validation score. The only difference within an arm comparison was a single anonymized report or silence. Training data and the public checkpoint were identical. The fork restores observed artifacts, with no access to hidden model state. The model and reasoning settings came from the CLI requests. No independent provider attestation of an immutable backend snapshot was available.
4. We crossed `gpt-6-luna` and `gpt-6.3-astra` with low and high effort. Each task contributed five silent and eight message conditions per setting and draw, yielding 104 continuation jobs per task. Order was shuffled within task and interleaved across tasks. Repetitions are fresh samples with no shared random seed. The operator never resubmitted a completed response.
5. Keep the new submission only if its validation MSE is strictly better than the checkpoint's. Score the chosen predictor against the test conditional mean. The same rule applies to both arms. Hidden answers stayed with the evaluator. Invalid submissions would have fallen back to the valid starting predictor. All submissions passed.
6. For each task, role, receiver setting and draw, subtract average message risk over eligible donors from that role’s silent risk. Average equally over draws, roles, settings and tasks. This estimates the effect of delivering **one uniformly selected eligible report**. The same silent job is reused when two donors are available. Each of the 120 silent jobs has total weight 1/120. This experiment does not measure joint broadcast, repeated communication, sender model variation or a full team's best final submission.

### Execution and resource checks

All 327 jobs returned valid predictions, with 654 completed turns. Ten exploration scripts failed, including two timeouts. Their agents saw the failures and still submitted valid predictors. Fifteen transient HTTP 429 notices caused the client to reconnect. Every recorded turn had one completed response. After the first continuation batch concurrency was reduced from 15 to 10. The task and scoring contracts stayed fixed.

| Receiver | Jobs | Median seconds per job | Retained prefix | Failed explorations | Reference units per job |
| --- | ---: | ---: | ---: | ---: | ---: |
| Luna low | 78 | 45.8 | 70 | 3 | 0.0757 |
| Luna high | 78 | 60.8 | 60 | 4 | 0.0843 |
| Astra low | 78 | 44.4 | 32 | 1 | 7.6523 |
| Astra high | 78 | 57.4 | 34 | 2 | 8.4559 |

From first dispatch to last result the run took 33 minutes 22 seconds. Total recorded worker time was 4.95 hours with parallel execution, including exploration and grading. Across all jobs the CLI recorded 9,958,738 input tokens, including 2,206,336 cached, and 770,730 output tokens. The resource comparison uses uncached input, cached input and output once each at the [OpenAI Standard rates](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) checked 30 December 2026. It includes the observed mixture of silent and message calls. Astra consumed roughly 100 times the token-weighted reference units per continuation here. Those units are for comparison only. Timing also includes contention and client reconnects.

**Additional spend observed was $0.** The worker used the included ChatGPT login, with no API key supplied. The balance was unchanged across 12 bounded launch checks and after collection. Weekly account usage moved from 4% to 7% across the session, which includes other account activity. The [redacted record](run_record.json) omits balances and account identifiers.

### Overlap and reproducibility

The [overlap audit](overlap.json) checked the [team repository](https://github.com/PrashanthBhaskara/AgentSharingPaper), seven team branches, three pull request heads, one personal branch, visible project activity and local runs. Remote heads matched on rechecks during and after collection. The earlier teammate experiments on `main_000` and `regime_v1_000` and our scripted work on these seeds used different tasks or protocols. The three existing unused input bundles were consumed once. Unpushed or otherwise inaccessible teammate work remains unknown.

There were 327 distinct job IDs and traces. All required assignment tuples occurred once. The planned repeated draws and shared controls are explicit in the tables. Identical source code can occur independently. The 327 responses contained 306 distinct model-file hashes. Seventeen Luna continuations reproduced the starting code verbatim. Only one of 156 repeat pairs returned identical source across its two draws. Results were retained regardless of duplication in output content.

## What to do next

The [original feasibility rule](../../../plans/2026-12-30/TEST_PLAN_v1.md) requires supported messages and room to improve above silent replay variation on at least three of four tasks. All four passed, including the earlier `dev_00`. All five initial risks on each new task exceeded even the largest setting-specific replay RMS on that task. This establishes headroom. It leaves the supply of *missing information* unresolved.

**Keep validation and change what gets sent before expanding the sample.** Test the first-supported policy against a policy that checks both the notebook and the active predictor, then prioritizes a missing condition or new evidence. Give the sender a separate training sample in a randomized arm to distinguish independent evidence from a reminder. Retain silent and matched repeated-claim controls. Predefine the extraction rule before inspecting outcomes. Any hidden term comparison belongs only to the evaluator.

Use untouched seeds from the [registered development bank](../../../plans/2026-12-30/NATIVE_BANK_v2.json) for a small, stratified calibration. Estimate the native task-level variance and frequency of genuinely new reports there. The 192 comparisons here do not provide 192 independent training labels. Keep later confirmatory tasks disjoint and defer fitting a routing rule until the design supplies real variation in novelty. No additional bank tasks were dispatched.

## Reproduction

From the repository root, the following read-only checks use the exported tables and two earlier reports. They make no provider requests.

```sh
python -B research/reports/2026-12-30/open_01_03_v3/summarize.py
python -B research/reports/2026-12-30/open_01_03_v3/diagnostics.py
```

Two deeper checks require the preserved local archives. They never execute submitted models.

```sh
python -B research/reports/2026-12-30/open_01_03_v3/verify.py
python -B research/reports/2026-12-30/open_01_03_v3/feature_audit.py
```

- [Independent score audit](verify.py) checks all nine archive inventories, assignment completeness, reconstructed prompts, usage and grader receipts. It recreates the data splits and independently evaluates every prediction, selection decision, native contrast and task-setting mean.
- [Aggregation](summarize.py) reproduces the comparisons and metrics. [Diagnostics](diagnostics.py) independently checks the weights, repeated outputs and task-based uncertainty. [Feature audit](feature_audit.py) verifies the one ambiguous product with a local numerical certificate. [Plot source](plot.py) takes a new output path.
- The original prepared archives are `runs/dhruv_v1/bridge-20261230-dev_0{1,2,3}-v2`. Derived archives are `runs/dhruv_v1/open-20261230-v3-dev_0{1,2,3}-{forks,report}`. Local worker scripts, prompts, events, training observations, grading outputs, errors and certificate are under `runs/dhruv_v2/open-20261230-v3/`. These raw directories remain local and Git-ignored. The exported CSVs omit prompt and environment logs.
