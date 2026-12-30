# Does a new finding help more than a reminder?

**Yes, on this task bank.** A previously unseen report reduced mean prediction error by **8.96% versus an exact reminder** and **7.47% versus silence**. It beat a reminder on 59 of the 64 tasks. The advantage held on average at both effort levels of both receiver models.

**Reminders were less reliable.** Repeating the existing notebook entry increased average error by 1.64% versus silence. Most of that difference came from one receiver setting. The result is weaker than the evidence for sending new information.

**30 December 2026 · Development study · 64 independent task seeds · Five roles per task · 1,792 model calls · $0 additional spend observed**

[Locked plan](../../../plans/2026-12-30/NOVELTY_PLAN_v4.md) · [Task-level results](task_effects.csv) · [Matched results](matched.csv) · [Metrics](metrics.json) · [Execution record](run_record.json) · [Reproduction guide](../../../../experiments/sharing_v4/README.md)

![Forest plot comparing new, repeated and silent delivery. New reports reduced error relative to repeats for all four receiver settings.](policy_gains.png)

## How we isolated novelty

The [earlier five-agent screen](../open_01_03_v3/README.md) found that every reported feature was already present in the recipient’s notebook or code. The new design gives a recipient two possible notebooks. **Exactly the same report serves as a new finding in one and as a reminder in the other.** This controls for differences in message quality across conditions.

For example, on `wide_185` one scout found a positive linear association for x060, with screening and replication correlations of 0.351 and 0.301. Another found a saturating relationship for x087, with correlations of 0.291 and 0.304. The starting model used two different terms, x083 and x073.

| Available in the notebook | No additional sharing | Exact reminder | New information |
| --- | --- | --- | --- |
| A, the x060 result | No message | A, same values and rows | B, the x087 result |
| B, the x087 result | No message | B, same values and rows | A, the x060 result |

All six branches start from identical model terms and fit on the same rows. We compared arms **within** each notebook, then averaged over the two notebooks. The two reports have the same byte length. Each appears equally often in both delivery policies. We did not tell the receiver which experimental condition it was in. It could recognize an exact repetition. A reminder provided no independent confirmation.

Novelty here means previously unavailable evidence. The incoming feature is absent from the existing entry and the active predictor. The observations underlying the correlation cannot be accessed by the recipient’s fitting code. All agents can independently rediscover the feature from their own training rows. We can verify the observable information boundary but cannot inspect a model’s prior beliefs.

## Main comparisons

Mean squared error against the known conditional mean on 10,000 unseen rows was **0.74702 with new evidence**, **0.82050 with a reminder** and **0.80730 with silence**. The common starting predictor averaged 0.94008. Lower error is better. Positive gain is the comparator’s error minus the first policy’s error. Percentages divide the average gain by the comparator’s average error.

| First policy vs. comparator | Gain | 95% interval for gain | Relative error reduction | Tasks better / worse | Holm-adjusted p |
| --- | ---: | ---: | ---: | ---: | ---: |
| **New vs. repeat** | **+0.07348** | **0.06296 to 0.08401** | **8.96%** | **59 / 5** | 6.29 × 10⁻¹⁸ |
| New vs. silence | +0.06028 | 0.04943 to 0.07112 | 7.47% | 58 / 6 | 6.26 × 10⁻¹⁴ |
| Repeat vs. silence | −0.01320 | −0.02568 to −0.00073 | −1.64% | 26 / 38 | 0.0388 |

The primary contrast was new versus repeated delivery. We applied Holm’s adjustment to the three planned two-sided tests. Intervals are marginal. Both new-information intervals are above the provisional 0.02 absolute risk benchmark. The average reminder penalty is smaller than that benchmark.

**The analysis counts 64 independent task seeds.** Each task contributes eight matched triples, one per recipient setting and notebook orientation. We averaged those eight differences first. This prevents correlated model calls on the same task from inflating the sample size. Tasks are independent draws conditional on the generator and a sufficiently stable model service. Our uncertainty estimates do not account for changing the generator, provider or problem domain.

### How stable was the result?

- Across the eight combinations of training size, noise and conditional signal, average new-versus-repeat gain ranged from +0.04641 to +0.11036. All eight were positive. Removing one task at a time gave +0.07186 to +0.07523. Removing one receiver setting at a time gave +0.07046 to +0.07552.
- The 10,000-resample stratified bootstrap intervals were 0.06379 to 0.08292 for new versus repeat, 0.05042 to 0.07019 for new versus silence, and −0.02431 to −0.00213 for repeat versus silence.
- New versus repeat gained +0.06565 with the stronger report already known and +0.08132 with the other report known. Averaging the two protects against choosing the favorable ordering.
- Scoring submissions before the validation choice gave +0.07636 for new versus repeat. Using noisy test targets after validation gave +0.07340. The direction survives both changes.
- On `wide_020`, both reports were directionally correct, yet sending new evidence increased error by 0.03671 versus a reminder. A true association can still lead to a worse model.
- The exact two-sided sign test for repeat versus silence gave p = 0.169. This post hoc test asks about the frequency of wins, while the planned paired test also uses their size. Excluding Astra high reduced the mean penalty from 0.01320 to 0.00366. Treat this as limited evidence against automatic repetition. [Additional checks](posthoc.json)

## Receiver and effort

| Receiver | Effort | Silence | Repeat | New | New vs. repeat gain | 95% interval | New vs. silence gain |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6 Luna | Low | 0.85107 | 0.85438 | 0.78024 | +0.07414 | 0.06033 to 0.08796 | +0.07084 |
| GPT-6 Luna | High | 0.84996 | 0.85158 | 0.76903 | +0.08254 | 0.07505 to 0.09004 | +0.08093 |
| GPT-6.3 Astra | Low | 0.82295 | 0.82902 | 0.75914 | +0.06988 | 0.05333 to 0.08643 | +0.06382 |
| GPT-6.3 Astra | High | 0.70521 | 0.74704 | **0.67968** | +0.06737 | 0.03563 to 0.09910 | +0.02553 |

Astra high had the lowest error across all three policies. Luna high gained the most from new information relative to a reminder. On Astra high, the new-versus-silence interval was −0.00333 to +0.05440. Part of the difference between new and repeated evidence on that setting came from worse results with repeats.

Raising effort changed the new-versus-repeat gain by +0.00840 for Luna and −0.00251 for Astra. The difference between those changes was −0.01092 with a 95% interval of −0.04827 to +0.02644. This study does not establish a model-by-effort interaction. All setting and subgroup analyses are exploratory.

## What the agents learned from the messages

Of 128 selected findings, **125 matched a true marginal association and its direction**. The answer key supported both reports on 61 tasks. On those tasks, new versus repeat gained +0.07506 and new versus silence gained +0.06145. One association failed the support check on each of three other tasks. We kept those tasks. The sample is too small to draw conclusions about false messages.

The support check gives credit for a correct signed marginal association even when a gate changes its magnitude. It does not certify recovery of a nonlinear equation, a gate, or a causal interpretation of the predictor. The reports concern relationships in simulated data.

The [exploratory feature analysis](response_to_features.json) measured the change in the relationship between predictions and the reported feature. On unseen inputs we standardized the proposed term, oriented it by its reported sign and computed its average product with the predictions. Relative to silence, delivering a new finding increased this quantity for the unseen term by **0.24076** (95% interval 0.22602 to 0.25551). Repeating a known finding changed it for the known term by **−0.00014** (−0.00655 to 0.00627). These shifts are consistent with recipients using newly supplied features. They cannot establish an internal reasoning process.

### A simpler reader also benefited

After seeing the main results we compared a [deterministic ridge reader](ridge_reference.csv) using the same fitting rows, evidence and validation rule. It includes every distinct reported term once. It has no language model at the receiving step. Its error was 0.85783 with silence or a reminder and 0.77267 with a new finding. It improved on all 64 tasks, gaining 0.08516 on average. The LLM receivers achieved lower absolute error on average but a smaller incremental gain.

That finding narrows the claim. A new measured feature can be valuable even to a simple procedure. This experiment identifies the value of information delivery under a controlled shortage of evidence. It does not demonstrate that LLM reasoning is necessary to extract the benefit or that a learned message router would outperform a simple filter.

## Experimental details

**Sampling.** We selected eight of the 32 registered seeds in each of eight strata. Training size was 600 or 1,500 rows, noise variance was 3/7 or 1, and gated terms supplied 25% or 65% of the population signal. We published the [task reservation](../../../plans/2026-12-30/RESERVED_v4.json) on the team branch during scouting, before receiver dispatch. The other 192 seeds remain untested in this study.

**Scouts.** Four GPT-6 Luna low agents each covered a random, disjoint group of 25 columns. The operator screened linear, centered quadratic and tanh transforms on the first quarter of training rows. It showed each scout four candidate columns, correlations and a replication measurement on the second quarter. Each scout chose one relationship. We ranked the four choices by the smaller absolute correlation, penalizing opposite signs. The two strongest became reports A and B. The other two entered the ridge starting predictor. All 128 paired findings had the same sign across the two samples. Selection favors strong clues and helps explain the high support rate.

**Receivers.** The fifth role was a generalist. For each notebook, setting and policy, a fresh session wrote an open-ended Python predictor in one turn. The program could use all 100 columns on the reserved fitting half of 300 or 750 examples. The runner allowed 30 seconds and exposed no held-out labels. A valid submission replaced the checkpoint only when it achieved strictly lower MSE on 750 validation rows. We measured the resulting predictor against the conditional mean on 10,000 test rows. The analysis includes invalid submissions under the original fallback rule. Each cell has one stochastic draw. The two notebook orientations change the information set and are not repeated samples of the same prompt.

**Inference.** The estimand weights the eight strata equally. We combined within-stratum sample variances of task differences with squared stratum weights and used Welch–Satterthwaite degrees of freedom. Each bootstrap draw resampled whole tasks within each stratum. No finite-population correction was applied because the target is fresh seeds from the generator. The [study plan](../../../plans/2026-12-30/NOVELTY_PLAN_v4.md) was locked locally before dispatch. The [feature diagnostic](../../../plans/2026-12-30/FEATURE_RESPONSE_v4.md) was written during collection before scoring. The deterministic reader, sign tests and omitted-setting checks were added after the primary results.

**Scope.** This is a development experiment on one regression generator with synthetic Gaussian covariates, a shared donor model, exact duplicate messages and a single handoff. It does not test paraphrases, independent confirmation, sender adaptation or multi-round broadcast. The [earlier open-ended study](../open_01_03_v3/README.md) had different recipients, evidence, training access and an interactive exploration step. Its 0.48% gain cannot serve as the control for this design.

## Execution, costs and overlap

All 256 scout calls and 1,536 receiver calls completed. Each setting had 384 receiver calls, 128 per policy. Five submissions failed the program checks, all from Luna low. Three had syntax errors, one had inconsistent array sizes and one referred to an undefined name. Three were in the new arm, one in repeat and one in silence. They were retained in the analysis. Validation or fallback kept 8 starting models under new delivery, 30 under repeat and 30 under silence.

There were 179 automatic client reconnections after rate-limit responses. Each job had exactly one completed model turn. The logs contained 1,792 unique assignment IDs and no operator resubmission of a completed job. The 1,531 valid submissions had 1,530 distinct source hashes. Independent solutions can coincide. All outcomes were retained.

| Receiver | Effort | Median seconds per job | Reference units per job |
| --- | --- | ---: | ---: |
| GPT-6 Luna | Low | 7.6 | 0.0125 |
| GPT-6 Luna | High | 14.7 | 0.0177 |
| GPT-6.3 Astra | Low | 9.5 | 2.1264 |
| GPT-6.3 Astra | High | 22.1 | 2.6677 |

The run took about 57 minutes from first dispatch to last result. Workers recorded 6.86 hours in aggregate including concurrent execution and grading. Counts include 21,503,823 input tokens (11,534,336 cached) and 766,755 output tokens. The table applies [OpenAI’s Standard rates](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) as of 30 December 2026 to recorded uncached input, cached input and output once each. These are resource comparisons. The actual login used included ChatGPT Pro usage without API keys. The account balance was unchanged before, during and after the run. Account-wide weekly usage rose from 7% to 12%. **Observed incremental spend was $0.**

We checked Git history, previous local runs and [team GitHub](https://github.com/PrashanthBhaskara/AgentSharingPaper) activity before reserving tasks. Seven team branch heads, three pull request heads and a personal branch were checked live. The only matching novelty discussion referenced an evaluation rubric. No matching wide-task runs were visible. The other heads stayed unchanged during and after the study. Private or unpushed work remains unobservable. See the [redacted run record](run_record.json) for timestamps and the 38 batch checks.

## Decision for the next study

**Use exact deduplication as the baseline.** Test whether a router can improve on it when reports are paraphrased, independently replicated, weaker, partially stale or contradictory. Keep the evidence packet identical while varying what the receiver already knows. Include a deterministic reader and a comparison against simple correlation ranking without a model-based scout. The present evidence is strongest for informative disclosures with high replication support. A disputed or truly independent confirmation should not be suppressed just because it concerns a known feature.

Reserve untouched tasks for confirmation. Keep the 64 seeds here out of fitting and testing any claim presented as a new confirmation. Include a different problem family before making a broader claim about collaborative work.

[Reproduce the tables and tests](../../../../experiments/sharing_v4/README.md) · [Scout choices](scouts.csv) · [Packets](packets.csv) · [All submissions and scores](continuations.csv) · [Block error sums](squared_errors.json) · [Study hashes](lock.json)

The public checks use the recorded measurements and deterministic seeds. An additional local verification re-reads all original prediction arrays and receipts. Raw prompts, generated programs and per-row predictions remain preserved in the Git-ignored run archive. The extra ridge baseline, sign tests and resource calculations can be verified with `python -B -m experiments.sharing_v4.posthoc`.
