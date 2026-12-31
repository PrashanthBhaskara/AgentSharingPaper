# When should an agent send a finding?

**Held-out study · 31 December 2026 UTC · 96 calibration tasks and 96 test tasks**

The learned router reduced mean squared error by **1.85% versus silence** while sending half of the available reports. Only the comparison with silence survived the planned correction for six tests. Its 0.56% advantage over exact deduplication, the primary comparison, was inconclusive. A simpler rule had the lowest observed error. It sent 155 of 384 offers, compared with 192 for the router and 384 for always sharing.

**For this benchmark, start with the simpler rule.** First check whether the recipient has the same evidence, even if the fields are in a different order. For a new finding, require the screening and replication correlations to agree in sign and the smaller absolute correlation to reach $1/\sqrt{n}$, with $n$ observations in each evidence sample. Calibration selected this cutoff. The simple rule is a useful default given its low message volume and performance on both splits. Its advantage over the learned model remains uncertain. The cutoff needs validation on fresh data before use in another setting.

[Run the router](../../../../experiments/sharing_v5/README.md) · [Frozen model](fit/model.json) · [Decisions made before testing](fit/decisions.csv) · [Study plan](../../../plans/2026-12-31/GAIN_PLAN_v5.md) · [Previous study](../../2026-12-30/novelty_v4/README.md)

![Estimated policy gains and paired intervals on 96 held-out tasks](policy.png)

## What we measured

Each task has four scouts and one generalist. The scouts choose findings from disjoint feature panels using training data only. The generalist starts with two active model terms and one notebook entry. Five fresh continuations write Python predictors from that checkpoint. One receives no report. Each of the others receives exactly one of four equally long reports. The four offers are alternative choices at a single handoff. Simultaneous delivery and multi-round exchange are outside this experiment.

A continuation can use any of 100 columns on a fresh fitting sample of 300 or 750 rows. Its submission replaces the starting predictor only when it reduces validation MSE on 750 separate observations. The primary score is MSE against the known conditional mean on 10,000 held-out inputs. Lower is better. For offer $j$ on task $i$, the measured gain is $G_{ij}=R_i(0)-R_i(j)$, where $R_i(0)$ is the silent continuation's score and $R_i(j)$ is the corresponding delivery score. Both branches include a fresh attempt.

The learned router estimates the conditional expectation of this gain using 17 pre-delivery features. It standardizes features on the calibration training rows, fits ridge regression with penalty 10 and a free intercept, and sends when predicted gain exceeds the cost in MSE units. The main analysis uses zero cost. The features describe the notebook, the base model, replication strength, evidence overlap, sample size, transform, model and effort. Task identity, arm, latent difficulty, ground truth and receiver responses are excluded. The [inference code](../../../../experiments/sharing_v5/router.py) checks a six-field input schema.

For each policy we select the measured outcome of its chosen action for each offer. The policies reuse the same stochastic branches, giving paired comparisons without rerunning any job for a new rule. Each task gets the mean of four decisions with one shared control. **The test has 96 independent task seeds**, with 384 correlated offers. The target distribution weights the eight design strata equally and contains 50% duplicate offers by design.

## Policy performance

The calibration column uses three-fold predictions made with each task's entire fold excluded. The test column uses the fixed calibration fit. Helpful, harmful and tied counts refer to delivered test offers relative to their silent continuation. These counts include decoding variation.

| Policy | Calibration MSE | Test MSE | Reduction from silence | Sent | Helpful | Harmful | Tied |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Never share | 0.77380 | 0.78998 | 0.00% | 0 | 0 | 0 | 0 |
| Always share | 0.76717 | 0.78566 | 0.55% | 384 | 210 | 154 | 20 |
| Exact deduplication | 0.75972 | 0.77975 | 1.29% | 288 | 168 | 107 | 13 |
| Statistical cutoff alone | 0.76641 | 0.78416 | 0.74% | 320 | 184 | 124 | 12 |
| Content deduplication | 0.75532 | 0.77335 | 2.10% | 192 | 132 | 54 | 6 |
| Content + calibrated cutoff | 0.75229 | 0.77174 | 2.31% | 155 | 120 | 34 | 1 |
| Learned gain model | 0.76266 | 0.77537 | 1.85% | 192 | 129 | 57 | 6 |

Exact deduplication compares bytes. Content deduplication matches the feature, transform, both correlations and sample size while ignoring field order. The statistical baseline requires sign agreement and $\sqrt{n}\min(|r_1|,|r_2|)\geq 2$, regardless of overlap. The combined baseline first checks content and then uses a cutoff selected from ten options, including sending all new reports and sending none. Two calibration fits selected 1 and one selected 1.5. The full calibration set selected 1. The [model file](fit/model.json) records every cutoff considered and its calibration value.

### Did the learned model beat the baselines?

Positive values below indicate lower MSE under the learned router. Intervals are marginal 95% intervals. Holm adjustment covers the six prespecified comparisons. The learned model beat silence on 69 tasks, lost on 24 and tied on three. Its mean gain of 0.01460 falls below the planning target of 0.02 MSE. The interval includes that target.

| Comparator | MSE reduction | 95% interval | Raw p | Holm p | Different actions out of 384 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Never share | +0.01460 | +0.00416 to +0.02505 | 0.0068 | 0.0407 | 192 |
| Always share | +0.01029 | −0.00144 to +0.02201 | 0.0845 | 0.4225 | 192 |
| Exact deduplication | +0.00438 | −0.00290 to +0.01166 | 0.2336 | 0.4672 | 120 |
| Statistical cutoff alone | +0.00879 | −0.00219 to +0.01977 | 0.1145 | 0.4225 | 164 |
| Content deduplication | −0.00202 | −0.00624 to +0.00219 | 0.3399 | 0.4672 | 72 |
| Content + calibrated cutoff | −0.00363 | −0.00793 to +0.00066 | 0.0955 | 0.4225 | 55 |

For the primary exact comparison, the stratified bootstrap interval was −0.00230 to +0.01143. Leaving out any one task gave estimates between +0.00304 and +0.00559. Compared with silence, the bootstrap interval was +0.00452 to +0.02425. Using noisy test targets gave +0.00428 versus exact deduplication and +0.01463 versus silence. All test programs were valid, so restricting to complete task groups changes nothing.

After seeing the primary results we also checked [all 21 policy pairs](analysis/exploratory_pairs.json). This broader, exploratory family gives a Holm p-value of 0.0215 for the combined rule versus silence and 0.1289 for the learned router versus silence. The combined rule's 2.31% reduction from silence corresponds to 0.01824 MSE, with a marginal interval of 0.00765 to 0.02882. Its lead over always sharing has adjusted p = 0.3321 in this larger family. These exploratory comparisons help assess sensitivity to the choice of comparison family.

## What changed the decision?

The following table measures delivery versus silence for every candidate of each kind, including ones the router withheld. The alternate is the strongest screening association among three unchosen candidates from the same panel as the new scout choice. The reordered copy repeats every measurement on the same rows. This is a format change, with no new evidence.

| Report offered | Offers | Router sends | MSE if delivered | Mean gain | Marginal 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact copy | 96 | 12 | 0.81361 | −0.02363 | −0.05017 to +0.00290 |
| Reordered copy | 96 | 24 | 0.81559 | −0.02561 | −0.04779 to −0.00342 |
| New scout choice | 96 | 91 | 0.74121 | +0.04876 | +0.02460 to +0.07293 |
| New alternative | 96 | 65 | 0.77223 | +0.01775 | −0.00698 to +0.04247 |

The [combined rule](analysis/test_threshold.csv) accepted 155 new findings. They reduced MSE by 0.04518 on average when delivered. Delivery of the 37 new findings it rejected raised MSE by 0.01670 on average. Across all 192 copies, delivery raised MSE by 0.02462 on average. Those are conditional group averages. Some copies helped and some strong findings hurt.

The router disagreed with this rule on 55 offers from 34 tasks. It sent 36 copies and 10 weak alternatives that the rule withheld. It skipped five scout choices and four alternatives that the rule accepted. The five missed scout choices alone cost the router 0.00152 MSE when averaged across all 384 decisions. The total gap was 0.00363 MSE. The [accounting by report type](analysis/test_disagreements.csv) is descriptive and sensitive to individual draws.

### How accurate were the gain forecasts?

Held-out root mean squared prediction error was 0.11766 for ridge, 0.12273 for the constant calibration mean, and 0.12278 for zero. In calibration the corresponding out-of-fold errors were 0.12315, 0.12380 and 0.11923. The learned model predicted a mean benefit of 0.00851 on test versus an observed 0.00432. A forecast is a noisy estimate of the value of a message. The largest forecasts were particularly optimistic.

| Predicted gain | Offers | Mean prediction | Realized mean gain |
| --- | ---: | ---: | ---: |
| At most 0 | 192 | −0.03053 | −0.02057 |
| Above 0 through 0.02 | 51 | +0.00944 | −0.02217 |
| Above 0.02 through 0.05 | 61 | +0.03566 | +0.02226 |
| Above 0.05 through 0.10 | 63 | +0.07082 | +0.07474 |
| Above 0.10 | 17 | +0.11818 | +0.03951 |

The 51 marginally positive predictions lost 0.02217 MSE on average. That observation suggests testing a margin for uncertainty on a fresh bank. We left the primary zero threshold unchanged.

### How costly is a message?

Each cost below is a hypothetical penalty in MSE units per send. Net value subtracts the penalty from realized benefit. The learned model raises its decision threshold with cost. The baselines keep their initial decisions. Scout acquisition is common to all branches.

| Penalty | Router sends | Router net value | Combined rule | Always share |
| ---: | ---: | ---: | ---: | ---: |
| 0.0 | 192 | +0.01460 | +0.01824 | +0.00432 |
| 0.005 | 176 | +0.01244 | +0.01622 | −0.00068 |
| 0.01 | 163 | +0.00977 | +0.01420 | −0.00568 |
| 0.02 | 141 | +0.01020 | +0.01016 | −0.01568 |

### What if only one finding can be sent?

When all four offers were available together, choosing the largest positive predicted gain sent the scout choice on 80 tasks and the alternate on 13, with silence on three. Selecting the new finding with the largest positive signed replication strength agreed on 84 of 96 tasks. The router's gain was 0.04735 versus silence and simple ranking gained 0.04960. Their difference was −0.00226 with a marginal interval of −0.01230 to +0.00779. This separate decision has a richer menu than the primary one-offer result.

A deterministic ridge reader provided a second diagnostic. With the same two base terms and notebook entry it scored 0.84598. Offering the previously unseen scout choice and using validation selection reduced MSE to 0.75818. Offering the strongest remaining association across all 16 screening candidates achieved 0.75659. The two methods selected the same finding on 71 tasks. This comparison shares a scout-defined starting state. It does not measure the savings from eliminating all scouting.

## Receiver settings

Each row covers 24 different held-out tasks, balanced across strata. Assignment is between tasks. These are exploratory estimates with wide intervals, especially for Astra. They do not isolate an effect of price.

| Receiver | Effort | Sends out of 96 | Silent MSE | Router MSE | Gain vs silence | Marginal 95% interval | Median seconds per continuation |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| gpt-6-luna | low | 74 | 0.83155 | 0.80716 | +0.02438 | +0.00122 to +0.04755 | 7.6 |
| gpt-6-luna | high | 45 | 0.84040 | 0.81545 | +0.02495 | +0.01549 to +0.03441 | 15.1 |
| gpt-6.3-astra | low | 36 | 0.79642 | 0.78217 | +0.01425 | −0.01424 to +0.04274 | 9.4 |
| gpt-6.3-astra | high | 37 | 0.69154 | 0.69671 | −0.00517 | −0.03222 to +0.02188 | 22.5 |

## Evidence and reproducibility

### Split

The [reservation](../../../plans/2026-12-31/RESERVED_v5.json) contains all 192 [bank](../../../plans/2026-12-30/NATIVE_BANK_v2.json) tasks left after the [64 earlier tasks](../../../plans/2026-12-30/RESERVED_v4.json). All 256 task names, fingerprints and training hashes are unique. The earlier study informed the design only. Each split has 12 tasks in each combination of training size, noise and conditional signal share.

### Time order

[Design](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/7528f5c2f7efe63bbc6dc929a3cd7bdba773a1d2) and [estimator](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/74a33838545307c3efa25aa17fd9d5fb3b442500) preceded receiver collection. All 768 scouts were run before calibration. The [seal](fit/seal.json) was created at 01:03:59 UTC and [the forecasts were pushed](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/0f0df0fe978b2b8f9110f3a1487c878582ab9ff0) before the first held-out receiver started at 01:04:34 UTC. Neither test losses nor observed gains were available to the routing function. The disagreement breakdown was added during test collection. The full pairwise sensitivity analysis was added after scoring.

### Inference

We use paired task differences, equally weighted stratum means, within-stratum variances and Welch–Satterthwaite degrees of freedom. Each of 10,000 stratified bootstrap draws resamples whole tasks. A leave-one-out check preserves stratum weights. Inference is conditional on this fitted policy, generator and model service. The service can vary over time. Each continuation uses one fresh decoding draw. The branches share the checkpoint and fitting data, with independent sessions.

### Run integrity

The [run record](run_record.json) covers 1,728 unique assignments with one completed turn each. All 768 scouts succeeded. One of 480 calibration continuations failed with a syntax error in a silent Luna low submission. It kept the starting predictor as planned. All 480 held-out continuations passed the program checks. Validation or fallback retained the starting model 14 times during calibration and 19 times on test. There were 109 automatic rate-limit reconnections and zero operator resubmissions. All 959 valid programs had distinct source hashes.

### Resources

Collection took 49 minutes 13 seconds, with 4.77 aggregate worker hours. The logs contain 20,627,910 input tokens including 13,857,920 cached, and 495,522 output tokens including 239,522 reasoning tokens. All 36 batches were gated on included ChatGPT usage. Account-wide weekly usage went from 12% to 14%, with unchanged credit balance and no API-key jobs or purchases. **Observed incremental spend was $0.**

### Overlap and preservation

The [branch audit](../../../imports/2026-12-30/verify_branch_coverage.py) checked seven team branches, three PR heads and one personal branch before, during and after collection. Other visible heads were unchanged. Private, unpushed work cannot be checked. Raw sessions, generated programs and predictions remain under the ignored local archive. Public exports contain evidence fields, decisions, hashes, resource counts and additive loss summaries.

### Scope

These tasks come from one synthetic regression generator. A structured reorder is a narrow test of duplication. We have no independent confirmation messages, natural-language paraphrases, software projects or cross-provider handoffs here. Copies and new discoveries can concern different features in this study. Use the counterbalanced v4 experiment for the same-packet novelty question. The entire bank is now used. A new validation study needs independent tasks and should include genuine independent confirmations and a new domain.

[Calibration data](calibration/continuations.csv) · [Test data](test/continuations.csv) · [Per-offer measurements](analysis/test_offers.csv) · [Task scores](analysis/test_tasks.csv) · [Test statistics](analysis/test_summary.json) · [Calibration statistics](analysis/calibration_summary.json) · [Error sums](test/squared_errors.json)

The [reproduction guide](../../../../experiments/sharing_v5/README.md) covers the main checks. For the supplemental tables run `python -B -m experiments.sharing_v5.breakdown verify` and `python -B -m experiments.sharing_v5.all_pairs verify` from the repository root.
