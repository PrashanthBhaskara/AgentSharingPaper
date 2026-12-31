# Expected gain from sending one finding

**Locked design · 31 December 2026 UTC · gain-20261231-v5**

[Reservation](RESERVED_v5.json) · [Bank](../2026-12-30/NATIVE_BANK_v2.json) · [Previous design](../2026-12-30/MODELING_v2.md) · [Previous study](../../reports/2026-12-30/novelty_v4/README.md) · [Protocol code](../../../experiments/sharing_v5/design.py)

## Decision and population

Should an agent deliver a particular candidate report to a generalist at the next handoff? For one task, let R(0) be the final predictor's test MSE against the conditional mean after a fresh continuation with no report. R(j) is the same loss after the candidate is delivered. The supervised target is signed gain G(j) = R(0) − R(j). A policy sending at cost c earns G(j) − c, otherwise zero. The primary utility uses c = 0. A positive prediction triggers delivery. A tie with zero means silence. The policy sees the report before deciding whether the receiver should see it. Scout acquisition is common and sunk.

Use every remaining seed from the 256-task regression bank once. Exclude the 64 previously reserved seeds by index, fingerprint and training hash. With seed 927531 allocate 12 of the 24 unused tasks in each of eight strata to calibration and the other 12 to a sealed test. In each stratum and split assign three tasks to each receiver setting, GPT-6 Luna or GPT-6.3 Astra at low or high effort. This yields 96 independent tasks per split, 24 per setting and six notebooks of each orientation per stratum. The receiver setting stays fixed across each task. All messages and model outputs for a task stay together. Three calibration folds each contain one task per stratum and setting. Prior observations inform design only.

## Information and counterfactuals

Four GPT-6 Luna low scouts see disjoint random panels of 25 columns each. The first quarter of training screens linear, centered square and tanh transforms. Each panel retains the four columns with the largest absolute correlations in their best form. The next quarter supplies replication correlations, independently of screening. Each scout chooses one of its four reports. Use the existing signed minimum absolute correlation, positive for sign agreement, to sort chosen reports. A malformed or timed-out scout defaults to the largest signed strength in its panel.

The bottom two chosen reports initialize a standardized ridge predictor with penalty 3. One of the top two is already in the receiver's notebook. The other is new. Evaluate the same checkpoint in five separate, shuffled, one-turn continuations. No branch sees another branch's results.

| Continuation | Incoming evidence |
| --- | --- |
| silent | No message |
| exact | The notebook entry byte for byte |
| rewrite | The same fields and samples reordered with identical numerical values |
| peer | The other highly ranked scout choice |
| alternate | The strongest absolute screening association among the unchosen entries from that peer's panel |

The alternate is a mechanical candidate from the scout's shortlist. Its replication can be weak, contradictory or strong. All four payloads have the same byte count. Reordering tests formatting robustness only. No general natural-language paraphrase or independent replication claim follows. We use one shared silent control per task. The primary estimand averages the four separate candidate decisions uniformly within each task. It describes a policy facing one candidate at a time. It does not estimate simultaneous broadcast. An additional descriptive decision allows sending at most one of the four. Compare the largest positive predicted gain with the highest signed replicated strength among new candidates, abstaining when no positive score exists.

The fifth agent writes an open-ended Python predictor using any columns on the remaining half of training. Isolated execution has a 30-second budget and no access to test targets. As in v4, accept a valid submission only when its noisy validation MSE on 750 rows is strictly below the starting model's. Otherwise retain the starting model, including on failures. Score the chosen predictor on 10,000 independent features against their conditional means. Include all failures and flag them. Also report noisy test loss and a sensitivity restricted to complete valid groups. One draw per continuation measures expected utility with decoding noise. This experiment addresses one-step selection at a shared checkpoint. It cannot compare full-history handoffs or domains.

## Model and safeguards

Use the [previously proposed](../2026-12-30/MODELING_v2.md) standardized ridge regression with penalty 10 on the sum of squared residuals, free intercept, no outcome-driven hyperparameter search. Inputs are restricted to report content and agreement with the existing notebook, base and notebook strengths, evidence sample size, transform, receiver and effort, with a small fixed set of interactions including novelty by evidence strength. Exclude task identity, hidden truth, generator difficulty parameters, arm names, scout rank, receiver output, test and validation responses. Fit preprocessing on calibration training rows only. Record three-fold out-of-fold performance as a diagnostic, refit once on all calibration cases and freeze weights, baseline thresholds and every test decision before releasing test receivers. Scout choices for both splits may be collected upfront. Test outcomes never enter fitting or threshold selection.

Primary comparator is exact deduplication. Report the following six paired contrasts as one family, using two-sided Holm correction at 0.05. A policy beats a comparator only when its mean gain difference is positive and the adjusted test rejects. The practical planning benchmark for mean reduction is 0.02 MSE. No equivalence follows from failure to reject.

| Comparator | Decision |
| --- | --- |
| Never | Always withhold |
| Always | Deliver each offered candidate |
| Exact | Withhold only if incoming bytes match known evidence |
| Statistical | Require the two estimates to agree in sign with minimum absolute correlation times square root of sample size at least 2 |
| Content | Withhold any known set of fields, ignoring order |
| Content plus threshold | Require new fields and signed strength times square root of sample size above a calibrated cutoff, using ≥ for finite cutoffs. Choose from all new, 0, 1, 1.5, 2, 2.5, 3, 4, 5, or never on calibration mean realized gain. Break ties toward the higher cutoff. |

Also compare prediction RMSE and mean error with zero and constant training mean. Report helpful, tied and harmful sends, send rate, and results at costs 0.005, 0.01 and 0.02 MSE per send. Reapply the learned gain threshold at each cost, keeping baseline decisions fixed for sensitivity. No dollar conversion. For a non-LLM diagnostic, give a deterministic ridge reader the common base and notebook, then one additional novel term. Compare the actual unseen scout pick with the highest signed strength from all available panel entries outside the known features. Use validation selection and report this separately from LLM outcomes.

## Inference and collection

Compute the paired difference in policy values inside task before aggregation. Weight each stratum equally, estimate variance as the sum of squared weights times within-stratum sample variance divided by stratum count, and use Welch–Satterthwaite t intervals. Report unadjusted 95% intervals, adjusted p-values, 10,000 whole-task stratified bootstrap draws and leave-one-task-out estimates. The 384 test decisions represent 96 task units with a shared control. Conditional inference concerns this fitted model and the eight-stratum mixture. Receiver subgroups and ranking are exploratory. No optional stopping on effects, no replacement seeds or confirmatory reuse.

Maximum 768 scout and 960 receiver jobs. Execute only with verified included ChatGPT access, no API credentials, no extra spending, no purchases or paid fallback. Check account, allowance and unchanged balance before each range of at most 48 jobs. Halt on missing checks, usage at 40% of the weekly window, a reset, changed balance or provider hold. Preserve every started job. One completed assignment per ID, no operator retries. Record any client reconnections. The [Codex plan guide](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) and [CLI reference](https://developers.openai.com/codex/cli/reference/) were checked 31 December 2026 UTC. Use Git-ignored local archives for raw records and publish auditable, reviewed measurements. This reservation exhausts the bank together with v4.
