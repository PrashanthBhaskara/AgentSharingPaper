# Does uncertainty-aware routing beat sending every report?

**Prospective test · 31 December 2026 UTC · transfer-20261231-v6**

[Assignments](RESERVED_v6.json) · [Bank](BANK_v6.json) · [Implementation](../../../../experiments/sharing_v6/) · [Earlier rule](../../../reports/2026-12-31/gain_v5/README.md)

## Success criterion

This controlled decision experiment asks whether a five-agent team can improve downstream classification by choosing which of two reports to send. Minimize mean Brier loss on fresh target examples. For a comparator $b$, define $D_b = L(b)-L(\mathrm{router})$ using the same checkpoint. Positive values favor routing. The primary superiority test is $H_0:E[D_{\rm all}]\leq 0$ against $H_1:E[D_{\rm all}]>0$. Equality lies on the null boundary. A difference in the harmful direction cannot count as success.

Use a one-sided 5% fixed sequence. Test against always sharing first. Only upon rejection, test superiority over the frozen v5 content and replication rule at 5%. To claim both wins, both one-sided tests must pass. Report both estimates and p-values, the running maximum of p-values in testing order, a one-sided 95% lower bound and ordinary two-sided 95% intervals. Distinguish superiority from the practical planning goal, an absolute gain of 0.005 Brier units. Include two-sided p-values to address a difference in either direction. A null result is compatible with inadequate precision. No extra data or threshold search after seeing the test result.

## New classification bank

Each episode detects one real class against a competing class. There are 120 calibration tasks on Dry Bean and Landsat and 168 test tasks on Pen Digits and Covertype. Both test datasets, their class contrasts and all outcomes of test receivers stay outside estimation. The 72 unordered target class pairs each form one cluster with four episodes. Every pair uses the same orientation within its cluster. Each cluster contains the four peer population combinations and each of GPT-6 Luna and GPT-6.3 Astra at low and high effort once. The setting-to-combination mapping rotates. The two local and two peer scouts all use Luna low. The fifth role is the generalist.

Each task draws 16 balanced target training observations for the two local scouts, 16 for each external scout and 20 separate balanced evaluation observations. All 19,584 selected source rows are distinct. Eliminate every repeated feature vector before sampling. Use all 15 unordered pairs on the six largest bean classes, all 15 Landsat pairs, 21 randomly drawn feasible digit pairs and all 21 forest pairs. Allocation uses seed 636301, class counts and feasibility only. The first ten continuous cartographic fields are used for forest. We pool official data partitions within a corpus, then draw disjoint rows for this study. These results are specific to the new split.

Each peer either studies the identical binary population or observes a different competing negative class with the same positive class. Cross the two conditions fully. No labels are flipped. The competing class change is disclosed. The induced mix gives equal frequency to matched and shifted individual peer samples. The design targets this mix and these fixed datasets. Half of the peer samples being shifted is an experimental assumption, not an estimated production frequency.

Each local scout chooses from two randomly assigned single-feature classifiers. Each peer chooses from three. A matched peer includes one record sampled from its corresponding local panel in addition to two own records, so it can select a true repeat. A shifted peer has three own records. The first eight rows set a threshold halfway between positive and negative feature means and Laplace-smoothed probabilities in each leaf. Another eight rows give a replication score. Each report contains sample identity, population match, record ID, both Brier scores and both correlations between forecast and label. Zero-variance forecasts receive correlation zero. For the generalist and the router we append positive and agreement counts computed without labels on the local feature vectors. No hidden outcome is used in the prompts.

## Actions and outcome

Run all four receiver choices in fresh shuffled continuations, with both local records always present. The two mask positions refer to peers C and D. 00 means neither, 10 or 01 means one, and 11 means both together. The generalist assigns integer weights from zero through ten to visible classifiers and a neutral forecast of 0.5. Divide by the total weight. Grade probabilities directly on the 20 unseen target rows. Also report accuracy using a 0.5 threshold. An invalid scout falls back to its best replication Brier score, with ties in display order. An invalid receiver predicts 0.5. Preserve every failure. No generated code is executed. Every policy, including the learned policy, uses the measured continuation for its joint action. There is one draw per mask. This captures joint message interactions and one-step stochasticity. The scope is restricted to controlled decision support with a fixed action set.

## Model and baselines

Learn expected gain relative to both reports. Fit a standardized ridge regression with free intercept and penalty 10 on the sum of squared residuals for the three alternative actions per task. Features describe the reports a decision would omit, any peer retained, the strength and consistency of the local notebook, population shift, observed agreement, source duplication, replication quality, receiver model and effort. Use only evidence available before delivery. Exclude corpus, cluster, task ID, outcome labels and receiver responses. Refit on 512 stratified bootstrap samples of entire calibration class pairs. For each alternative subtract one bootstrap standard deviation from the full-fit prediction. Send both if no alternative has a positive adjusted gain. Otherwise choose the largest adjusted gain, breaking ties in order 10, 01, 00. This penalty represents estimation instability. It is not a calibrated prediction interval or a guarantee against cross-dataset shift.

Freeze all weights, input hashes, decisions, comparison rules and receiver settings before any test receiver runs. Use three grouped calibration folds with five pairs per corpus per fold for diagnostic forecasts. The fitted coefficients, tuning rules and masks remain fixed even if the calibration diagnostics look poor.

1. Always share both reports, even if one duplicates the notebook. This is the primary benchmark.
2. Use the prior best statistical policy with its cutoff frozen at 1. Require new content and agreement in sign between discovery and replication correlations, with $\sqrt{8}\min(|r_1|,|r_2|)\geq 1$. Match content by full rule and source, ignoring presentation. The sample size is now eight per window. Apply sequentially to C then D.
3. Report never sharing, deduplication alone, the above rule with a cutoff retuned on calibration, and a transfer-aware heuristic that adds a population match requirement to the frozen rule. For retuning use all novel reports, 0, 0.5, 1, 1.5, 2, 2.5 or none, maximizing calibration utility and favoring the higher threshold on ties.
4. Compare against the same ridge with no uncertainty penalty to isolate the incremental contribution of uncertainty. This and the extra baselines are descriptive. Success versus always sharing alone does not establish a benefit from the penalty.

## Sampling and uncertainty

Average paired differences within each four-task class pair. Give both test corpora equal weight. Combine the two within-corpus sample variances of pair means using squared weights divided by 21. Use Welch–Satterthwaite degrees of freedom for inference. Report 10,000 whole-pair bootstrap draws resampled within corpus, leave-one-pair-out sensitivity and separate results by corpus, population combination and receiver setting. Training resampling is separate from test inference. Treat source corpora as fixed. Shared classes, related writers, neighboring geographic observations or model service changes could induce residual dependence. No population of independent domains can be inferred from two test corpora.

The sample is fixed by the bank. With 42 independent clusters and equal variances, a one-sided noncentral t planning calculation at 5% and 80% power requires about 0.39 cluster standard deviations. Detecting a gain of 0.005 would therefore require cluster standard deviation around 0.0128 or smaller. Do not count individual images, rules, folds or jobs as independent trials.

## Resources and provenance

Maximum 1,152 scout and 1,152 receiver assignments. Use the local Codex CLI with verified included ChatGPT access. Do not supply API keys, purchase credits or use paid fallback. Gate each range of at most 48 jobs on ordinary usage, unchanged account, balance and weekly window and less than 40% used. Halt on a missing check, changed balance, usage limit or service hold. No operator resubmission of completed jobs. Preserve receipts in a new ignored archive. Report time, tokens, reconnections and any failures. See the [plan guide](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) and [CLI reference](https://developers.openai.com/codex/cli/reference/) checked 31 December 2026 UTC.

### Data attribution

The following UCI Machine Learning Repository datasets were retrieved on 31 December 2026 UTC. Each repository entry states [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derived task splits, statistics, probabilities and evaluation labels are adaptations. Original archives are retained locally. [Source URLs and hashes](../../../../experiments/sharing_v6/sources.py) identify the originals.

- [Dry Bean](https://doi.org/10.24432/C50S4B), UCI Machine Learning Repository, 2020. We use the 16 tabular measurements and exclude the rarest class from sampling.
- [Statlog (Landsat Satellite)](https://doi.org/10.24432/C55887), A. Srinivasan, 1993. We use the measured spectral attributes and supplied classes.
- [Pen-Based Recognition of Handwritten Digits](https://doi.org/10.24432/C5MG6K), E. Alpaydin and F. Alimoglu, 1996. We use the 16 coordinate features.
- [Covertype](https://doi.org/10.24432/C50K5N), J. Blackard, 1998. We use the ten continuous map attributes and original forest-cover labels.
