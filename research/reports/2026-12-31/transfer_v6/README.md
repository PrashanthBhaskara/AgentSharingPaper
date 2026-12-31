# Can an uncertainty-aware router outperform always sharing?

**Held-out classification experiment · 31 December 2026 UTC · 288 tasks · 2,304 agent decisions**

**We could not establish superiority over either benchmark.** On 168 held-out tasks the router sent 319 of 336 reports. Compared with always sharing, it reduced mean Brier loss by 0.000012, or 0.009% relative. The one-sided p-value was 0.455. Against the previous statistical rule, the observed reduction was 0.002148, or 1.54% relative. That second result is descriptive under the fixed testing order.

The clearest finding was about what the receiver did with information. Of the 17 reports the router withheld, **16 already received zero weight when the receiver saw both**. For this benchmark, sending everything and letting the receiver decide remains a strong default. The new model suppressed 5.06% of reports, and the data give little evidence that the change improved prediction quality.

[Precommitted design](../../../plans/2026-12-31/transfer_v6/PROTOCOL_v6.md) · [Public task bank](../../../plans/2026-12-31/transfer_v6/BANK_v6.json) · [Run the router](../../../../experiments/sharing_v6/README.md) · [Fitted model](fit/model.json) · [Forecasts locked before testing](fit/decisions.csv)

![Task outcomes and paired uncertainty for the two planned comparisons](primary.png)

## What counts as a win?

For a comparator $b$, the paired effect is $D_b=L(b)-L(\mathrm{router})$. Here $L$ is the Brier score, the mean squared difference between the probability forecast and the observed binary class. Lower loss is better. A positive difference favors the router. Each task receives equal weight.

The primary null hypothesis was $H_0:E[D_{\rm always}]\leq 0$, including equality, against $H_1:E[D_{\rm always}]>0$. This directional formulation requires improvement. We also report two-sided p-values for differences in either direction. The fixed sequence permits a second confirmatory test against the previous rule only if the first rejects at 5%. Both tests were specified before dispatch. There was no change of cutoff, endpoint or population after seeing the results.

| Comparison | Mean gain | One-sided 95% lower bound | Two-sided 95% interval | One-sided p | Two-sided p | Sequence-adjusted p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Always share | +0.000012 | −0.000171 | −0.000208 to +0.000232 | 0.4553 | 0.9105 | 0.4553 |
| Prior statistical rule | +0.002148 | −0.000237 | −0.000725 to +0.005021 | 0.0683 | 0.1366 | 0.4553 |

Neither comparison met the prespecified criterion. The interval against always sharing is far below the planning target of a 0.005 reduction at its upper endpoint. The interval against the earlier rule extends slightly above 0.005. A failed superiority test does not prove equivalence.

## A new bank with real labels

Each task asks a team to distinguish one class from one competing class using measured features. A shifted peer sees the same positive class but a different negative class. For example, a team distinguishing one handwritten digit from another can receive evidence about how that digit differs from a third digit. The peer's report can be accurate for its own population and still transfer poorly. Both the router and the receiving agent can see whether the sample is shifted. No labels were fabricated or flipped.

| Partition | UCI source | Tasks | Class pairs | Distinct source rows |
| --- | --- | ---: | ---: | ---: |
| Calibration | [Dry Bean](https://doi.org/10.24432/C50S4B) | 60 | 15 | 4,080 |
| Calibration | [Statlog Landsat Satellite](https://doi.org/10.24432/C55887) | 60 | 15 | 4,080 |
| Held out | [Pen-Based Recognition of Handwritten Digits](https://doi.org/10.24432/C5MG6K) | 84 | 21 | 5,712 |
| Held out | [Covertype](https://doi.org/10.24432/C50K5N) | 84 | 21 | 5,712 |

The [registry](../../../plans/2026-12-31/transfer_v6/RESERVED_v6.json) assigns all 19,584 rows once. Each episode uses 16 local training examples, 16 for each peer and 20 hidden evaluation examples. We removed repeated feature vectors before drawing rows. Each target pair appears in four distinct tasks covering both peers matched, either peer shifted alone and both shifted. Both test corpora were excluded from fitting. We use custom balanced samples and pool the original files within each corpus. The published [data attribution and sampling record](../../../plans/2026-12-31/transfer_v6/PROTOCOL_v6.md#data-attribution) describes the CC BY 4.0 adaptations, the feature restrictions and the rare bean class excluded for insufficient rows.

## Five roles and four measured outcomes

Two local scouts independently selected a threshold classifier for a notebook. Two peer scouts each proposed one additional classifier. The local panels have two options each. A matched external panel includes one earlier record and two independent options. A shifted panel has three original options. Each classifier fits a threshold and smoothed probabilities on eight examples, then measures replication on eight separate examples. A specialist saw both sets of statistics and chose a report. The generalist also saw unlabeled agreement counts on the local inputs. All scouts used GPT-6 Luna at low effort.

The fifth agent, a generalist, assigned mixture weights to available classifiers and a neutral probability of 0.5. We ran fresh continuations with neither report, each report individually, and both reports together. All four branches shared the same two notebook records and evaluation rows. Both reports together constitute the full-sharing baseline. We graded the weighted probabilities against real labels. A policy chooses one of the four measured outcomes. This lets the comparison reflect interaction between messages without assuming their isolated effects add up. The average absolute departure from additivity was 0.013834 Brier units, which also includes stochastic variation between calls.

### How the model handles uncertainty

We fitted a ridge regression to 360 paired gain labels from 120 calibration tasks, one label for each alternative to sending both. The model used evidence strength and stability, duplication, shifts in the negative population, agreement, class balance in predicted votes, retained and omitted classifiers, and receiver settings. The router never receives evaluation labels, corpus or task identifiers, or the generalist's downstream weights.

For each alternative, the router subtracts one standard deviation from its estimated gain. The standard deviation comes from 512 bootstrap refits, resampling whole class pairs within each calibration corpus. The router withholds evidence only when an adjusted estimate is positive. Otherwise it sends both reports. This is a penalty for instability of the fitted model. It does not measure all uncertainty from a new domain or stochastic decoding.

The [earlier best rule](../../2026-12-31/gain_v5/README.md) suppresses duplicate evidence and requires agreement in correlation signs and a minimum absolute correlation of $1/\sqrt{n}$. Here $n=8$ observations per evidence sample. The cutoff stays at 1 on the scaled statistic. We also tested a separate retuned rule that selected 0.5 on the full calibration partition. The matched rule adds a requirement that the peer observed the target negative class. These additional comparisons and the ablation of the uncertainty penalty are descriptive.

## Results for all policies

Calibration scores use predictions for entire class pairs left out during three-fold training. Test scores use the fixed model trained on both calibration sources. All test policies select outcomes from the same 672 continuations. Counts of reports describe what each policy would deliver. All four scout roles were executed for every task.

| Policy | Calibration Brier | Test Brier | Test accuracy | Reports sent out of 336 |
| --- | ---: | ---: | ---: | ---: |
| Uncertainty-aware router | 0.093892 | 0.137625 | 81.280% | 319 |
| Always share both | 0.093823 | 0.137637 | 81.250% | 336 |
| Prior statistical rule | 0.094074 | 0.139773 | 81.190% | 190 |
| Same model without uncertainty penalty | 0.096871 | 0.138164 | 81.042% | 279 |
| Never share | 0.104627 | 0.158058 | 76.994% | 0 |
| Suppress duplicate records | 0.093899 | 0.138303 | 81.071% | 291 |
| Statistical rule with retuned cutoff | 0.093899 | 0.139491 | 80.952% | 240 |
| Prior rule plus population match | 0.097101 | 0.143274 | 80.179% | 79 |

The small accuracy change versus broadcast amounted to one additional correct classification across 3,360 held-out rows. The prior statistical rule sent 129 fewer reports than the uncertainty-aware router. A policy should be evaluated against the cost of sending and processing a report as well as its prediction quality. This study tested quality as the primary endpoint and gives no monetary value to a suppressed report.

Removing the uncertainty penalty changed 37 actions and reduced the report count from 319 to 279. With the penalty, loss improved by 0.000540 relative to that ablation, with an interval of −0.001221 to +0.002300. These data do not establish that the penalty itself helped. Compared with never sharing, the router reduced Brier loss by 0.020434, while full sharing reduced it by 0.020422. Both policies benefited from access to the peer reports on average.

[All policy and shift comparisons](policy.png) · [Task scores](analysis/test_tasks.csv) · [All three alternative forecasts per task](analysis/test_gains.csv) · [Calibration statistics](analysis/calibration_summary.json) · [Test statistics](analysis/test_summary.json)

## Why the main comparison was so close

| Evidence offered | Available | Prior rule sent | Mean-only model sent | Uncertainty-aware model sent |
| --- | ---: | ---: | ---: | ---: |
| Already known | 45 | 0 | 23 | 40 |
| New and population matched | 123 | 79 | 112 | 123 |
| New with population shift | 168 | 111 | 144 | 156 |

The router sent both reports on 151 tasks and one report on the remaining 17. It never suppressed both. Of the 17 changed decisions, three helped, three hurt and eleven tied on Brier loss. On the 17 chosen alternatives the model forecast an average gain of 0.008313. Realized gain averaged only 0.000120. Across all 504 alternatives its forecast RMSE was 0.03855 against 0.04553 for a zero forecast. Forecasting average effects reasonably well did not translate into reliable choices at the point of action.

With both reports delivered, the generalist assigned zero weight to 207 of 336 reports and ignored both on 70 tasks. It assigned positive weight to only one of the 17 reports the router would omit. That report received one sixth of the total weight. A zero explicit weight can still affect the distribution of other weights. The two continuations can also differ due to decoding noise. The [changed cases](analysis/changed.csv) show why direct uptake deserves separate measurement in the next study.

### Sensitivity to sparse results

The planned inference averages the four tasks in each class pair, then gives each test corpus half the weight. There are 21 pairs per corpus. We combine within-corpus variances and use Welch–Satterthwaite degrees of freedom. A 10,000-draw stratified bootstrap gave a 95% interval of −0.000196 to +0.000214 versus always sharing. Omitting one pair at a time gave estimates between −0.000054 and +0.000089. Omitting a target class could also reverse the sign.

Only 13 of 42 pairs had a changed routing decision, and only five had a nonzero mean score difference. This sparsity limits the reliability of large-sample approximations. A supplemental sign-flip check enumerated all 32 sign configurations of the five nonzero pair differences. It gave a one-sided reference probability of 0.46875 under independent sign symmetry. This additional assumption is stronger than the mean null. The sign check, class omissions and receiver-weight diagnostics were added during collection and do not replace the planned tests.

[Class omissions](analysis/leave_class_out.csv) · [Receiver behavior](analysis/sparse.json) · [Disagreements and interactions](analysis/sensitivity.json)

## Transfer across datasets and receiver settings

Positive gains below favor the uncertainty-aware policy. Each receiver row covers different tasks, one per class pair. The setting comparisons are exploratory. Price was not varied independently of the model.

| Subset | Tasks | Router loss | Gain vs always | Gain vs prior rule | Reports sent |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pen Digits | 84 | 0.126034 | −0.000049 | +0.000918 | 158 |
| Covertype | 84 | 0.149216 | +0.000074 | +0.003378 | 161 |
| GPT-6 Luna low | 42 | 0.142976 | +0.000168 | +0.008197 | 79 |
| GPT-6 Luna high | 42 | 0.140601 | −0.000329 | −0.001443 | 80 |
| GPT-6.3 Astra low | 42 | 0.133588 | +0.000246 | +0.001155 | 80 |
| GPT-6.3 Astra high | 42 | 0.133334 | −0.000036 | +0.000683 | 80 |

## What to test next

Keep always sharing as the primary control. On this bank the receiver often screened reports itself. A more useful next model would estimate whether a report will change the receiver's actions, then estimate the value of that change. Train those stages on separate folds to avoid exploiting post-delivery information. Include repeated full-sharing continuations to measure normal weight variation, and test a fixed communication budget where a poor report can displace a useful one. Reserve a fresh domain and keep the current test labels outside any new confirmation. This study cannot establish a general effect on software work, writing or longer agent interactions.

## Verification and resources

The [reservation](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/52f150b9b904bb07194418460001a2f74ce8f229) preceded all scouting. The [estimator and tests](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/39707c9403386cbed19e9530df5f0d3fbe9929b4) were on GitHub before calibration receivers ran. We [sealed the model](fit/seal.json) at 05:00:35 UTC and [pushed all decisions](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/09cc9e3610e7a20c70bb2874908f1f336e1f2056) before the first held-out continuation at 05:01:07 UTC. The [reproduction guide](../../../../experiments/sharing_v6/README.md) describes public verification and regeneration from the original datasets. Run the supplemental check with `python -B -m experiments.sharing_v6.sparse verify`.

All 1,152 scout and 1,152 receiver assignments were valid. The 2,304 distinct jobs each have one completed model turn, with 215 automatic client reconnections following rate-limit responses and zero operator resubmissions. Data collection lasted 58 minutes 52 seconds, with 4.12 aggregate worker hours. Recorded usage was 27,780,343 input tokens including 17,300,864 cached, and 185,680 output tokens including 130,900 reasoning tokens. The [run record](run_record.json) covers all 48 allowance checks before batches and additional verification snapshots. Weekly account use rose from 14% to 17%. The credit balance stayed unchanged. **Observed extra spending was $0.**

Visible branch and pull request heads were checked before, during and after execution. Other visible heads were unchanged. Unpushed work cannot be checked. The new task names and fingerprints do not overlap earlier reservations. The original UCI downloads, local sessions and logs remain preserved in the ignored run archive. Public releases contain the [scout choices](test/scouts.csv), [generalist weights](test/receivers.csv), [derived answer keys](test/answers.json), [menus](menus.json) and verification code.

Inference is conditional on the selected corpora, class pairs, evidence generator and model service. Classes are reused across pairs, and observations can share writers or geographic structure. These dependencies may reduce precision. One draw per message combination gives a noisy estimate of its expected performance. The evidence covers small, controlled classification handoffs with two candidate messages.
