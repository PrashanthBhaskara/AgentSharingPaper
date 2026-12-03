# Learning When to Share
## Counterfactual Knowledge Routing for Collaborative Research Agents

**Working authors:** Prashanth Bhaskara, Franklin Liu, and Dhruv Kohli, as supplied in the source proposal. **Target:** ICML 2027. **Version:** 3 December 2026. **Status:** research design; no agent transfer experiments or learned-router results have been produced.

**Source:** [submitted proposal, preserved unchanged](../../sources/2026-12-03/Proposal.original.pdf). **Examples:** [12 synthetic tasks and worked transfer cases](../../examples/2026-12-03/EXPERIMENT_EXAMPLES.md). **Revision record:** [design corrections and source checks](REVISION_NOTES.md).

### Research question and proposed contribution

Can a policy trained on controlled communication interventions predict which discovery will improve a recipient's remaining work, and use those predictions to improve a complete research workflow within a fixed total budget?

We study agents solving the same problem through independently chosen approaches. Each agent can solve the complete problem without receiving peer messages. Communication contributes intermediate findings, evidence, failed approaches, and methodological corrections. The scientific object is lateral discovery transfer, rather than replacing one task owner with another.

The first environment is synthetic predictive research with a known data-generating process. This gives us cheap, reproducible tasks and evaluator-only reference functions. The proposed contribution is a controlled account of transfer predictability and a prospective test of a simple recipient-conditioned policy. The score difference itself, selective communication, and utility-aware memory are established ideas. A positive paper claim requires improved decisions on unseen episodes over strong alternatives, with actual communication costs included.

### 1. Hypotheses and failure criteria

| Hypothesis | Test | What would weaken the claim |
| --- | --- | --- |
| H1: recipient dependence | Cross the same frozen discovery with multiple recipient checkpoints and compare send/withhold effects. | Effects do not vary reproducibly beyond rollout noise, or recipient information adds no decision value. |
| H2: useful predictability | Train on development forks; predict effects on disjoint episodes against similarity, a prompted utility judge, and outcome-supervised baselines. | Apparent regression fit disappears out of sample or does not improve policy decisions. |
| H3: budgeted utility | Freeze a selector and compare full policies under identical total online allowances. | Gains disappear after generation, reading, routing, verification, and integration displace research. |
| H4: timing, secondary | Deliver an identical frozen packet early, late, or never, with the same terminal horizon. | Timing differences are small, inconsistent, or explained entirely by changed packet contents. |

These are falsifiable hypotheses. Always sharing, never sharing, or independent parallel search may remain the best policy. A small or noisy estimated mean effect is not evidence that a discovery is redundant.

### 2. Relationship to existing work

The literature already includes learned message selection, outcome-supervised memory, and interventions on transfer. The narrower question is whether **recipient-checkpoint effects of individual discoveries are predictable and useful for decision-making during bounded research**.

| Closest work | Existing overlap | Required distinction or comparison |
| --- | --- | --- |
| [Shapley Message Value, IJCAI 2022](https://ijcai.org/proceedings/2022/82) | Recipient-specific value prediction and positive-value communication. | Frozen language agents, explicit discoveries, delayed research outcomes, and costly black-box continuations. |
| [MCMA, Findings of ACL 2026](https://aclanthology.org/2026.findings-acl.1535/) | Learned abstraction and downstream outcome supervision. | Recipient-conditioned discovery choice; avoid claiming abstraction learning itself. |
| [Break It Down, Pass It On, v2](https://arxiv.org/html/2608.20274v2) | Skill-utility prediction and interventions on frozen high/low-utility libraries. | Per-discovery conditional effects at a recipient checkpoint, rather than claiming no prior utility or downstream intervention. |
| [MemOp, v2](https://arxiv.org/html/2606.05646v2) | Memory/no-memory utility and closed-loop optimization using performance evidence. | A separate policy selecting natural discoveries for a particular ongoing recipient. |
| [CMI](https://arxiv.org/html/2605.17641v1) | Controlled memory effects and selective admission. | Label-free deployment: its implemented selection uses privileged role and answer information, which cannot be used by our deployed router. |
| [BRIDGE](https://arxiv.org/abs/2610.17805) | Paired continuations and selective gain/risk/cost repair. | Discovery routing during healthy research, rather than dependency-frontier repair. |
| [Information Bottleneck Perspective](https://arxiv.org/abs/2607.16133), [CoSIR](https://arxiv.org/abs/2610.17893) | Communication trade-offs and information-value training. | Measured downstream performance under a fixed research allowance, distinct from information quantity alone. |
| [The Interaction Tax](https://arxiv.org/abs/2608.23541) | Communication can reduce proposal diversity in verifier-scored optimization. | Test selective discoveries versus full-solution exchange; retain diversity as a diagnostic rather than equating disagreement with quality. |

This is a focused source refresh, not an exhaustive new literature review. [The project review](../../../LITERATURE_REVIEW.md) supplies the broader context. Venue ambiguity for The Interaction Tax is recorded in the revision notes; this version cites its verified arXiv record.

### 3. First environment: synthetic predictive research

For each problem q, define observed covariates X and

\[
Y=f_q(X)+\epsilon,\qquad \mathbb E[\epsilon\mid X]=0.
\]

Begin with the supplied example,

\[
f_q(X)=2X_1+3X_2^2+1.5X_3X_4,
\quad X_k\overset{iid}{\sim}N(0,1),\quad \epsilon\sim N(0,\sigma^2).
\]

Agents receive identical training and visible development data, a prediction objective, and the same coding/statistical tools. They may choose different features, estimators, and hypotheses. They do not receive the generator, equation, relevant-feature labels, or hidden evaluation data. Feature transforms, validation findings, and failed experiments become candidate discoveries.

Use separate training, agent-visible development, and sealed evaluation samples. Fit transformations and predictors on the allowed training data; use development feedback for artifact selection. Repeated development use is part of the research task and can overfit, so final evaluation remains sealed. Dataset sizes, noise, and tool limits are fixed from a development pilot. Initial candidates are approximately 256 training rows, 128 visible development rows, and a large sealed evaluation sample; these are unmeasured starting sizes, not a claimed optimum.

The synthetic primary endpoint is predictive excess risk, estimated on sealed covariates:

\[
R_q(\widehat f)=\mathbb E[(\widehat f(X)-f_q(X))^2],\qquad U_q=-R_q.
\]

Report ordinary held-out noisy-label MSE as well. With independent additive noise, its population value is R_q plus the noise variance. The known mean function removes avoidable test-label noise from the primary contrast; it remains evaluator-only. Where only part of the latent covariates is observed, use the conditional mean given the **observed** information, as specified in example S12.

Prediction performance does not demonstrate recovery of the equation or causal feature effects. An optional symbolic-discovery endpoint can test functional equivalence under a declared family, but exact equation strings are unsuitable. Synthetic success establishes behavior in this controlled predictive task, not general scientific competence.

### 4. Discoveries, checkpoints, and the intervention

A packet contains a finding, evidence from allowed experiments, applicability conditions, limitations, and a verified/tentative status. Include natural failed approaches and negative findings. A source-only fidelity check can reject unsupported wording, but cannot inspect the hidden function or the recipient's future outcomes.

Save an immutable recipient checkpoint before delivery: accessible history, notes, code and files, development feedback, environment/tool state, exact model settings, remaining resources, and pending-job status. Construct and hash donor packets before running target forks. Restore both send and withhold arms through the same procedure, into isolated workspaces. Replaying an API transcript reproduces visible state, not inaccessible private model state.

Initially use two donor candidates and three actions,

\[
\mathcal A=\{0,d_1,d_2\},
\]

where 0 withholds the transmission. Each action continues for the same bounded horizon with **no further peer exchange**. Randomize or block execution order across actions and repeats. For timing, assign the entire early/late/never schedule from the common pre-early state, with the packet already frozen; never select later checkpoints based on treatment progress. Do not recursively fork every descendant; checkpoints and source trajectories are prespecified. Later checkpoints may already contain earlier shared information, so their controls mean omitting this transmission, not never sharing.

Let X denote the permitted decision-time features, H the horizon, and B a standardized recipient continuation allowance. Define

\[
\tau(x,a;B,H)=\mathbb E[U(a;B,H)-U(0;B,H)\mid X=x].
\]

Estimate labels from repeated matched differences. They are noisy measurements, not known individual treatment effects. Reuse a common no-message control across candidates when appropriate, preserving the induced dependence in analysis. Positive means improved expected utility under this intervention and continuation rule; it is not an intrinsic property of a discovery.

### 5. Learning the expected-gain function

Retain the PDF's five feature categories, with explicit operational definitions:

| Feature | Decision-time measurement | Interpretation limit |
| --- | --- | --- |
| Evidence | Reproducible allowed experiment, visible validation result, uncertainty and limitations. | An apparently strong result can reflect development overfitting. |
| Novelty | Overlap with recipient notes, features already tried, and recorded conclusions. | Unrecorded model knowledge remains unobserved. |
| Applicability | Compatibility with task objective, observed variables, tools, assumptions, and remaining horizon. | Hidden true applicability cannot be supplied as a feature. |
| Complementarity | Addresses a recorded unresolved issue or missing modeling component. | Correlated with novelty; the concepts need not have separate coefficient interpretations. |
| Contradiction | Disagrees with a recorded recipient conclusion or assumption. | A contradiction may be a useful correction or harmful misinformation. |

Use a frozen rubric and extractor with anchored categories; audit a blinded subset using only allowed evidence. Record raw observable measurements alongside extractor ratings. Add remaining budget, current development error, attempted approaches, packet length, and exact receiver configuration. These features are fallible predictive measurements. Regression coefficients are not causal effects of evidence, novelty, or contradiction.

Start with regularized linear regression. Compare main effects with at most two prespecified interactions, such as evidence-by-applicability and evidence-by-contradiction, and a small tree if the data support it. More complex models require more independent label groups. Predicting action values and predicting gains differ in parameterization, but subtracting the same no-transfer value leaves the optimal action unchanged; parity is not a failure of the empirical contribution.

At deployment, choose the highest predicted positive-gain candidate or abstain. No additional treated/control target rollouts, hidden answers, or true DGP features may be queried. Thresholds are tuned on separate calibration episodes. Ordinary ensemble spread or model self-confidence does not provide a pointwise no-harm guarantee.

Evaluate RMSE and out-of-sample R-squared against constant/zero predictors, gain calibration by bins, and pairwise candidate-ranking accuracy. With two candidates, a two-point rank correlation adds little. Sign accuracy is secondary: specify a practical indifference band, compare with a majority-sign baseline, and retain uncertainty in estimated labels. **Prospective policy value is the decisive endpoint.**

### 6. Experiments and controls

| Experiment | Primary comparison | Interpretation |
| --- | --- | --- |
| A. Local transfer | Identical recipient checkpoint, frozen candidate, send versus withhold. | One-message conditional effect. |
| B. Recipient dependence | Same packet crossed with recipients that have or lack its modeling component, with delivery randomized within each state. | Effect heterogeneity; constructed state differences are documented interventions. |
| C. Fixed-packet timing | Early, late, or never deliver the same packet, with a common terminal allowance. | Delivery timing; later donor-generated content is a separate treatment. |
| D. Predictability | Recipient-conditioned selector versus random, similarity, prompted utility judge, and equally trained recipient-agnostic/action-value baselines. | Value of recipient conditioning and outcome supervision. |
| E. Complete policies | Independent parallel agents, always share, simple selective sharing, and learned selection. | Full workflow benefit after paying actual policy overhead. |
| F. Single-agent control | One agent with the full team allowance versus independent and sharing teams. | Benefit beyond extra compute and multiple attempts. |
| G. Diversity diagnostic | Discovery packets versus feasible full-solution exchange at stated budgets. | Outcome quality and functional diversity of candidates, reported separately. |

For the mechanism study, keep receiver continuation resources standardized and report packet preparation separately. For deployment, assign identical total online allowances, charging donor research, extraction, routing, reading, verification, retries, tools, and integration. The independent policy reallocates communication savings to research.

Define complete-policy value directly,

\[
V_B^{dep}(\pi)=\mathbb E[U^{dep}(\pi;B)],\qquad
G_B(\pi)=V_B^{dep}(\pi)-V_B^{dep}(\pi_{independent}).
\]

A common-action outcome table cannot identify unequal-overhead deployment value without further budget conditioning. Randomize isolated complete team sessions, allowing interactions within a team. Local effects do not identify repeated-sharing team value.

All systems use the same development-only final submission rule and submit one selected or integrated predictor. Charge any terminal reducer equally and distinguish final aggregation from intermediate exchange. Never choose the hidden-test-best candidate. Report each worker's score separately, alongside the selected team's outcome.

### 7. Examples and a bounded pilot

The [example bank](../../examples/2026-12-03/EXPERIMENT_EXAMPLES.md) contains linear, mixed-polynomial, centered-quadratic, interaction, threshold, periodic, heteroskedastic, correlated-proxy, nuisance-overfit, shifted-proxy, XOR, and missing-covariate problems. The last six deepen diagnosis or stress the assumptions; they need not all be primary experiments.

Begin with **24 development problems from six core families**, four independently specified parameterizations per family. Vary relevant feature positions, coefficients, and noise under a declared generator. Store all resamplings, renamings, donor descendants, checkpoint states, and packet views from one problem in the same split group. Seeds alone do not create independent mechanisms.

With two recipient checkpoints, three action arms, and three stochastic repetitions, the local pilot costs

\[
24\times2\times3\times3=432
\]

recipient continuations as a planned maximum when every checkpoint has two candidates. Freeze candidates after the fixed donor allowance: two eligible candidates give three arms, one gives two arms, and zero gives a no-send arm plus a recorded generation failure. No extra donor search is added after this cutoff. A typical continuation has three bounded research rounds. Source prefixes, extraction, feature scoring, evaluator calls, and whole-policy sessions are additional. The two candidate contrasts share controls. These units differ from the earlier catalog's bilateral timing pilot; the counts must not be added or interchanged silently.

This pilot checks replay, message fidelity, label noise, score headroom, and actual cost. It is not powered confirmation, and its size may support only a simple predictive diagnostic. Set continuation token/tool caps after the development screen, without paid batch execution until an explicit spending budget is available.

After feasibility, collect separate training, calibration, and untouched confirmation episodes. The first claim should concern new episodes within specified families. A stronger mechanism-holdout or model-pair transfer claim needs disjoint family/model tests and enough independent groups. Use pilot variance and a prespecified minimum useful policy effect to size confirmation; do not reuse the old illustrative 349-group calculation as measured power.

Use paired task comparisons, randomization/blocking matched to assignment, and uncertainty at the highest justified independent source-task/ancestry level. A handful of families does not support broad family-generalization inference. Preserve failed extraction, malformed outputs, refusals, timeouts, budget exhaustion, and excluded tasks. Require a valid runnable predictor. If none is produced, evaluate a frozen training-mean fallback while also recording invalid-artifact failure. This keeps utility defined without dropping difficult runs; publish failure rates alongside risk.

### 8. Research environments beyond the sandbox

Choose one executable external setting after the pilot, rather than promising every benchmark.

| Setting | Role | Access and interpretation |
| --- | --- | --- |
| User's execution islands | Existing realistic application with different strategy approaches. | Audit repository, checkpoint hook, actual strategy-versus-text payload, backtester, costs, completion constraints, and unused market windows. Previously used market windows cannot serve as untouched confirmation. |
| [MLE-bench](https://github.com/openai/mle-bench) | Predictive ML engineering with held-out grading. | Start from a verified manageable task; Kaggle data require credentials and task terms. Its prepared evaluation splits are not private Kaggle leaderboard tests. |
| [ScienceAgentBench](https://github.com/OSU-NLP-Group/ScienceAgentBench) | Scientific workflow components with executable program outputs. | Pin verified task/artifact revision and inspect separate evaluation assets; do not describe all tasks as end-to-end research. |
| [ResearchGym](https://anikethh.github.io/ResearchGym/) | Longer closed-loop ML research. | GPU and long-run resource demands make it a later option. |
| [DiscoveryBench](https://github.com/allenai/discoverybench), [AstaBench](https://github.com/allenai/asta-bench) | Hypothesis discovery or selected research-pipeline components. | Open-answer grading and component-specific access differ from synthetic MSE. DiscoveryBench is also included in AstaBench, so do not count it twice as independent evidence. |

Use native outcomes by domain. Any aggregate uses fixed positive scales and prespecified task weights. Normalization does not make domains intrinsically comparable, and a few chosen tasks cannot rank which fields universally benefit from collaboration.

### 9. Deliverables and decision gates

1. Validate task references, source-only packet fidelity, symmetric checkpoint restoration, branch isolation, and budget enforcement.
2. Run a small authorized pilot and audit genuine cases of help, non-detected benefit, and harm; distinguish representation corruption from inapplicability.
3. Train the simplest supported predictor and freeze feature extraction, candidate generation, thresholds, baselines, and analysis.
4. Evaluate complete policies prospectively on untouched episodes under full cost accounting.
5. Add one external environment if the mechanism and resources justify it; write claims from preserved run records.

If a strong simple sharing rule leaves no headroom, local effects are too noisy to predict usefully, or routing gains vanish after costs, narrow the paper to that measurement finding. Cross-domain generality, optimal adaptive timing, universal no-harm guarantees, and causal feature discovery require evidence beyond this first study.
