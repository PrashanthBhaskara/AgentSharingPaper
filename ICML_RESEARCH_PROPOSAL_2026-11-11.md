# Learning when shared discoveries help research agents

## Full research proposal

**Version:** 11 November 2026. **Stage:** proposed research, with no project experimental results yet. **Target:** a future ICML submission; year and deadline remain to be selected. **Inputs:** [assessment of the current approach](CURRENT_APPROACH_REVIEW_2026-11-11.md), [project literature review](LITERATURE_REVIEW.md), and the supplied seven-page causal knowledge routing proposal.

### Proposal in one paragraph

We will study whether the downstream value of a research discovery can be predicted from its content, representation, and the receiving agent's observable state. Frozen LLM researchers will exchange evidence-backed discoveries while independently improving executable artifacts. A controlled checkpoint-fork experiment will estimate the effects of no transfer, detailed advice, and procedural advice at a fixed total continuation budget. A small offline-trained selector will then choose whether and how to share without querying future target outcomes. The decisive test is prospective improvement over strong retrieval, prompted utility, and outcome-supervised baselines on unseen task families. A separate experiment will randomize complete teams to sharing policies to determine whether local gains survive repeated interaction. Cross-model and longer-horizon analyses will establish the limits of the findings rather than assume universal transferability.

## 1. Scientific objective and scope

The primary question is:

> Can a recipient-conditioned policy learned from controlled research continuations choose useful discoveries and representations more effectively than strong practical alternatives, under the same total resource limit?

The first paper studies lateral experience transfer: one research agent offers a discovery to another agent that continues its own work. The recipient does not inherit ownership of the donor's task. Sequential ownership handoffs remain relevant to infrastructure and adjacent literature, but they are a different intervention.

The object called a discovery is an evidence-bearing research record, not necessarily a new scientific contribution. It can describe a measured improvement, an unsuccessful approach, an implementation invariant, or a condition under which a technique fails. The study assesses research-task performance, not autonomous production of scientifically novel ideas.

The core scope is one bounded transfer decision at a fixed checkpoint. We will freeze task agents, tools, representation prompts, and candidate generation while learning only the selector. We will defer online policy adaptation, learned team topology, unrestricted message generation, and continuous abstraction control. A second executed domain and a repeated-sharing team study provide external and operational validation after the local study succeeds.

The original project's broader vision remains intact: infrastructure for reliable collaboration across models and fields. This paper addresses one measurable part of that vision rather than attempting to establish a universal cooperation architecture.

## 2. Proposed contributions and claim boundaries

Three deliverables can form a coherent paper if the evidence supports them.

1. A controlled transfer dataset and protocol connecting donor evidence, recipient state, message representation, total budget, and sealed downstream outcomes. Its value must include a substantive finding about recipient or horizon dependence, not merely another collection of traces.
2. A deployable recipient-conditioned selection policy learned from those interventions, with no future target rollouts, hidden evaluation labels, or privileged memory-role annotations at decision time. The learning algorithm can be simple; the scientific question is whether this information supports useful out-of-sample decisions.
3. A prospective evaluation of policy value, cost, downside outcomes, and transport across task families and model pairings, followed by an independently identified team-level experiment.

We will not claim that a conditional transfer effect, a communication budget, positive-value message selection, abstraction, or a lower-confidence-bound heuristic is new. Relevant predecessors include recipient-specific message learning in Shapley Message Value, peer teaching in LeCTR, causal memory selection in CMI, utility-trained memory generation in MemOp, and research experience interventions in Beyond Final Scores [R01-R08]. The candidate contribution is their empirical application to a precisely controlled, label-free-at-deployment discovery-selection problem with demonstrated generalization. If a closer method already solves the exact problem, the method claim must change before confirmation.

A positive paper would establish a conditional statement on the tested populations. A negative paper would need a reproducible explanatory finding, such as poor transport of effect estimates across recipient models; a failed router alone is not automatically a publishable contribution.

## 3. Hypotheses and decisive tests

| Hypothesis | Test | Disconfirmation |
| --- | --- | --- |
| Q1. Recipient state carries decision-relevant information beyond topical similarity | Compare full-state selection with task-only, state-removed, and recipient-permuted models trained on the same data | No held-out policy-value difference beyond noise or capacity effects |
| Q2. Representation choice can improve transfer while preserving evidence and scope | Compare fixed views, a learned view selector, and a length-controlled representation diagnostic | Gains are fully explained by length, missing caveats, or generation errors |
| Q3. Offline intervention supervision improves prospective decisions | Compare the strongest transparent outcome-supervised selector with relevance and prompted-utility alternatives; compare gain/action-value parameterizations separately | No useful held-out advantage over the strongest practical non-outcome-supervised baseline |
| Q4. Some useful effects require a longer continuation | Train otherwise matched selectors on short versus primary-horizon outcomes and evaluate both at the primary budget | No added value at the final budget, or apparent gains come only from extra calls |
| Q5. Estimated usefulness transports beyond familiar recipients | Prespecified unseen-family and held-out-model/pair evaluations | Benefit is limited to training families or known model IDs |
| Q6. Local gains remain useful in interacting teams | Randomize whole isolated teams to sharing policies | Local gains vanish, reverse, or fail to improve the selected/integrated team artifact |

Q1 and Q3 support the core method claim. Q2 and Q4 are mechanism analyses; claims about abstraction and delayed benefit are retained only if those tests support them. Q5 must be separated into task-family shift, receiver-model shift, and domain shift. Q6 supports deployment relevance and cannot be inferred from Q1-Q5.

## 4. Formal problem and causal interpretation

### 4.1 Observable state and actions

Let \(i\) index a recipient-checkpoint unit with a frozen donor-discovery candidate set. A checkpoint records the recipient's task, visible transcript, immutable code/data/tool-state manifest, tool schemas and permissions, exact receiver model configuration, allowed development feedback, and remaining resource budget. All versions of a candidate message are generated before assigning intervention outcomes.

Let \(S_i\) denote that complete replay state and \(X_i=\phi(S_i,\mathcal D_i)\) the observable features available to the selector, including a fixed candidate set \(\mathcal D_i\). Hidden evaluator state and private model internals are excluded. The selector's features need not be sufficient for every effect modifier; estimating an average conditional on \(X_i\) does not imply exact knowledge of each full-state effect.

The pilot measurement study uses one candidate discovery \(d_i\) and the finite action set

\[
\mathcal A_i=\{0,(d_i,\mathrm{detail}),(d_i,\mathrm{procedure})\}.
\]

Action \(0\) sends no discovery. Both message views have explicit evidence and applicability fields. If the pilot establishes signal, primary discovery-selection confirmation must use at least two candidates. The prespecified two-candidate action set is \(\{0\}\cup\{(d,v):d\in\mathcal D_i,v\in\{\mathrm{detail},\mathrm{procedure}\}\}\). It still sends at most one discovery. If resources only support the one-candidate study, narrow the paper to acceptance and representation selection, without claiming discovery ranking. Choosing among bundles is a separate problem.

### 4.2 Outcomes and effect estimand

For the local mechanism study, let \(Y_i(a;B,\nu)\) be the sealed score of the development-selected artifact under a standardized action-delivery convention and common receiver continuation allowance \(B\). Selection overhead lies outside this common allowance and is separately reported here. The future communication policy is \(\nu=0\), forbidding further external sharing. The frozen receiver can still experiment and use its own local notes. This outcome definition is distinct from whole-policy deployment value below.

Define

\[
\mu_B(x,a)=\mathbb E[Y_i(a;B,0)\mid X_i=x],\qquad
 g_B(x,a)=\mu_B(x,a)-\mu_B(x,0).
\]

Under that common action-outcome convention, the standardized population value of a selection policy is

\[
 V_B^{\mathrm{std}}(\pi)=\mathbb E_{X\sim P}\!\left[\sum_{a\in\mathcal A(X)}\pi(a\mid X)\mu_B(X,a)\right],
\quad
 \Delta_B^{\mathrm{std}}(\pi,\pi_0)=V_B^{\mathrm{std}}(\pi)-V_B^{\mathrm{std}}(\pi_0).
\]

The target distribution \(P\) includes task families, donor-generation rules, checkpoint timing, recipient configurations, and candidate sampling. It must be specified before confirmation. Source quality selected after observing target outcomes would change this population and invalidate an honest prospective test.

The identification assumptions are controlled intervention assignment, faithful state replay, isolation between forked runs, consistent treatment definitions, prespecified future communication, and evaluator blindness to policy identity. Randomization removes assignment confounding within this design; it does not establish transport to untested model versions or domains.

A local fork estimates the effect of an entire delivered message package, including its length and phrasing. It does not isolate an intrinsic "amount of abstraction" without further controls. Conditioning on recipient features is not randomizing recipient ability, so model/state interaction analyses require crossed checkpoints and careful interpretation.

### 4.3 Resource conventions

Use two explicit experimental regimes, never an ambiguous mixture.

- **Mechanism regime:** the receiver gets a common continuation compute cap and a common information cap. Packet generation and selection costs are reported separately. This estimates transfer usefulness under controlled receiver resources.
- **Deployment regime:** each policy gets the same end-to-end online resource allowance. Extraction, message rendering, routing, verification, input processing, retrieval, recipient experimentation, failed calls, and retries consume that allowance. Extra routing work therefore leaves less budget for research continuation.

For fixed-bank studies, report marginal online costs and a separate amortized corpus-construction cost. In the repeated-team study, charge actual extraction and rendering work, including views later discarded; do not charge an independent no-sharing baseline for message work it never performs.

The information cap includes message metadata and contents read through references. A short pointer is not free access to a long source trace. Record unique and repeated reading, model-specific tokenization, input/output/cached tokens, dollars, wall time, and tool compute. Local inference has resource cost even when the API bill is zero. Fixed shared donor histories can cancel in a local comparison, but donor production is included in full-system accounting.

The mechanism and deployment effects answer different questions and will be reported separately. For deployment, define the complete policy intervention directly:

\[
 V_B^{\mathrm{dep}}(\pi)=\mathbb E[Y_i^{\mathrm{dep}}(\pi;B)],\qquad
 \Delta_B^{\mathrm{dep}}(\pi,\pi_0)=V_B^{\mathrm{dep}}(\pi)-V_B^{\mathrm{dep}}(\pi_0).
\]

The same message can leave different research allowances after a cheap selector and an expensive judge. Consequently, the common-action mixture in Section 4.2 cannot identify this deployment value unless overhead is identical or remaining-resource conditioning is explicit. Estimate deployment effects prospectively by assigning complete policies. Fix one primary deployment budget from the pilot and treat smaller/larger budgets as secondary sensitivity analyses.

## 5. Research utility without hidden-evaluation leakage

Agents need feedback for research. They will receive visible correctness checks, development workloads, and training/validation scores appropriate to the task. They will use only those signals to select their incumbent artifact. A separate evaluator scores that incumbent on sealed correctness/workload data at prespecified resource checkpoints and never returns those scores to the researchers or router.

The primary endpoint is sealed quality of the development-selected artifact at the final budget. The maximum hidden score across all intermediate artifacts is an oracle diagnostic and cannot be the primary result. Analysts also keep confirmation results sealed until policies, thresholds, and primary analyses are frozen.

| Domain | Allowed research feedback | Sealed primary outcome | Additional controls |
| --- | --- | --- | --- |
| Algorithm/program optimization | Visible unit tests and development timing workloads | Correctness-gated performance on held-out inputs/workload sizes | Fixed hardware, warm-up rules, repeated timings, memory limits, valid alternative implementations |
| Small-scale ML experimentation | Training data and permitted validation metrics | Test performance of the validation-selected model/configuration | Dataset-family splits, fixed training compute, repeated training seeds, no test-label access |
| Grounded writing, optional extension | Frozen source corpus and visible task requirements | Blinded claim-support, requirement, and substantive-analysis rubrics | Independent human audit and citation checking; report separately from executable tasks |

For a higher-is-better task score \(s_k\), a bounded utility can be defined as

\[
 U_k=\mathbf 1\{\text{required correctness checks pass}\}\,
 \operatorname{clip}\!\left(\frac{s_k-\ell_k}{u_k-\ell_k},0,1\right),
 \quad u_k>\ell_k.
\]

The anchors \(\ell_k,u_k\) are fixed from development-only references before confirmation. Also report native scores, correctness failures, and saturation counts, because clipping can conceal meaningful differences. Domain averages remain separate; a prespecified aggregate is a reporting convention, not evidence that normalized speed and predictive accuracy have equal substantive value.

Earlier resource checkpoints allow outcome curves without additional agent runs. A selector trained on immediate outcomes can be compared with one trained on final-budget outcomes while holding the final evaluation budget constant. This is the direct test for useful delayed credit.

## 6. Discoveries and representation fidelity

Each discovery record contains a source-task identifier, source run/version, an atomic claim, observed evidence, tested conditions, failed cases, unresolved uncertainty, and an optional implementation reference. Source findings remain claims within their tested scope. A proposed generalization is explicitly marked as a hypothesis.

We will include naturally occurring successful and failed findings, redundant information, and true findings that are inapplicable to the recipient. Artificially poisoned or fabricated messages form a separate stress test. Otherwise the router might appear effective merely by recognizing obvious falsehoods rather than predicting transferability.

Two fixed transformations create the initial message actions:

- The detailed view exposes the source-specific procedure, measured evidence, and implementation conditions.
- The procedural view states the conditional lesson and when it might apply, retaining the same mandatory claim, provenance, scope, caveats, and counterexamples.

Use common packet caps and count all required evidence. Neither view may silently turn a source-specific finding into a universal recommendation. Use exact code versions and separately labeled model interpretations. Operational eligibility uses a shared source-evidence checker available at deployment, with no hidden target outcomes or applicability labels. If that checker rejects a message, mark its action infeasible for every selector, count the cost, and preserve the failed version. Target applicability remains the selector's decision, not an oracle filter. The independent human audit is evaluation-only and does not determine deployed eligibility. Report rejected actions and coverage rather than hiding difficult cases.

A blinded audit will score claim support, preserved applicability, constraint force, unsupported authority, actionable detail, and evidence accessibility. A controlled length-matched sub-study will test representations with comparable lengths; a separate contents-controlled framing study will hold atomic facts fixed. If transformations change content, describe their effect as a message-package comparison rather than pure abstraction.

All selectors receive the same candidate bank and admissible views in the primary selection comparison. A separate end-to-end generation comparison can let MCMA/MemOp-style methods create different messages, but its result combines generation and selection and must be labeled accordingly.

## 7. Learning the recipient-conditioned selector

### 7.1 Minimal deployable model

Begin with frozen text embeddings and explicit observable features: recipient task, current development progress, tried approaches, observed failures, relevant constraints, remaining budget, receiver model descriptors, source evidence and applicability, message view, length, and task similarity. Feature extraction costs and access restrictions are shared across comparable baselines.

Use a regularized regression or a small tree-based model before training a large memory copilot. The direct model predicts paired gain \(\widehat g_\theta(x,a)\); a matched-capacity action-value model predicts \(\widehat\mu(x,a)\) and subtracts its no-transfer prediction. Both are credible estimators and must be compared. Since \(\mu(x,0)\) is common across actions, \(\arg\max_a[\mu(x,a)-\mu(x,0)]=\arg\max_a\mu(x,a)\). Thus the two parameterizations have the same optimal decision rule; a special algorithmic claim requires more than relabeling action values as gains. Choose the strongest transparent estimator as the final method. Cross-fitting and all preprocessing respect task/discovery ancestry groups.

Replicated paired outcomes provide noisy gain targets, not true individual effects. Store each arm's observations and variances. Use task-balanced regression with prespecified weighting; cap any variance-based weights so that artificially low empirical variance does not dominate training. Select learner complexity by held-out policy value rather than correlation alone.

The basic rule selects the highest predicted gain among feasible actions when it exceeds a calibrated threshold, otherwise choosing no transfer. The local gain model is a selection surrogate under standardized receiver resources. Record remaining resources after actual policy overhead; additional budget-conditioned training at fixed prefixes can improve the surrogate. Calibrate and evaluate the entire deployed policy at its common end-to-end cap rather than identify its value from local gains. Do not subtract an arbitrary cost penalty twice. A utility-minus-cost formulation requires a separately specified objective with meaningful units.

### 7.2 Abstention and uncertainty

Initially compare a mean-only selector against a small finite set of abstention thresholds. Select the threshold on independent calibration families using a declared tradeoff between gain, communication coverage, and downside outcomes. Retain the final selected policy unchanged for confirmation.

An ensemble may quantify instability, but its standard deviation is not automatically a confidence bound for conditional mean gain. Distinguish outcome randomness, estimation uncertainty, and model/domain shift. A conservative score is a heuristic until the final selected policy has appropriate independent evidence. High-confidence policy improvement is established methodology [R12], not a new contribution of adding an uncertainty multiplier.

Population improvement does not imply that every selected discovery helps. Report gain-versus-coverage curves and calibration bins using independent repeated outcomes. Claims about conditional no-harm require stronger assumptions than average calibration. The first paper should avoid claiming such a guarantee.

### 7.3 Training and deployment information boundary

Training may use controlled downstream outcomes on development tasks. At deployment the selector sees only the frozen candidate messages and allowed recipient state. It cannot run a with/without-message target continuation, consult hidden answers, inspect memory-role labels, or use a judge with privileged evaluator access.

Include a prompted recipient-conditioned utility judge with the same allowed inputs and online budget. An online intervention-based oracle can be a diagnostic, with all its costs shown, but cannot compete as if it were a deployable policy under the same information restrictions.

## 8. Two experiments with different identification

### Experiment A: isolated transfer and prospective policy evaluation

1. Construct and validate task families, independent split groups, allowed feedback, and sealed evaluators.
2. Generate donor findings and recipient checkpoints using frozen agents and visible development signals only. Freeze candidate views before observing their effects.
3. Replay every selected checkpoint across the relevant receivers and all primary message arms in fresh isolated workspaces. Randomize/block execution order and repeat sampled runs. Do not allow later external sharing.
4. Train selectors on training-family interventions, tune on separate development families, and calibrate thresholds on independent calibration families.
5. Freeze all selectors and compare them prospectively on untouched confirmation checkpoints. Each deployed selector chooses an action before outcomes exist. Counterfactual diagnostic forks remain inaccessible to it.
6. Cross sender/checkpoint states with receivers where the common harness supports valid replay; otherwise label the result as an end-to-end state-generation comparison. Preserve all siblings in one statistical/split group.

The one-discovery pilot tests representation and abstention. The required two-candidate main study tests which discovery to share. It is conditional on a fixed candidate-generation process; separately audit whether prefiltering removes useful candidates. A selector cannot recover a discovery never offered to it.

### Experiment B: randomized repeated-sharing teams

Freeze the learned router and compare whole isolated sessions assigned to independent work, the strongest practical sharing baseline, and learned sharing. Agents can exchange findings at a fixed schedule; the method initially sends at most one discovery to one recipient at each round. Use a fixed total team budget and task allocation. Do not retrain the router during confirmation.

For a team policy \(\Pi\), define

\[
 V_B^{\mathrm{team}}(\Pi)=\mathbb E[G(\text{team artifacts and outcomes under }\Pi)],
 \quad C_B(\Pi)=V_B^{\mathrm{team}}(\Pi)-V_B^{\mathrm{team}}(\Pi_{\mathrm{ind}}).
\]

Choose \(G\) before the experiment. For a shared research task, evaluate the final artifact selected or integrated using development feedback, including integration correctness. For a portfolio of separate tasks, use a declared weighted mean and report every task. Do not select the team winner using sealed test scores.

Interference within a team is allowed and is part of its policy effect. Prohibit cross-session memory/cache leakage and randomize policies at the team-session level. This follows the general need to define treatment groups when outcomes interfere [R13]. Local mean gains do not identify \(C_B\), and three agents within a session are not three independent policy trials.

The team allocator may rank recipient-specific predictions to choose one feasible edge, but this is a heuristic use of the local model. Its value must be established by Experiment B, without assuming additive message gains. Keep timing/topology fixed so that the experiment tests the selector rather than an entire newly tuned society.

## 9. Tasks, model coverage, and data construction

### 9.1 Primary domain and asset audit

Use iterative algorithm/program optimization as the first domain. Suitable families include data-structure choices under changing workload distributions, numerical routines with accuracy constraints, constrained scheduling/search, and program performance with memory/correctness limits. Tasks must offer multiple meaningful experimental decisions, not merely invite copying a final answer. Donor and recipient tasks should have related mechanisms but distinct solutions and sealed workloads.

Existing sources such as MLAgentBench, ScienceAgentBench, and the research tasks in Beyond Final Scores can supply task patterns and comparison cases [R08, R16-R17]. Reusing an existing task requires accessible assets, suitable rights, compatible environments, and an evaluator audit. New tasks must be labeled as original or adapted rather than an exact benchmark reproduction. Public task/code exposure creates contamination risk that cannot be eliminated by changing names.

Before model evaluation, require passing reference solutions, failing incomplete/invalid states, detection of controlled correctness mutations, and acceptance of valid alternative implementations. Have a human domain reviewer inspect representative tasks and disagreement cases. Track task defects and exclusions before confirmation. The benchmark audit literature provides a reason to test the evaluator rather than assume that agent failure establishes incompetence [R18].

The PDF's trading research loop can be an optional domain once its code, data rights, chronological splits, transaction costs, and evaluation records are audited. Do not use its final out-of-sample market period as repeated router-training feedback. It is not the default first domain because the current workspace does not supply those assets and market outcomes introduce additional identification issues.

### 9.2 Discovery sampling

Generate donor records through a fixed research procedure before target outcomes are examined. Sample both improvements and failures. Preserve source trajectories, original output, source checks, transformed views, and filtering decisions. Keep source success and reported confidence as observable features rather than replacing recipient outcomes with donor success labels.

Stratify a diagnostic set by applicable, conditionally applicable, redundant, and source-valid-but-recipient-inapplicable findings. Independently adjudicate those strata without consulting target treatment outcomes. Include cases where surface similarity is high but a workload or constraint changes applicability, and low-similarity cases sharing a mechanism. These contrasts test the proposed advantage without constructing every task to defeat similarity retrieval.

No oracle category labels enter deployed policies. A separate corruption stress test can alter evidence, scope, or authority, with all original versions preserved. Its results remain separate from natural transfer performance.

### 9.3 Leakage-resistant splits

Create training, tuning, calibration, and confirmation groups before constructing transfer pairs. All descendants of the same donor run/discovery, all message renderings, recipient checkpoints, repetitions, and sibling tasks/repositories belong to the same appropriate ancestry group. Because a donor-recipient graph can form a giant connected component, design disjoint task pools at the start rather than trying to split individual rows later.

Use three distinct generalization tests: new task families within the main domain; held-out receiver models or donor-receiver pairings; and an optional second domain. Keep a transfer-generation policy fixed within each declared test. If an unseen model requires re-calibration, report adapted performance separately from zero-shot transport. A test on one new domain supports that domain, not universal cross-field transfer.

### 9.4 Model and harness coverage

Use at least two provider families and an inspectable open-weight receiver if affordable. Select exact available model snapshots at implementation time from official provider documentation; the current proposal does not assume account access or fix a transient product alias. Prefer a shared tool harness and distinguish same-workspace receiver comparisons from native-harness comparisons.

Measure standalone recipient performance and use disjoint calibration tasks to build optional capability descriptors. State-only and task-only ablations use matched model capacity and label budgets. Hold out model identity/pairing to test whether the policy learned reusable state features or memorized provider labels. Do not require private chain-of-thought or weights from proprietary models.

## 10. Baselines and faithful comparisons

| Baseline | Purpose | Comparison requirement |
| --- | --- | --- |
| No transfer | Establishes the benefit of reading advice versus continuing independently | Spend available continuation budget productively; no artificial idle time |
| Always detailed / always procedural | Tests whether an adaptive selector beats a strong fixed representation | Same fidelity filters, candidate generation, and budget |
| Random admissible discovery/view | Measures selection value beyond arbitrary communication | Match packet lengths and selection frequency where relevant |
| Lexical/dense similarity | Tests standard relevance retrieval | Tune on development tasks; same candidate bank and optional abstention calibration |
| Prompted recipient-conditioned utility judge | Strong practical competitor using the same visible evidence | No hidden outcomes or gold memory labels; charge all judge calls |
| Generic action-value learner | Tests whether special causal-gain parameterization matters | Same features, function capacity, training interventions, and tuning effort |
| Recipient-agnostic utility learner | Tests the specific value of recipient conditioning | Same source/message features and matched model capacity |
| MCMA-based view/reuse selection | Compares learned abstraction with our selection objective | Use official assets where compatible; label an adapted variant and disclose changes |
| MemOp-based utility-supervised memory | Compares downstream-outcome training | Distinguish fixed-message selection from end-to-end memory generation; include training cost |
| SMV-inspired positive-message selector | Tests the older recipient-specific value-selection principle | Clearly label the LLM adaptation; do not claim it reproduces MARL latent-message training |
| CMI / direct intervention reference | Shows the value of privileged online outcome probes | Diagnostic/oracle-assisted only if target scores or role labels are needed; no deployment-equivalence claim |
| Feasible raw source evidence/lesson | Checks whether selection/compression loses useful evidence | Count retrieval and input costs; report context-limit infeasibility |

CICL-style decision-utility ranking and recipient-requested evidence are additional strong comparators if the pilot indicates they address the same selection bottleneck. BRIDGE and TRACE are appropriate validity/repair controls when those mechanisms are enabled, rather than automatic exact baselines for a different task. CoSIR provides relevant training precedent for recipient information and knowledge use [R09]; post-training entire agents answers a different frozen-agent question.

Implement the simple selectors first. Use verified official code when accessible and pin versions; otherwise distinguish an adaptation from an exact reproduction. A missing implementation does not justify quietly replacing a strong method with a weak proxy. Freeze the primary strongest practical baseline using tuning data before confirmation.

A hindsight action chosen by maximum observed test reward is upward biased. Use split repetitions to choose a diagnostic action and independently estimate its value, and label it a noisy hindsight reference rather than the true oracle upper bound. No hindsight score enters a deployed router.

## 11. Analysis and ablations

### 11.1 Primary and secondary endpoints

The primary contrast is final-budget policy value of the frozen learned selector versus the strongest practical baseline selected before confirmation, on the main unseen-family distribution. Report task-native scores and correctness-gated utility with paired confidence intervals. Define task/family weights before opening confirmation outcomes.

Secondary endpoints are comparison with independent work, correctness failures, budget exhaustion, communication coverage, average utility among selected messages, all-episode downside outcomes, online total cost, latency, and resource-quality frontiers. Report domain and receiver subgroups, with uncertainty, before broad aggregates. Use a limited hierarchical or multiplicity-adjusted secondary analysis.

Negative mean transfer means an expected paired contrast below a prespecified meaningful tolerance. Estimate this on a replicated diagnostic subset, preserving an inconclusive category. A negative single-run difference is only a sampled contrast. The probability of individual harm is not determined by marginal outcome means; do not infer it from them. Report observed policy failure rates and lower-tail utility directly.

### 11.2 Required ablations

| Mechanism question | Comparison | Necessary interpretation |
| --- | --- | --- |
| Recipient state | Full selector versus no-state, task-only, and shuffled-recipient selectors | Improvement must exceed capacity and label-budget explanations |
| Outcome supervision | Gain learner versus action-value learner and relevance-only predictor | Choose the stronger transparent estimator; beating similarity alone does not establish a new causal learning algorithm |
| Abstention | Always choose a message versus calibrated no-transfer option | Show gain and coverage; abstaining on everything is not success |
| Representation | Learned view versus each fixed view, plus length/content diagnostics | Separate faithful transformation from lost evidence and altered scope |
| Delayed credit | Short-horizon-trained versus final-horizon-trained selection, same final budget | Earlier and later gains are correlated repeated measures, not independent confirmations |
| Evidence quality | Natural applicable/inapplicable/redundant records; separate corruption cases | Do not substitute falsehood detection for genuine transfer prediction |
| Model transport | Seen-model versus held-out-receiver/pair tests | Separate generalization from target recalibration |
| Cost | Controlled receiver regime versus equal end-to-end budget | Gains can vanish when selection overhead displaces experimentation |
| Interaction | One message versus a small fixed two-message bundle set | Local rankings do not imply additive value |

For two fixed messages, an exploratory interaction contrast is

\[
 I(d_1,d_2)=\mathbb E[Y(d_1,d_2)-Y(d_1)-Y(d_2)+Y(0)].
\]

Estimate it through four isolated arms under a clearly declared resource convention. It describes a particular bundle and context distribution, not a general Shapley decomposition. Existing interaction-aware memory attribution is directly relevant [R07].

A separately budgeted mechanism-diagnostic subset bins independently predicted gains and compares them with replicated held-out average contrasts. It is distinct from calibration of complete deployed policies after their actual overhead. Also evaluate the policies selected by thresholds, because good global correlation can coexist with poor decisions near the send/no-send boundary. Freeze the number of bins and primary calibration summaries on development data.

### 11.3 Statistical units and failures

Use the highest justified independent task/repository/template or team group for resampling and inference, retaining nested checkpoints, receivers, and stochastic trials. Crossed donor and recipient dependencies require either disjoint design groups or an analysis that accounts for both; they cannot be removed by treating message rows as independent.

Randomize or block execution order across method, receiver, task, and time window to reduce service-load and API-drift confounding. Log versions and outages; apply prespecified retry rules to all methods. Keep timeouts, refusals, invalid artifacts, malformed packets, and budget exhaustion in the assigned-policy analysis. Administrative service failures and agent failures are separately counted under fixed rules.

For time-to-useful-progress, report attainment probability and fixed-horizon timing. Terminal failure is a competing event or nonattainment, not ordinary independent censoring. For subjective writing extensions, blind graders, validate model judges against human experts, and keep those results distinct from executable scores.

## 12. Feasibility, sample size, and costs

### 12.1 Bounded pilot

A first pilot uses 24 discovery/checkpoint units, two receiver configurations, three actions, and three repetitions: `24 × 2 × 3 × 3 = 432` receiver continuations. A length-matched unrelated-message control adds 144, for 576. Such a control may itself change attention; its inertness is not assumed. Earlier-budget measurements are prefixes of these same runs.

This pilot tests replay fidelity, evaluator integrity, message faithfulness, outcome variance, and practical routing headroom. It is not a powered test of generalization and cannot train a complex high-dimensional selector reliably. Candidate count remains one, while the two-candidate extension would require five actions per unit and 720 continuations at the same pilot dimensions before optional controls.

### 12.2 Confirmation planning

For independent paired cluster-level differences with pilot standard deviation \(s_D\), a rough planning calculation is

\[
 n\approx (z_{1-\alpha_*/2}+z_{1-\beta})^2s_D^2/\delta_{\min}^2.
\]

Here \(\delta_{\min}\) is a prespecified practical effect, \(1-\beta\) power, and \(\alpha_*\) the level for the primary contrast. This approximation must be checked against clustered/paired simulation and the actual score distribution. Repeated seeds reduce within-task noise but do not create new independent task families.

For illustration only, \(s_D=0.20\), \(\delta_{\min}=0.03\), 80% power, and one two-sided 5% primary test give approximately 349 independent paired units before additional dependence or multiplicity adjustments. This is not an estimate of our actual required sample, because no pilot variance exists yet. With many sibling tasks from few repositories, hundreds of rows may still provide few independent groups.

A construction-sized budget illustration is:

| Phase | Illustrative count | Receiver continuations |
| --- | --- | --- |
| Pilot with extra control | As above | 576 |
| Training/tuning label collection | 240 checkpoints, two receivers, five actions, two repeats; ancestry groups separated for tuning | 4,800 |
| Independent calibration | 60 checkpoints, two receivers, five prespecified complete deployed threshold policies, three repeats | 1,800 |
| Primary prospective confirmation | n independent groups with one canonical checkpoint, two receivers, three policies, three repeats | 18n |
| Additional gain-calibration forks, domain, team, and bundle studies | Sized separately after core decisions | Additional |

Thus the illustrative core is `7,176 + 18n` continuations, or 13,458 if the example n were 349. Training uses two candidates and five action arms. Calibration runs five complete candidate policies under the end-to-end cap, rather than treating standardized action forks as deployment-policy calibration. The pilot uses one candidate and its additional control; separate fixed-action gain-calibration diagnostics cost additional runs. Feasibility of that many independent groups must be established; the count is not a commitment to an available corpus. If the budget supports only a smaller confirmatory study, increase the minimum detectable effect or narrow the claim rather than imply the same precision.

To expose cost sensitivity without asserting current provider prices: an assumed average continuation cost of $0.25, $1, or $3 would make 13,458 continuations cost approximately $3,365, $13,458, or $40,374 before donor generation, tool compute, evaluator runs, storage, and human review. These are hypothetical unit costs, not quotes. Actual cost requires pilot telemetry and current provider terms.

Offline label-generation and training expense is reported separately from per-deployment inference. A learned router's amortized cost depends on how often it is reused; show the reuse count and an equal-total-lifetime-cost comparison. Do not call expensive labels free merely because deployment avoids them. Prioritize additional independent task groups over exhaustive parameter grids.

No paid model calls or experiment batches are authorized by this planning document alone. Execution requires a concrete resource allocation and bounded run manifest under the project's normal permissions.

## 13. Formal checks supporting the design

The following are standard elementary consequences of the setup, not proposed new theoretical contributions. They clarify what our empirical claims would require.

### 13.1 Replicated fork estimates

For a fixed complete state \(S=s\) and message action \(a\), suppose paired outcomes \((Y_r^a,Y_r^0)\) have the correct intervention marginals, finite variances, and independent repetitions. Then

\[
 \widehat\tau_R(s,a)=R^{-1}\sum_{r=1}^R(Y_r^a-Y_r^0)
\]

is unbiased for the full-state mean contrast \(\tau(s,a)\), and

\[
 \operatorname{Var}(\widehat\tau_R)
 =[\operatorname{Var}(Y^a)+\operatorname{Var}(Y^0)-2\operatorname{Cov}(Y^a,Y^0)]/R.
\]

Linearity of expectation proves the first statement. Independence across repetitions and the variance of a difference prove the second. Learning \(g_B(x,a)\) pools such full-state contrasts over states sharing observed features; a single fork is not its ground truth. Common random numbers help only when they create positive covariance, and an API seed does not guarantee matched internal random events.

### 13.2 Finite-action prediction error

Suppose the expected decision value \(v(x,a)\) has baseline \(v(x,0)=0\), and simultaneously over feasible actions \(|\widehat v(x,a)-v(x,a)|\le\epsilon\). Let \(a^*\) maximize true value and \(\widehat a\) maximize predicted value. Then

\[
 v(x,a^*)-v(x,\widehat a)
 \le [v(x,a^*)-\widehat v(x,a^*)]+[\widehat v(x,\widehat a)-v(x,\widehat a)]
 \le 2\epsilon.
\]

The first inequality uses the maximizing property of \(\widehat a\). If we send only when a valid simultaneous lower bound is positive, the chosen action has nonnegative expected value on that coverage event. This conclusion assumes the bound; ensemble spread, average predictive accuracy, or marginal intervals do not establish it, particularly after selecting the maximum or changing domains. A larger theorem is unnecessary unless the project derives and verifies something stronger.

### 13.3 Partial-action logs, only if needed

Full-action forks are the preferred transparent initial design. If cost later requires sampling actions, log known random propensities with positive support. For a fixed one-step policy, a standard cross-fitted doubly robust estimator is

\[
 \widehat V_{DR}(\pi)=\frac1n\sum_i\left[
 \sum_a\pi(a\mid X_i)\widehat m^{-i}(X_i,a)
 +\frac{\pi(A_i\mid X_i)}{p_i(A_i\mid X_i)}
 (Y_i-\widehat m^{-i}(X_i,A_i))\right].
\]

Use independent group folds and diagnose weight concentration/support. This estimates standardized one-step value under the shared action-resource convention and is established methodology [R11]. Policy-specific deployment overhead requires whole-policy logging or explicit residual-budget conditioning. Static logs do not identify outcomes for unseen message versions or arbitrary adaptive team policies. Prospective confirmation remains necessary.

## 14. Implementation and reproducibility plan

The minimal harness needs provider adapters, a bounded research loop, immutable checkpoint manifests, an evidence/view generator, selectors, isolated execution, a sealed evaluator, and append-only telemetry. Files plus a small state store are adequate initially. Existing agent SDKs or LangGraph may supply execution and persistence; A2A/MCP can supply interoperability later. Their use is not the scientific contribution.

```mermaid
flowchart LR
    D[Donor experiment and evidence] --> M[Fixed discovery views]
    S[Recipient checkpoint and allowed state] --> F[Randomized offline forks]
    M --> F
    F --> E[Sealed training outcomes]
    E --> L[Offline selector learning]
    L --> P[Frozen deployed selector]
    S --> P
    M --> P
    P --> C[One chosen message or no transfer]
    C --> R[Bounded recipient research]
    R --> T[Sealed prospective evaluation]
```

The arrows into offline learning do not exist at deployment. Confirmation outcomes are withheld from all selector updates until the prespecified analysis is complete.

Each run records task/discovery lineage, split group, source evidence, model/API versions, prompts, visible state, action probabilities, packet contents/hashes, permissions, artifact revisions, per-call usage, tool compute, selected incumbent, evaluator outputs, and failures. Record truncation and inaccessible references. Store evaluator labels separately from agent-visible paths and enforce this boundary in sandbox configuration.

Before the pilot, test snapshot equivalence and isolation, resource enforcement, fidelity filtering, evaluator blindness, and correct scoring of failures. During implementation, add checks for actual invariants and known failures rather than tests that simply mirror helper functions.

All raw, intermediate, cached, generated, ignored, and failed artifacts are preserved. Never delete or overwrite a checkpoint or result to rerun an experiment. Use new run IDs and versioned paths; record locations of restricted data excluded from Git. Preserve task-state copies and original PDFs even if a framework's cleanup examples suggest otherwise.

## 15. Work packages and decision gates

| Stage | Deliverable | Gate before proceeding |
| --- | --- | --- |
| 1. Prior-art and asset audit | Mechanism/access matrix, inspectable task assets, fixed scientific object | No unresolved exact-method overlap or unavailable essential evaluator |
| 2. Harness and task validation | Replay/isolation checks, sealed tests, fidelity audit, cost telemetry | Reproducible initial states and valid reference/negative controls |
| 3. Pilot | Estimated noise, actual costs, representation quality, policy headroom | Effects or an explanatory failure robust enough to justify further labels |
| 4. Data and learning | Ancestry-safe splits, transparent learners, strong baselines | Recipient features and outcome supervision offer held-out decision value |
| 5. Locked confirmation | Frozen policy/baseline, preregistered analysis, independent task groups | Main matched-budget claim supported with useful uncertainty |
| 6. Scope validation | Second domain/model shift and randomized team sessions | Additional claims supported; otherwise keep them out of the headline |
| 7. Manuscript and release | Reproducible results, artifact statement, failure cases, source-checked related work | Every claim linked to evidence and data-preservation/access rules honored |

An indicative schedule is roughly 8-12 weeks after essential assets and compute become available, with task validation and data collection dominating uncertainty. This is a planning assumption, not a deadline promise. The immediate next action is the asset/harness audit, followed by the bounded pilot rather than large-scale training.

Stop or pivot if a strong fixed policy leaves little replicable headroom, replay fails, abstraction predominantly corrupts evidence, gains vanish with cost accounting, or no transparent outcome-supervised selector improves on strong practical retrieval/utility-judge policies. Parity between gain and generic action-value learners limits algorithmic novelty but does not invalidate an empirical policy-learning result. If only familiar receivers benefit, limit the generalization claim. If the best finding is a transport failure or effect-predictability limit, build the paper around that measured boundary and compare against existing audits rather than presenting a successful router.

## 16. Paper structure and required evidence

| Paper section | Main content | Evidence it must have |
| --- | --- | --- |
| Abstract and introduction | Recipient-specific discovery value as the problem; one precise contribution | A completed main comparison, with actual effect and uncertainty before result wording |
| Related work | Message-value learning, teaching, causal memory, abstraction, research reuse, handoffs | Exact differences from the closest methods and faithful baseline treatment |
| Setup | State, actions, budgets, utility, isolation, information boundaries | Executable manifests and independent split/evaluator audits |
| Method | Transparent offline selector and calibrated abstention | Matched-capacity learners and no future-label access |
| Main experiments | Prospective policy value and full resource costs | Untouched families, repetitions, paired/group uncertainty |
| Mechanism and scope | Recipient ablations, representation fidelity, delayed value, transport | Prespecified controls and qualified claims |
| Team study and limitations | Interacting policies and failures | Session-level assignment and honest external-validity limits |

Planned figures are a checkpoint/intervention diagram, gain-versus-similarity plots stratified by recipient state, policy value against total cost, benefit-versus-coverage curves, and short-to-long budget trajectories. A main table should report the preselected baseline and learned policy on held-out families; ablations and model-pair results follow. These are planned outputs, not empty result tables implying that experiments have been run.

A proposal-stage abstract is:

> Research agents can exchange findings that are relevant in topic yet unhelpful in context. We propose to study discovery selection through controlled interventions on frozen recipient checkpoints, measuring the sealed performance of development-selected artifacts under fixed resource limits. An offline-trained policy will use recipient state to choose a discovery representation or abstain, without access to future target outcomes. Prospective evaluations against outcome-aware alternatives and separately randomized team sessions will determine when this selection improves research and when transfer estimates fail to generalize.

The final abstract must be rewritten around measured results. The proposal aims at the soundness, significance, originality, and reproducibility described in official ICML guidance [R19]; it is not a claim that implementation or acceptance is already secured.

## 17. Reference and evidence map

The original review supplies broader background. The following primary sources are particularly relevant to this narrower proposal; links and relevant portions were checked on 11 November 2026. Closest mechanisms received methods-level inspection; publications were not independently reproduced. Preprints and working papers retain that status unless the source establishes a venue. Public access does not establish unrestricted artifact reuse.

| ID | Primary source | Role in this proposal |
| --- | --- | --- |
| R01 | Xue et al. (IJCAI 2022), [Efficient Multi-Agent Communication via Shapley Message Value](https://ijcai.org/proceedings/2022/82) | Learned recipient-specific message contribution and positive-value querying |
| R02 | Omidshafiei et al. (AAAI 2019), [Learning to Teach in Cooperative Multiagent Reinforcement Learning](https://arxiv.org/abs/1805.07830) | Learned peer advice and learning-related benefits |
| R03 | Liang et al. (Findings ACL 2026), [Learning How to Remember: A Meta-Cognitive Management Method for Structured and Transferable Agent Memory](https://aclanthology.org/2026.findings-acl.1535/), [official code](https://github.com/LiangThree/MCMA) | Learned abstraction; published transfer results; manual level-selection limitation |
| R04 | Srivastava (2026), [Causal Intervention-Based Memory Selection for Long-Horizon LLM Agents](https://arxiv.org/html/2605.17641v1) | Direct causal-memory-selection precedent; inspect deployment label access |
| R05 | Guo et al. (2026), [Enhancing Software Engineering Through Closed-Loop Memory Optimization](https://arxiv.org/html/2606.05646v2), [project](https://xhguo7.github.io/MemOp/) | Downstream utility as a memory training signal; broad transfer comparisons |
| R06 | Guan et al. (2026), [Decision-Aware Memory Cards: Counterfactual-Inspired Context Selection and Compression for Tool-Using LLM Agents](https://arxiv.org/html/2606.08151v1) | Utility-inspired ranking and bounded representation, distinct from randomized identification |
| R07 | Yang et al. (2026), [MeClear: Cooperative Game-Theoretic Attribution and Risk-Aware Memory Clearance for Long-Horizon LLM Agents](https://arxiv.org/html/2609.09115v1) | Nonadditive harmful-memory attribution |
| R08 | Li et al. (2026), [Beyond Final Scores: A Systematic Evaluation of Agents for Long-Horizon AI Research and Development](https://arxiv.org/html/2608.13417v1) | Research continuation, lesson form/source, and outcome/process measurement |
| R09 | Chen et al. (2026), [Training LLMs for Multi-Agent Collaboration with Verifiable Information Rewards](https://arxiv.org/abs/2610.17893) | CoSIR and recipient information/knowledge-use rewards |
| R10 | Su et al. (2026), [BRIDGE](https://arxiv.org/html/2610.17805v1); Xiong et al. (2026), [TRACE](https://arxiv.org/html/2609.33517v1) | Existing repair gates, provenance, applicability, and bounded evidence |
| R11 | Dudik, Langford, and Li (ICML 2011), [Doubly Robust Policy Evaluation and Learning](https://arxiv.org/abs/1103.4601) | Established one-step partial-feedback policy evaluation |
| R12 | Thomas, Theocharous, and Ghavamzadeh (ICML 2015), [High Confidence Policy Improvement](https://proceedings.mlr.press/v37/thomas15.html) | Prior art for population-level policy-improvement guarantees |
| R13 | Hudgens and Halloran (2008), [Toward Causal Inference With Interference](https://pmc.ncbi.nlm.nih.gov/articles/PMC2600548/) | Distinguishing within-team interference from independent group treatment |
| R14 | Jaques et al. (ICML 2019), [Social Influence as Intrinsic Motivation for Multi-Agent Deep Reinforcement Learning](https://proceedings.mlr.press/v97/jaques19a.html) | Counterfactual influence differs from beneficial downstream outcomes |
| R15 | Vanneste et al. (2025), [Learning to communicate using a communication critic and counterfactual reasoning](https://link.springer.com/article/10.1007/s00521-024-10598-0) | Counterfactual communication advantage already targets performance benefit |
| R16 | Huang et al. (2023), [MLAgentBench: Evaluating Language Agents on Machine Learning Experimentation](https://arxiv.org/abs/2310.03302) | Bounded experimentation substrate; asset compatibility must be checked |
| R17 | [ScienceAgentBench](https://arxiv.org/abs/2410.05080) (2024 preprint; ICLR 2025), [official repository](https://github.com/OSU-NLP-Group/ScienceAgentBench) | Expert-validated scientific programming tasks and executed outputs |
| R18 | Tu et al. (2026), [Who Guards the Benchmarks? Automated Auditing of LLM Agent Benchmarks](https://arxiv.org/abs/2604.24955) | Evaluator and task-integrity audit motivation; detailed reuse needs full-method review |
| R19 | [ICML 2026 reviewer instructions](https://icml.cc/Conferences/2026/ReviewerInstructions) | Reference for scientific quality, not future submission deadlines |
| R20 | Ganz et al. (2026), [The Handoff Tax](https://arxiv.org/html/2608.24358v1); Banerjee and Chadha (Findings EMNLP 2026), [Routed Graph Handoff](https://aclanthology.org/2026.findings-emnlp.2008/) | Receiver-dependent continuation and adaptive message formats |
| R21 | Sun et al. (2026), [When "Must" Becomes "Maybe"](https://arxiv.org/abs/2608.24569); Wang et al. (2026), [Facts Without Rules](https://arxiv.org/abs/2608.29028); Chu (2026), [When Do Summaries Become Instructions?](https://arxiv.org/abs/2611.06545) | Constraint force, scope preservation, and unsupported authority; initially abstract-level checks |

A further close working paper is Rocchi's [Does Memory Credit Travel? Paired Factorial Audits of LLM-Agent Memory](https://www.researchgate.net/publication/410728074_Does_Memory_Credit_Travel_Paired_Factorial_Audits_of_LLM-Agent_Memory) (author-uploaded July 2026 working paper). It explicitly studies fixed-entry memory credit, bank interactions, and receiver transport; its inspected controller test does not establish useful routing. It rules out a broad first-receiver-dependent-effect claim. Treat its publication status and artifacts separately from peer-reviewed sources.

Open-access papers, accessible code, and runnable licensed environments are distinct. MCMA and CMI link public repositories, MemOp links a project, and several domain tasks require separate assets. Before implementation, pin each dependency and license and record actual access; this proposal does not assert that all baselines are installed or runnable here.

## 18. Decisions still needed before execution

The proposal fixes the scientific design while leaving operational choices explicit: the actual research-loop implementation if it exists elsewhere; available API/model accounts; a spending and tool-compute cap; the first audited task corpus; a reviewer for task/message validity; and the target submission year. These choices determine scale and implementation details. They do not justify changing confirmation rules after seeing results.

The supplied PDF, existing literature review, project instructions, extracted text, and working drafts remain preserved. Source extraction and draft versions are under `/private/tmp/icml-proposal-20261111-4fvtf4t0/`; the original PDF remains at `/Users/dhruvkohli/Desktop/causal_knowledge_routing_chat_answer.pdf`. New proposal files do not overwrite the earlier project record.
