# Predicting when agents will use a report and whether it helps

**Held-out experiment · 31 December 2026 UTC · 168 tasks · 84 class pairs**

[Protocol](../../../plans/2026-12-31/competition_v7/PROTOCOL_v7.md) · [Model and replay guide](../../../../experiments/sharing_v7/README.md) · [Locked decisions](fit/decisions.csv) · [Task outcomes](analysis/test_tasks.csv) · [Run record](run_record.json)

## Result

**The two-stage router sent 65.1% fewer reports than always sharing. The experiment did not establish lower error than either main baseline.** Mean Brier loss fell from 0.153856 to 0.152214, a reduction of 0.001642. The 95% interval spans a loss increase of 0.002465 and a reduction of 0.005749. We did not reject the first null (one-sided p = 0.2143). The previous statistical rule also had higher average loss than the router. The fixed testing order leaves that comparison descriptive.

The most informative result came from repeating always sharing. With the same prompt and classifier menu, the receiver changed its deployed classifier in 13 of 168 cases. Replacing the original always-share decision with its repeat in both policies changed the estimated gain from +0.001642 to −0.000412. Averaging the two baselines gave +0.000615. That sensitivity weakens the case for adopting a more complex router.

There is a large difference between receiving some help and identifying the best subset. Deploying the local classifier alone scored 0.181480. Always sharing improved on that by 0.027625. Selecting reports added only a small and uncertain difference. A simple filter that sent the single best peer on a labeled target probe when it beat the local classifier had the lowest observed loss, 0.151816, using 89 reports. Its difference from the learned model was also uncertain.

![Paired Brier comparisons for all eleven policies and changes in deployed classifier](held_out_v7.png)

## What we tested

The [previous experiment](../transfer_v6/README.md) showed that a receiver could ignore reports a router proposed to suppress. This study makes the downstream action observable. Four scouts each select a classifier from a panel of three. The local scout commits classifier A. The three peers compete for a shared channel. The fifth agent can keep A or deploy one visible alternative. Choosing an exact copy of A counts as staying local. A switch measures a changed deployment, without any claim about hidden reasoning.

- **New data.** We generated 264 balanced binary tasks from 24,288 disjoint source records. Optical Digits and ISOLET supplied 96 calibration tasks. Letter Recognition and Fashion-MNIST each supplied 84 held-out tasks. Each class pair supplies two episodes with fresh rows. The [bank](../../../plans/2026-12-31/competition_v7/BANK_v7.json), [registry](../../../plans/2026-12-31/competition_v7/RESERVED_v7.json) and [source list](../../../../experiments/sharing_v7/sources.py) fix the measurements, row assignments, original file hashes and answer commitments.
- **Competing evidence.** Among 792 offers across the two splits, 89 were exact copies of the local choice, 307 were other target-population records and 396 used a different negative population. Eight labeled target examples gave a shared pre-delivery probe. Each receiver choice was scored on 20 different examples. No test label was shown to a scout, receiver or router.
- **Limited context.** Each task allowed 48 or 96 ASCII bytes for all peer evidence combined. With three peers, compressed reports used 42 or 90 bytes in total. Smaller subsets could include additional details. The common instructions and local record were protected. We constrained the evidence channel and the number of classifiers deployed. We did not shrink the provider context window.
- **Paired evaluation.** We ran every nonempty peer subset once from the same menu, plus an expanded 144-byte all-report condition. No sharing deploys A by construction. Every held-out task also had one independently scheduled repeat of the standard all-report prompt. The primary comparison always uses the originally designated call. When two policies chose the same subset, both received that subset's recorded outcome. All comparisons use the same task weights and include all 168 cases.

The scouts requested `gpt-6-luna` at low effort. We balanced `gpt-6-luna` and `gpt-6.3-astra` receivers at low and high effort within each split and budget. These are requested model identifiers. Private provider revisions are unknown.

## What the model learned

For every subset, a conditional logit estimates the probability of adopting each offered classifier over A. A ridge regression trained on actual switches estimates the Brier reduction if that peer is used. For each peer multiply the two predictions and sum over the subset. Send the subset with the highest expected gain, including the empty set at zero. The features use probe evidence, discovery and replication quality, overlap, population shift and the competition between reports. The first stage also uses receiver settings and report detail. The [complete implementation](../../../../experiments/sharing_v7/router.py) and [fitted parameters](fit/model.json) make the rule executable.

We fitted the choice model using 672 calibration decisions and the gain regression using 282 switches. We evaluated the calibration forecasts with four folds grouped by class pair. The held-out predictions and controls were frozen before the first test receiver ran. The original rule required new content and a same-sign replication strength of at least one. The retuned version selected 1.5 from eight cutoffs using calibration alone.

| Diagnostic | Grouped calibration | Held-out |
| --- | ---: | ---: |
| Constrained nonempty subset decisions | 672 | 1,176 |
| Actual switches | 282 | 447 |
| Mean forecast switch probability | 44.30% | 40.62% |
| Observed switch rate | 41.96% | 38.01% |
| Switch probability Brier loss | 0.05938 | 0.06471 |
| Conditional gain RMSE on switches | 0.07191 | 0.07532 |
| Two-stage gain RMSE across subsets | 0.04639 | 0.04711 |
| Direct regression gain RMSE | 0.04830 | 0.05088 |
| Always predict zero gain RMSE | 0.05328 | 0.06375 |

The training switch frequency used as a constant forecast scored 0.23719 on held-out switch Brier loss. Predicting zero conditional gain scored 0.10340 RMSE on actual switches. Both stages captured useful information. Yet picking the maximum forecast across subsets produced an optimistic estimate of the improvement over always sharing. The model predicted +0.006379 for its selected policy and achieved +0.001642. The direct regression had worse forecast RMSE while its deployed policy achieved nearly identical loss. These diagnostics use dependent decisions within tasks and serve as prediction checks.

## Planned comparisons

All gains equal comparator loss minus router loss, in Brier units. A positive value favors routing. The null is a mean gain at or below zero. The protocol gives the first one-sided test 5% and allows the second only after the first rejects. The adjusted p-value is the running maximum in that order.

| Comparator | Mean gain | Two-sided 95% interval | 95% lower bound | One-sided p | Adjusted p | Two-sided p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Always share | +0.001642 | [-0.002465, +0.005749] | -0.001792 | 0.2143 | 0.2143 | 0.4286 |
| Prior statistical rule | +0.002650 | [-0.001569, +0.006869] | -0.000878 | 0.1075 | 0.2143 | 0.2150 |

For inference, average each pair's two tasks first, weight each fixed test corpus equally and use a Welch–Satterthwaite t interval across the 42 pairs per corpus. Resampling whole pairs within corpus 10,000 times gave intervals of [−0.002213, +0.005746] against always sharing and [−0.001228, +0.006902] against the prior rule. Leaving one pair out at a time produced gains of +0.000638 to +0.002279 against always sharing. The observed gain is below the 0.005 planning target. The interval still allows that size of benefit as well as harm. There was no prespecified equivalence or noninferiority margin.

## Policy comparison

Loss is the primary metric. Accuracy is the fraction of correct binary decisions at the 0.5 cutoff. Reports and bytes refer to the traffic each policy would have delivered on these 168 tasks. Switches count deployments of a distinct peer classifier. All policies had access to the same upstream evidence before deciding what to deliver. The protocol specified both main comparisons and all additional controls before collection.

| Policy | Mean Brier ↓ | Accuracy ↑ | Reports | Peer bytes | Switches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two-stage model | 0.152214 | 80.86% | 176 | 4,837 | 73 |
| Always share | 0.153856 | 80.42% | 504 | 11,088 | 92 |
| Prior statistical rule | 0.154863 | 80.15% | 300 | 8,661 | 82 |
| Retuned cutoff | 0.156479 | 79.79% | 210 | 6,645 | 66 |
| Never share | 0.181480 | 74.52% | 0 | 0 | 0 |
| Remove duplicates | 0.153526 | 80.51% | 446 | 10,826 | 91 |
| Best peer on target probe | 0.151816 | 81.07% | 89 | 3,369 | 74 |
| Prior rule plus population match | 0.164823 | 77.92% | 122 | 4,134 | 49 |
| Direct regression | 0.152188 | 80.77% | 297 | 7,940 | 87 |
| Assume adoption | 0.151817 | 80.89% | 94 | 3,538 | 72 |
| Uncertainty penalty | 0.153592 | 80.51% | 312 | 7,330 | 81 |

The router sent nothing on 74 tasks, one report on 38, two on 30 and all three on 26. The resulting 56.4% reduction in peer bytes versus always sharing was smaller than the reduction in report count. In 12 tasks the smaller subset actually used more bytes by including additional evidence. The communication totals exclude the protected local record, scouting, scoring the common probe and receiver overhead. The full experiment measured every subset. Deployment savings cannot be converted directly into model spend.

The probe-only rule and the ablation assuming certain adoption both came within 0.0004 Brier of the router and used fewer reports. The router's estimated difference versus the probe-only rule was −0.000398, with a marginal 95% interval of [−0.003228, +0.002432]. Direct regression, the uncertainty penalty and these two alternatives were descriptive controls. Selecting the best of eleven observed scores would require a fresh confirmation sample.

## Which choices mattered?

The router changed the set of reports on 142 tasks. Only 24 deployments differed from always sharing. The router scored better on 10 tasks, worse on 13 and tied on 145, including one changed classifier with equal loss. Larger wins outweighed more frequent losses. [All 168 changes](analysis/changes.csv) record the selected mask, deployed classifier, expected advantage, realized advantage and baseline repeat.

| Router decision relative to always sharing | Tasks | Better | Worse | Contribution to overall mean gain |
| --- | ---: | ---: | ---: | ---: |
| Same classifier | 144 | 0 | 0 | 0 |
| Kept A instead of a peer | 20 | 10 | 9 | +0.002514 |
| Used a peer instead of A | 1 | 0 | 1 | −0.000595 |
| Changed from one peer to another | 3 | 0 | 3 | −0.000277 |

Two cases show why the repeated comparison matters. These are the largest positive and negative differences, chosen after evaluation to illustrate the range.

- In `contest_letters_029`, the shifted D report looked strong on both replication and the common probe. Always sharing selected D and scored 0.227778. Sending B and C left A in place at 0.061111. The identical all-report repeat also kept A. The entire apparent win disappeared on that repeat.
- In `contest_fashion_046`, A and C had identical probe predictions and both reported 0.111 replication loss after display rounding. The router sent C and a copy of A. The receiver picked C at 0.161111, while both always-sharing calls kept A at 0.061111. A short probe can fail to distinguish different classifiers.

### Robustness to identical prompts and additional detail

| All-report outcome used | Router gain | Marginal 95% interval |
| --- | ---: | ---: |
| Original, primary | +0.001642 | [−0.002465, +0.005749] |
| Repeat substituted for both policies | −0.000412 | [−0.003821, +0.002998] |
| Average of both calls for both policies | +0.000615 | [−0.002691, +0.003921] |

Both policies receive the same replacement whenever the router also selects all three. The repeated baseline alone scored 0.152000. On the 155 tasks where both all-report calls agreed, the router's observed gain was −0.001379. That subgroup conditions on outcomes and cannot identify a causal effect. The expanded all-report diagnostic scored 0.154456 and changed 14 deployments relative to the original capped baseline. The 13 changes on identical prompts show why a single comparison cannot separate stochastic variation from message sensitivity.

## Where the averages differ

These are exploratory point estimates. Rows overlap, settings are allocated across distinct tasks, and each model-effort cell has 42 test episodes. There is no confirmatory budget, effort or model interaction test.

| Condition | Tasks | Gain over always sharing | Gain over prior rule |
| --- | ---: | ---: | ---: |
| 48 bytes | 84 | +0.000735 | +0.002804 |
| 96 bytes | 84 | +0.002549 | +0.002496 |
| Printed letters | 84 | +0.001038 | +0.000497 |
| Fashion images | 84 | +0.002246 | +0.004803 |
| GPT-6 Luna, low | 42 | +0.008507 | +0.007331 |
| GPT-6 Luna, high | 42 | -0.001585 | +0.002077 |
| GPT-6.3 Astra, low | 42 | +0.000866 | +0.001598 |
| GPT-6.3 Astra, high | 42 | -0.001220 | -0.000407 |
| No shifted peers | 22 | -0.009337 | -0.006979 |
| One shifted peer | 62 | +0.002367 | +0.003357 |
| Two shifted peers | 62 | +0.003184 | +0.003067 |
| Three shifted peers | 22 | +0.006231 | +0.009109 |

The point estimates favor routing most for Luna at low effort and when peers use different negative populations. They favor always sharing when all peers are matched and in both high-effort cells. A new experiment should cross the same menus with all receiver settings, repeat both routed and full-sharing decisions symmetrically, and vary report width independently of the number sent. Keep the simple target-probe filter as a serious baseline. Evaluate the value of buying those eight labels separately. If communication savings are the primary goal, define an acceptable loss margin and power a new noninferiority test prospectively.

## Provenance and limitations

The [reservation](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/4401847dc20bf5fe0d5d1430b7d9bd66955142c4), [model code](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/2bb7eae1bc897c08cfe8a4cfde5981aa8decb956), [scout menus](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/272cf6957c3f634eb3227b736c917be88462fca1) and [calibration fit and test decisions](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/a5f43e10c9aa63746c16adb882773d6a56f1802b) were committed in that order. The [seal](fit/seal.json) was created at 06:21:30 UTC. The first held-out receiver started at 06:22:00 UTC. The visible team branches and pull requests matched the pre-run audit apart from our own pushes. We cannot inspect unpublished teammate work. Task identifiers and fingerprints were checked against earlier local reservations. We also verified source row disjointness within this bank.

All 1,056 scout and 2,280 receiver assignments completed with valid choices. The 3,336 assignment IDs correspond to 3,168 unique prompts and 168 planned identical repeats. There were 443 client reconnection events after rate limits, all on Astra jobs. We recorded one completed turn per assignment, zero operator resubmissions and zero scoring fallbacks. The different service conditions complicate comparisons between models. The [run record](run_record.json) contains the timeline, tool versions, usage checks, totals and cost boundaries. Collection took about 92 minutes from first start to last completion. The CLI reported 39,798,823 input tokens including 25,786,880 cached, plus 238,186 output tokens including 184,636 reasoning tokens.

We used the included ChatGPT Pro allowance through the local Codex CLI with no API key or paid fallback. Across 70 batches the account's rounded weekly usage moved from 17% to 22%. The observed credit balance stayed unchanged, with **$0 additional spend observed**. These are account-level observations. Concurrent usage, internal service retries and invoice reconciliation are outside this audit. The run archive and source files remain in the ignored local directory `runs/dhruv_v7/competition-20261231-v7/`.

These are constrained agent choices over classifier summaries. They do not establish an effect on coding, writing, open-ended reasoning or cross-vendor handoffs. The two held-out datasets are fixed and classes recur across contrasts. Pair clustering may miss shared-class dependence. The probe requires labeled data. The no-sharing arm is a committed local answer. The budget controls peer evidence and selection changes both content and detail. Treat the public test split as consumed.

[Calibration outcomes](calibration/receivers.csv) · [Held-out outcomes](test/receivers.csv) · [Answer keys](test/answers.json) · [Prediction diagnostics](analysis/test_gains.csv) · [All statistics](analysis/test_summary.json) · [Decision changes](analysis/mechanisms.json) · [Data attribution](../../../plans/2026-12-31/competition_v7/PROTOCOL_v7.md#data-sources)
