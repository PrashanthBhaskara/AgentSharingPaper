# When did a peer report improve model selection?

**Development study · 30 December 2026 · 288 regression problems in 48 independent blocks**

Sharing reduced mean prediction error by **9.28%** across the four tested receiver settings. The measured gain depended on the receiver and its reasoning effort. Luna benefited mainly at high effort. Astra achieved the lowest observed error at low effort and performed similarly at high effort.

[Study lock](../../../plans/2026-12-30/TEST_PLAN_v2.md) · [Updated model and assumptions](../../../plans/2026-12-30/MODELING_v2.md) · [Methods and reproduction](../../../../experiments/sharing_v2/README.md) · [Machine-readable results](metrics.json)

## What we tested

A GPT-6 Luna sender at low effort recommended one of five regression terms for each problem, based on a training-only screen. The operator attached that term’s observed correlations. The same recommendation went to all four receiver settings. A receiver saw a local screen and chose one of the five terms to improve a fixed predictor. The paired control saw the identical menu and local evidence with the report withheld. The sender ran in both conditions and its output was frozen before receiver dispatch.

The numerical lab fit the chosen adjustment on 192 independent observations. A separate 128-row validation set determined whether to keep it. We scored predictions against the simulator’s known conditional mean on 4,096 unseen examples per task. Error means mean squared error. A positive gain is the no-report error minus the reported-condition error.

The main difference from the [five-agent pilot](../dev00_v1/README.md) is the action space. Here the agents select a term using a bounded evidence summary. In the original pilot agents wrote arbitrary Python predictors. The present result supports information delivery in a controlled model-selection problem. Generalization to free-form coding remains open. The two studies have separate estimates.

## Primary result

| Quantity | Result |
| --- | ---: |
| No report | 0.44025 |
| Report delivered | 0.39939 |
| Mean gain | **0.04086** |
| Paired 95% t interval, 47 df | **0.02507 to 0.05665** |
| Two-sided primary p-value | **0.00000420** |
| 10,000-draw block bootstrap interval | 0.02635 to 0.05704 |
| Blocks improved / worsened / unchanged | 37 / 10 / 1 |
| Best available choice after validation, no report → report | 52.65% → 58.59% |

The complete interval lies above the provisional mean gain of 0.02 chosen for planning. That threshold concerns error on this standardized synthetic task. It has no established monetary or real-world interpretation.

Every block contains six separate cases, one per template. All six decisions share a model invocation. We averaged independent repeats within each case and condition, formed paired contrasts and then averaged within block. **The analysis has 48 independent units.** The 1,152 paired case-by-setting records and 2,688 receiver decisions do not count as independent samples. Blocks share a fixed template distribution and a service environment. Inference assumes independent draws conditional on these conditions.

![Changes in prediction error by receiver and evidence type with paired block intervals](sharing_effects.png)

## How model and effort changed outcomes

| Receiver | Effort | No report | With report | Gain | Relative error reduction | 95% interval for gain |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GPT-6 Luna | Low | 0.46657 | 0.46983 | −0.00326 | −0.70% | −0.02935 to 0.02284 |
| GPT-6 Luna | High | 0.47927 | 0.41084 | +0.06843 | +14.28% | 0.04372 to 0.09314 |
| GPT-6.3 Astra | Low | 0.40734 | **0.35598** | +0.05136 | +12.61% | 0.03312 to 0.06961 |
| GPT-6.3 Astra | High | 0.40783 | 0.36093 | +0.04691 | +11.50% | 0.02604 to 0.06777 |

**Why the interaction matters.** Raising effort increased the measured sharing gain by 0.07168 on Luna. It changed Astra’s gain by −0.00446. The difference between those changes was −0.07614 in the registered Astra-minus-Luna direction, with Holm-adjusted p = 0.000177. Luna’s no-message performance was slightly worse at high effort, so the larger sharing gain is partly a consequence of its baseline. Astra low’s small observed advantage over Astra high does not establish that low effort is intrinsically superior.

**Absolute performance and benefit from advice answer different questions.** Astra’s error averaged 0.38302, versus 0.45663 for Luna. Yet the overall difference in sharing gains between the two receivers was inconclusive once pooled across effort. A more expensive model can make better choices without benefiting more from a message.

Agreement with the proposed term rose from 57.03% without the report to 69.14% with it. Luna low was the exception, falling from 57.47% to 53.82%. At high effort Luna went from 57.64% to 70.83%. Astra followed the recommendation in about 76% of messaged decisions at either effort. Agreement is behavioral evidence. Correctness comes from the independent numerical score.

## What the sender knew

| Peer evidence | Cases | No report | With report | Gain | Marginal 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| Independent population sample | 96 | 0.40755 | 0.34177 | +0.06578 | 0.03704 to 0.09452 |
| Same observations as the receiver | 96 | 0.47880 | 0.47302 | +0.00578 | −0.00937 to 0.02094 |
| Independent subgroup sample | 96 | 0.43441 | 0.38339 | +0.05102 | 0.02207 to 0.07996 |

A fresh population report improved error by 0.06000 more than repeating the existing evidence, adjusted p = 0.00148. **The new sample was also larger.** The sender saw 120 independent observations in the fresh and subgroup conditions, versus the receiver’s same 24 observations for repeated evidence. This compares an independent, larger evidence source against reusing the existing evidence. It cannot separate sample size from novelty. Subgroup examples were restricted to `x002 > 0`, and that fact was disclosed.

The result does not establish that redundant messages are always useless. The repeat interval includes both zero and a small benefit. The six cases in a block were exposed to their reports together. Interactions among decisions inside one prompt could affect the subgroup estimates.

## Prespecified statistical checks

The two-sided primary test is separate from this family of eight secondary block contrasts. Adjusted p-values use Holm’s method. Intervals are marginal 95% t intervals. Results near a threshold require independent replication.

| Secondary contrast | Estimate | 95% interval | Holm p |
| --- | ---: | --- | ---: |
| Astra advantage in average risk | +0.07361 | 0.04836 to 0.09886 | 0.00000345 |
| High-effort advantage in average risk | +0.01021 | −0.00067 to 0.02109 | 0.19562 |
| High-effort risk advantage, Astra minus Luna | −0.02586 | −0.04863 to −0.00309 | 0.10750 |
| Sharing gain, Astra minus Luna | +0.01655 | −0.00595 to 0.03905 | 0.29139 |
| Sharing gain, high minus low | +0.03361 | 0.01668 to 0.05055 | 0.00137 |
| Change in gain with effort, Astra minus Luna | −0.07614 | −0.10893 to −0.04336 | 0.000177 |
| Gain with fresh versus repeated evidence | +0.06000 | 0.02913 to 0.09087 | 0.00148 |
| Gain with fresh versus subgroup evidence | +0.01477 | −0.02258 to 0.05211 | 0.43030 |

### Stability

- Dropping any one block gave gains from 0.03673 to 0.04302. Using only the first draw gave 0.04068. Before validation selection the gain was 0.03994. Against noisy test labels it was 0.04076.
- Eight blocks received a second independent draw under both conditions. Silent decisions changed in 19 of 192 comparisons, versus 28 of 192 with messages. Root mean squared changes in case error were 0.12754 and 0.17156 respectively. These pairs share contexts and this is a descriptive check.
- [Additional exploratory checks](exploratory.json) were added after the primary analysis. Omitting one template at a time gave gains from 0.03447 to 0.04521. A two-sided sign test across the 47 non-tied blocks gave p = 0.0000985. The sign test concerns how often block gains are positive, a different target from mean gain.

## Can we predict when to send?

The ridge estimator used only features available at the handoff boundary, including evidence strength, overlap, disagreement, receiver and effort. The first 32 blocks trained the model. The remaining 16 tested it. On the 384 held-out case-by-setting comparisons, gain RMSE was 0.20152 against 0.20642 for a constant predictor. Held-out R² was **0.047**. Most individual variation remains unexplained.

| Held-out policy | Fraction sent | Mean gain over silence | Difference from always sending |
| --- | ---: | ---: | ---: |
| Never | 0% | 0 | −0.04104 |
| Always or constant positive estimate | 100% | 0.04104 | 0 |
| Fresh population evidence only | 33.3% | 0.01580 | −0.02524 |
| Ridge, item by item | 71.4% | 0.04224 | +0.00120 |
| Ridge, whole block | 87.5% | 0.04621 | +0.00517 |

The item-level rule’s difference from always sending had a marginal interval of −0.00994 to 0.01234. It combines actions from calls with different information and assumes no spillover between items. The whole-block decision uses the branches actually observed. Its exploratory difference was 0.00517 with a marginal interval of 0.00030 to 0.01004. With 16 held-out blocks, several policy comparisons and a gain below the practical planning threshold, this is a candidate for replication. The withholding fractions do not translate directly into token savings since the experimental calls were batched.

**A simple baseline matters.** Choosing the largest absolute average local correlation gave error 0.40830. Always taking the sender’s choice gave 0.39842. Following the sender only for fresh population reports and using the local maximum otherwise gave 0.37721. That last mechanical rule beat the pooled shared receiver average of 0.39939, although both shared Astra settings had lower observed error. This exploratory baseline selects a regression term directly. The policy table above instead decides whether to expose a language model to advice. Keep both comparisons in the next study.

## Effort, resource use and billing

All runs used the included ChatGPT Pro subscription through the bundled Codex CLI. The account-wide weekly meter moved from 2% to 4%. The displayed purchased-credit balance stayed unchanged at the launch checks and after collection. **No additional spend was observed.** This is account-meter evidence. No itemized billing statement was inspected.

| Receiver | Effort | Mean reasoning tokens per six cases | Mean seconds per call | Standard rate units per case |
| --- | --- | ---: | ---: | ---: |
| GPT-6 Luna | Low | 35 | 3.8 | 0.00200 |
| GPT-6 Luna | High | 902 | 19.5 | 0.00435 |
| GPT-6.3 Astra | Low | 34 | 9.0 | 0.40857 |
| GPT-6.3 Astra | High | 437 | 16.8 | 0.48495 |

The [OpenAI Standard rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) lists Luna at 2.5, 0.25 and 12.5 credits per million uncached input, cached input and output tokens, respectively. Astra’s corresponding weights are 200, 10 and 1,000. The table applies those weights to measured receiver usage across both arms, excluding the common sender. Luna high used about one ninety-fourth of Astra low’s weighted units per case here. Model overhead, cache reuse and batching affect this ratio. These are relative resource weights. The account did not deduct those estimated units from the purchased balance.

The sender was always Luna low. Its 48 calls contributed 1.06123 weighted units. Including all senders and receivers, usage was 6,224,820 input tokens including 2,206,720 cached, and 180,459 output tokens including 159,451 reasoning tokens. The end-to-end collection window was 1,195 seconds. Concurrent work, 41 automatic rate-limit reconnections and reduced concurrency late in the run make wall times unsuitable as isolated model-speed estimates.

## What to test next

1. **Separate novelty from amount of evidence.** Cross 24 versus 120 sender observations with nested versus independent samples. Include a 24-row independent sample against the current exact-copy arm. Keep the local sample size fixed. Randomize arm delivery at the actual decision unit.
2. **Repeat the receiver interaction with a second sender.** Preserve the exact packet for all receivers. Compare current and alternative sender quality on the same cases and keep the deterministic term-selection baseline.
3. **Test free-form work separately.** The 15 role requests for dev_01–dev_03 are prepared. The [256 new open-ended tasks](../../../plans/2026-12-30/NATIVE_BANK_v2.json) have known conditional means and verified fingerprints. No live agent submissions were made for those tasks here.
4. **Size a fresh study for its actual question.** Observed block SD was 0.05439. A new controlled study targeting a 0.02 gain at 80% power and two-sided 5% needs about 61 independent blocks under the paired t assumption, or 133 with 50% higher SD. At the current mix those are 366 or 798 new cases. Detecting a 0.02 model-by-effort difference in sharing gains is harder. At a conservative 0.05/8 threshold the corresponding estimate is 412 blocks, or 921 with inflated dispersion. These sizes cannot be transplanted to native coding jobs.

The [power grid](power.csv) includes alternative targets. With 48 blocks, the t calculation gives 70.4% power for 0.02 using this dispersion. A 5,000-draw centered resampling diagnostic gave 74.7% and a simulated null rejection rate of 6.16% at nominal 5%. That discrepancy suggests checking calibration on new data. The paired t interval and the paired bootstrap agree on the main direction here.

## Reproducibility and boundaries

The [execution record](execution.json) shows 496 completed model turns, no malformed returns, no duplicated completions and no unexpected tool events. These were 48 donor calls plus 448 receiver calls. Each of the four receiver settings had 112 calls, including scheduled replays. The [decision ledger](decisions.csv) and [case registry](case_registry.json) reproduce the [score rows](receiver_scores.csv), [paired data](paired.csv) and [block estimates](block_estimates.csv) without inference. The numerical design and client source hashes were checked against the [frozen files](freeze.json). An independent SVD regression implementation verified all decisions and the statistical contrasts.

The working branch was `Dhruv_tests` at `6aa86df`. No new overlapping work appeared on the seven team branches, one personal branch or three visible PR heads. Unpublished work on other machines remains unobservable. The [modeling notes](../../../plans/2026-12-30/MODELING_v2.md) explain the local Brain access limitation and give the statistical sources. The primary design was recorded locally before collection. This is an internally controlled development study without external preregistration or independent domain replication.
