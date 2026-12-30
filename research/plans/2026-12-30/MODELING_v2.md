# Agent sharing after the first pilot

**Model, assumptions and follow-up design · 30 December 2026**

[Initial pilot](../../reports/2026-12-30/dev00_v1/README.md) · [Locked comparison](TEST_PLAN_v2.md) · [Controlled results](../../reports/2026-12-30/sharing_v2/README.md) · [Native task bank](NATIVE_BANK_v2.json) · [Reproduction guide](../../../experiments/sharing_v2/README.md)

## The question we can answer

For an agent with an unfinished predictor, does sending one specific finding lower expected prediction error over the next decision? How does that effect change with the evidence the agent already has, the population the sender observed, the receiver model and the reasoning setting?

The most useful observation in the first pilot was how much a second attempt could accomplish without help. At the Black-box checkpoint a report appeared to reduce risk by 0.18157. A different attempt without that report reduced the apparent benefit to 0.00188. Six deliveries repeated a supported finding. A successful model after a handoff could therefore reflect new evidence, confirmation of a familiar observation, or the ordinary variation in another attempt.

| Previous working assumption | Revised assumption | Observable check |
| --- | --- | --- |
| A peer report is a new discovery | Content, measurement and recommendation can each be redundant | Match form, variables and conditions in notebooks. In the controlled test duplicate the actual observations. |
| One control measures solo performance | A checkpoint defines a distribution of continuations | Repeat both conditions in the same blocks and report how often the action changes. |
| Any supported finding is transferable | Evidence may describe a restricted population | Label the sampling frame and estimate the change in performance on the full population. |
| More expensive receivers benefit more | Model quality, effort and value of advice can move in different directions | Separate average risk differences from differences in the sharing effect. |
| More comparisons give proportionally more evidence | Repeated attempts and agents can share a data source, input context and control | Retain the complete assignment block during estimation and resampling. |
| A positive gain is sufficient | A decision needs a meaningful benefit after measuring resource use | Report effects, uncertainty and resource consumption separately. Specify cost weights before optimizing net value. |

## Estimand

Let \(b\) index a sampled block, \(i\) a problem within the block, \(m\) a receiver model, \(e\) its effort setting, and \(r\) a draw from the model. The predictor starts at the same checkpoint in each branch. A live donor selects one term from the same available choices. Its report contains the selected term and the measured numbers behind it. Let \(R_{bimer}(a)\) be validation-selected error against the true conditional mean when the whole batch receives reports (\(a=1\)) or no additional report (\(a=0\)).

\[
D_{bime} = \frac{1}{n_b}\sum_r [R_{bimer}(0)-R_{bimer}(1)],\qquad
D_b = \frac{1}{24}\sum_{i=1}^6\sum_{m=1}^2\sum_{e=1}^2 D_{bime}.
\]

The primary effect is the average of the 48 block contrasts. All paired comparisons use the same task and sender state. Repeated draws reduce simulation noise and receive no extra block weight. Pairing refers to the shared problem and checkpoint. We cannot force common decoder randomness across two independent Codex sessions. Eight of the 48 blocks have two draws per cell. The rest have one.

The whole-batch delivery effect allows dependence among the six decisions in one call. Each call includes a mix of evidence types. An estimate for a particular sampling frame is conditional on that mix. Estimating the effect of sending just one item to an otherwise silent batch would require independently assigning items within a batch, or calling once per item. Individual decisions in the same call do not supply independent replications.

### Price and effort

For a receiver setting, write \(\bar R_{me}\) for risk averaged over delivery states and \(G_{me}\) for its sharing gain. The high-effort advantage is \(\bar R_{m,L}-\bar R_{m,H}\). The effort interaction in sharing is \(G_{m,H}-G_{m,L}\). Compute the difference of these interactions between models to test whether extra effort changes the value of a report differently for the two receivers.

The sender stays at Luna low in all cases. This isolates the receiver comparison from donor quality but confounds provider model differences with same-model familiarity. Receiver model, version, architecture and rate move together. This design cannot identify the causal effect of charging a higher price or establish that every higher-priced model is stronger. On a future independent bank cross donor models too. Freeze one packet per sender before varying the receiver. Keep those experiments separate from the current contrast.

Matching one decision and an identical menu fixes the available actions. Computation can still vary. Effort changes the generation budget and can change token consumption. Count the sender even when modeling silence in this information-only experiment, since the sender ran before the fork. For deployment also price a silence policy that skips sender work entirely. Record uncached input, cached input, output, reasoning subset and time. Reasoning tokens already included in output must not be billed a second time.

## Estimating the value of a message

Only pre-delivery information is legal in \(x\). Use local signal strength and top-two margin, the locally measured support for the proposed term, the sender’s evidence strength and stability, agreement, sign conflict, sampling overlap, receiver identity and effort. Include a small, fixed set of interactions. Sender-only evidence must be available at the router before delivery and incurs a real acquisition cost. Never use the held-out target, oracle correctness, a receiver’s post-message action, or post-transfer validation improvement as features.

Fit standardized ridge regression on 32 whole blocks. Every case and setting gets one averaged label. The penalty is 10, the intercept is free and standardization uses training blocks alone. Keep 16 entire blocks outside fitting. Record prediction RMSE, bias, coverage, helpful and harmful sends, and realized paired gain. A low prediction error can coexist with bad sending decisions. Compare the full policy to never sending, sending everything, the constant training gain and a rule that sends only independent population evidence.

\[
\widehat{G}(x)=\widehat\beta_0+z_{\rm train}(x)^\top\widehat\beta,\quad
\pi(x)=\mathbf 1\{\widehat G(x) > \lambda C(x)+\tau\}.
\]

Use \(\lambda=\tau=0\) for the locked development comparison. In deployment \(C(x)\) includes the incremental cost of communicating, reading and checking evidence. Specify a conversion to risk units outside the evaluation sample. The 0.02 planning target concerns the mean improvement worth detecting. It is distinct from the zero threshold for this initial policy.

The **whole-batch rule** averages predictions over the six cases for each setting and chooses all or none. Its observed branches match the decision under evaluation. The item-level rule combines choices from separate calls and additionally assumes that changing other items’ delivery would not change this answer. Treat that value as an offline approximation. Fit neither a neural gate nor a high-dimensional hierarchical model to 32 training clusters. Once there are multiple genuine domains, add random task intercepts and message slopes and compare their out-of-domain performance to the fixed ridge rule.

## Statistical decisions

The primary paired interval uses 47 degrees of freedom. A paired bootstrap resamples complete blocks. The sensitivity checks remove one block at a time and remove the second draw. They assess dependence on particular samples and repetitions. Do not choose whichever analysis is most favorable. The secondary family contains eight fixed comparisons, with Holm correction. Cell intervals are descriptive and marginal.

Set a meaningful change before collecting new results. For paired block standard deviation \(s_D\) and smallest worthwhile improvement \(\delta\), a planning approximation is

\[
n \approx (z_{1-\alpha/2}+z_{1-\beta})^2 s_D^2/\delta^2.
\]

The implementation solves the two-sided noncentral t power problem using its squared noncentral F distribution and checks against a second library. The earlier direct two-tail implementation is retained as a historical check. Its remote tail can produce a nonfinite result in SciPy 1.15.3. Use the [stable calculator](../../../experiments/sharing_v2/sizing.py) for planning. The observed scale and a 50% inflation scenario are planning inputs for a *new* study. The centered empirical simulation estimates sensitivity to distribution shape with 5,000 draws. These calculations cannot turn an inconclusive result into equivalence.

The model sampling service must stay sufficiently stable over the collection window for independence across blocks to be credible. Monitor source revisions, timestamps, error rates and model availability. The six templates are fixed. The population claim is conditional on their mixture, the chosen sender and the experimental protocol. Repeating the generator cannot establish transfer to code repositories, writing or other providers.

## Next open-ended tests

The new bank has 256 independent task seeds in eight equally sized strata. Training size is 600 or 1,500, noise variance is 3/7 or 1, and the conditional mechanisms carry 25% or 65% of the signal variance. Each test has 100 observed variables, a separate 750-row validation set and 10,000 test examples. Its analytic conditional mean supplies the answer key. These combinations test limited data, weak evidence and difficult conditional structure while preserving the teammates’ generator and its total population signal variance.

1. Finish the open-ended feasibility screen with the prepared dev_01–dev_03 inputs. Use one Astra-medium prefix per role and two fresh draws of silence and each eligible message per recipient. Preserve the original first-supported rule. Compare the room for improvement to no-message variation and audit whether the donor found a missing condition. The original dev_00 has asymmetric repetitions. Keep that fact in the report.
2. If the existing three-of-four gate passes, reserve fresh task IDs for a small stratified calibration and estimate the *native* paired variance. Keep those tasks out of later tests. The controlled choice experiment cannot supply a reliable variance for open-ended programming. If novel findings are scarce, redesign the discovery task before collecting many more copies.
3. Lock independent sample size and family weights using the native dispersion and prior meaningful threshold. For balanced strata, weight stratum means equally. Use the finite number of unique tasks available and report any power shortfall. Do not recycle task IDs across calibration and final evaluation. Compare absolute gain and realized cost on the same tasks.
4. For the receiver factorial hold the submitting agent’s frozen state fixed. Fresh Luna and Astra receivers at low and high effort each receive both arms with two draws. A full task needs at most 5 prefix jobs plus 104 continuation jobs. The standard single-setting design needs at most 5 plus 26. A complete bank of full factorial runs would therefore require up to 27,904 jobs. This is a capacity calculation. Only separately authorized, allowance-checked batches should run.
5. For cross-domain confirmation use new private repositories and source collections, independently rated requirements and frozen model versions. Keep the public development bank available for reproducibility.

## Statistical sources and access

The project’s [original proposal](../../../ICML_RESEARCH_PROPOSAL_2026-11-11_v2.md) and [review](../../../LITERATURE_REVIEW.md) already require grouped splits, paired inference, and independently sized confirmation. Brain’s confined launcher refused both resume and statistics retrieval because the macOS build lacked a verified runtime seal. No Brain records were read, changed or cited.

For the evaluation design see Evan Miller’s [Adding Error Bars to Evals](https://arxiv.org/pdf/2411.00640), especially the discussion of clusters and paired model comparisons. For multiplicity see the [R statistics documentation on Holm adjustment](https://stat.ethz.ch/R-manual/R-devel/RHOME/library/stats/html/p.adjust.html). The paired-power cross-check uses [statsmodels TTestPower](https://www.statsmodels.org/stable/generated/statsmodels.stats.power.TTestPower.power.html). Model resource weights use the [OpenAI Standard credit table](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business). Sources checked 30 December 2026.
