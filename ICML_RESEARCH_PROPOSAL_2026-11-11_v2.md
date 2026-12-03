# Learning when shared discoveries help research agents

## Full research proposal

**Version:** 2, 11 November 2026. **Stage:** controlled extension of the authors' existing island research; the new shared-versus-solo fork experiments have not been run. **Target:** a future ICML submission; year and deadline remain to be selected. **Inputs:** [assessment of the current approach](CURRENT_APPROACH_REVIEW_2026-11-11.md), [project literature review](LITERATURE_REVIEW.md), the supplied seven-page causal knowledge routing proposal, and the authors' island infrastructure. This version supersedes [the earlier proposal](ICML_RESEARCH_PROPOSAL_2026-11-11.md) for experiment planning.

### Proposal in one paragraph

We will study whether the downstream value of a research discovery can be predicted from its content, representation, and the receiving agent's observable state. The first experiments will instrument our execution-research islands at message-exchange boundaries. Immediately before delivery, two restored copies of the same recipient will continue with and without the frozen peer information. A paired score difference will measure improvement attributable to that exchange. We will then compare complete sharing and never-sharing island teams, preserving the distinction between a single-message effect and repeated cooperation. A small offline-trained selector will then choose whether and how to share without querying future target outcomes. The decisive test is prospective improvement over strong retrieval, prompted utility, and outcome-supervised baselines on unseen task families. A separate experiment will randomize complete teams to sharing policies to determine whether local gains survive repeated interaction. Cross-model and longer-horizon analyses will establish the limits of the findings rather than assume universal transferability.

## 1. Scientific objective and scope

The primary question is:

> Can a recipient-conditioned policy learned from controlled research continuations choose useful discoveries and representations more effectively than strong practical alternatives, under the same total resource limit?

The first paper studies lateral experience transfer: one research agent offers a discovery to another agent that continues its own work. The recipient does not inherit ownership of the donor's task. Sequential ownership handoffs remain relevant to infrastructure and adjacent literature, but they are a different intervention.

The object called a discovery is an evidence-bearing research record, not necessarily a new scientific contribution. It can describe a measured improvement, an unsuccessful approach, an implementation invariant, or a condition under which a technique fails. The study assesses research-task performance, not autonomous production of scientifically novel ideas.

The core scope is one bounded transfer decision at a fixed checkpoint. We will freeze task agents, tools, representation prompts, and candidate generation while learning only the selector. We will defer online policy adaptation, learned team topology, unrestricted message generation, and continuous abstraction control. A second executed domain and a repeated-sharing team study provide external and operational validation after the local study succeeds.

### Existing island infrastructure

Our starting system has AFG, PTG, and VRS populations, four generations of two research loops, and migration after loops 2, 4, and 6. The shared loop proposes and codes a strategy change, backtests it, and uses local feedback; the reported workflow versions completed work and archives results, with heavier jobs delegated to a runner. The original migration copies selected strategies. Its reported before/after trajectories lack a never-migrate control, so they motivate the new design without identifying a communication effect.

The execution islands are now the primary infrastructure and application. The public description establishes the design; repository paths, archive access, the exact migration payload, simulator entry points, and checkpoint facilities still need inspection. We reuse our own architecture without treating it as external novelty evidence or requiring a formal external citation. Program optimization, ML experimentation, and writing remain possible external-validity domains.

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
| Q0. Exchanging peer information improves continued research | Matched shared/solo forks and separately randomized never-migrate versus scheduled-sharing teams | No useful paired or policy-level gain at matched resources |
| Q1. Recipient state carries decision-relevant information beyond topical similarity | Compare full-state selection with task-only, state-removed, and recipient-permuted models trained on the same data | No held-out policy-value difference beyond noise or capacity effects |
| Q2. Representation choice can improve transfer while preserving evidence and scope | Compare fixed views, a learned view selector, and a length-controlled representation diagnostic | Gains are fully explained by length, missing caveats, or generation errors |
| Q3. Offline intervention supervision improves prospective decisions | Compare the strongest transparent outcome-supervised selector with relevance and prompted-utility alternatives; compare gain/action-value parameterizations separately | No useful held-out advantage over the strongest practical non-outcome-supervised baseline |
| Q4. Some useful effects require a longer continuation | Train otherwise matched selectors on short versus primary-horizon outcomes and evaluate both at the primary budget | No added value at the final budget, or apparent gains come only from extra calls |
| Q5. Estimated usefulness transports beyond familiar recipients | Prespecified unseen-family and held-out-model/pair evaluations | Benefit is limited to training families or known model IDs |
| Q6. Local gains remain useful in interacting teams | Randomize whole isolated teams to sharing policies | Local gains vanish, reverse, or fail to improve the selected/integrated team artifact |

Q0 first establishes whether information sharing itself helps in this infrastructure. Q1 and Q3 then support the core learned-method claim. Q2 and Q4 are mechanism analyses; claims about abstraction and delayed benefit are retained only if those tests support them. Q5 must be separated into task-family shift, receiver-model shift, and domain shift. Q6 supports deployment relevance and cannot be inferred from Q1-Q5.

## 4. Formal problem and causal interpretation

### 4.1 Observable state and actions

Let \(i\) index a recipient-checkpoint unit with a frozen donor-discovery candidate set. A checkpoint records the recipient's task, visible transcript, immutable code/data/tool-state manifest, tool schemas and permissions, exact receiver model configuration, allowed development feedback, and remaining resource budget. All versions of a candidate message are generated before assigning intervention outcomes.

Let \(S_i\) denote that complete replay state and \(X_i=\phi(S_i,\mathcal D_i)\) the observable features available to the selector, including a fixed candidate set \(\mathcal D_i\). Hidden evaluator state and private model internals are excluded. The selector's features need not be sufficient for every effect modifier; estimating an average conditional on \(X_i\) does not imply exact knowledge of each full-state effect.

The subsequent directional representation measurement study uses one candidate discovery \(d_i\) and the finite action set

\[
\mathcal A_i=\{0,(d_i,\mathrm{detail}),(d_i,\mathrm{procedure})\}.
\]

Action \(0\) sends no discovery. Both message views have explicit evidence and applicability fields. If the pilot establishes signal, primary discovery-selection confirmation must use at least two candidates. The prespecified two-candidate action set is \(\{0\}\cup\{(d,v):d\in\mathcal D_i,v\in\{\mathrm{detail},\mathrm{procedure}\}\}\). It still sends at most one discovery. If resources only support the one-candidate study, narrow the paper to acceptance and representation selection, without claiming discovery ranking. Choosing among bundles is a separate problem.

The other two islands supply two natural donor candidates for a recipient in the router study. Define each candidate from a donor's development-selected incumbent and evidence at the checkpoint; the choice of donor and the detailed/procedural view yields five actions including no transfer. Native migration of multiple strategies is a separate baseline, not silently approximated by this one-message action set.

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

### 4.4 Paired sharing gain and agent improvement

Let \(Q_{itr}^{w}(h;B)\) be a higher-is-better native score for recipient checkpoint \(i\), exchange boundary \(t\), repetition \(r\), continuation horizon \(h\), and arm \(w\in\{\mathrm{shared},\mathrm{solo}\}\). Score the artifact selected using development feedback, on the same sealed task scenarios. Let \(q_{it}^{\mathrm{pre}}\) be the common starting artifact's score.

Define progress in each arm and the paired sharing contrast:

\[
 P_{itr}^{w}=Q_{itr}^{w}-q_{it}^{\mathrm{pre}},\qquad
 D_{itr}=P_{itr}^{\mathrm{shared}}-P_{itr}^{\mathrm{solo}}
 =Q_{itr}^{\mathrm{shared}}-Q_{itr}^{\mathrm{solo}}.
\]

For prespecified weights \(w_{it}\ge0\) summing to one over checkpoint groups, report paired sharing gain

\[
 \widehat{\mathrm{PSG}}(h;B)=\sum_{i,t}w_{it}\frac1R\sum_{r=1}^{R}D_{itr}(h;B).
\]

This is the finite-sample counterpart of the local transfer effect in Section 4.2, not a new causal-identification technique. Positive values favor sharing, negative values favor solo continuation, and values near zero indicate little detected mean gain at the specified horizon. Report both arm scores, both progress scores, native-unit gain, uncertainty, and the number of independent source groups. End-minus-start progress by itself cannot attribute improvement to communication; the paired contrast removes progress that also occurs solo.

For a lower-is-better cost \(C\), use \(Q=-C\), so \(D=C^{\mathrm{solo}}-C^{\mathrm{shared}}\). Do not divide by base PnL or solo improvement when it can be zero or negative. Optional normalization uses a positive, development-fixed scale, with native scores retained. The same starting score cancels algebraically, so this does not require an observational difference-in-differences parallel-trends assumption.

The primary two-agent comparison evaluates a prespecified team score \(T^w=G(Q_A^w,Q_B^w)\), giving \(\Delta_{\mathrm{pair}}=\mathbb E[T^{\mathrm{shared}}-T^{\mathrm{solo}}]\). For separate tasks, use fixed task weights and report each agent's result. For one shared deliverable, score the development-selected or integrated artifact and charge integration costs. Do not choose the better agent by inspecting hidden test scores.

## 5. Research utility without hidden-evaluation leakage

Agents need feedback for research. They will receive visible correctness checks, development workloads, and training/validation scores appropriate to the task. They will use only those signals to select their incumbent artifact. A separate evaluator scores that incumbent on sealed correctness/workload data at prespecified resource checkpoints and never returns those scores to the researchers or router.

The primary endpoint is sealed quality of the development-selected artifact at the final budget. The maximum hidden score across all intermediate artifacts is an oracle diagnostic and cannot be the primary result. Analysts also keep confirmation results sealed until policies, thresholds, and primary analyses are frozen.

| Domain | Allowed research feedback | Sealed primary outcome | Additional controls |
| --- | --- | --- | --- |
| Execution research, primary | Development backtests and permitted market/order scenarios | Audited execution objective on unused chronological scenarios | Same parent orders, fill/inventory constraints, cost model, data vintage, and market paths across paired arms |
| Algorithm/program optimization, external validation | Visible unit tests and development timing workloads | Correctness-gated performance on held-out inputs/workload sizes | Fixed hardware, warm-up rules, repeated timings, memory limits, valid alternative implementations |
| Small-scale ML experimentation | Training data and permitted validation metrics | Test performance of the validation-selected model/configuration | Dataset-family splits, fixed training compute, repeated training seeds, no test-label access |
| Grounded writing, optional extension | Frozen source corpus and visible task requirements | Blinded claim-support, requirement, and substantive-analysis rubrics | Independent human audit and citation checking; report separately from executable tasks |

For a higher-is-better task score \(s_k\), a bounded utility can be defined as

\[
 U_k=\mathbf 1\{\text{required correctness checks pass}\}\,
 \operatorname{clip}\!\left(\frac{s_k-\ell_k}{u_k-\ell_k},0,1\right),
 \quad u_k>\ell_k.
\]

The anchors \(\ell_k,u_k\) are fixed from development-only references before confirmation. Also report native scores, correctness failures, and saturation counts, because clipping can conceal meaningful differences. Domain averages remain separate; a prespecified aggregate is a reporting convention, not evidence that normalized speed and predictive accuracy have equal substantive value.

For execution experiments, freeze one primary objective after auditing the backtester and before collecting transfer labels. Prefer completion-gated net implementation shortfall in basis points when the simulator supports it. For a parent order of side \(\epsilon\in\{+1\text{ buy},-1\text{ sell}\}\), fixed quantity \(q\), and arrival benchmark \(p_0\), a consistent accounting convention is

\[
 C_{\mathrm{bps}}=10^4\frac{\epsilon(\sum_\ell q_\ell p_\ell-qp_0)+\mathrm{fees}}{qp_0},
 \qquad \sum_\ell q_\ell=q.
\]

Fill prices include the declared spread, slippage, and impact model. Residual quantity receives a prespecified terminal completion fill or a disclosed penalty and constraint failure; dropping unfilled quantity is not permitted. Rebates, costs, and benchmarks have fixed sign conventions. If the available simulator only supports a defensible net-PnL objective, use that native score under identical order/exposure/completion constraints instead and register the choice in advance. Do not call changes in directional risk or reduced trading quantity better execution. Report cost/PnL in native units, fill rate, terminal inventory, and violations; Sharpe is secondary with its frequency and annualization defined.

The already published March 26-April 6, 2026 window is historical reproduction evidence for this project, not untouched confirmation for the updated study. Reserve unused chronological development/calibration/confirmation blocks, with point-in-time data and purging/embargo where labels or order horizons overlap. Model seeds do not create independent market histories. Paired arms should use identical exogenous order/market scenarios, but each retains its own endogenous inventory and modeled impact state.

Earlier resource checkpoints allow outcome curves without additional agent runs. A selector trained on immediate outcomes can be compared with one trained on final-budget outcomes while holding the final evaluation budget constant. This is the direct test for useful delayed credit.

## 6. Discoveries and representation fidelity

First audit what the existing migration actually transfers. Treat a written report, an evidence-backed lesson, source-code access, a strategy seed added to the candidate pool, and replacement of the incumbent as different interventions. The initial migration/no-migration replication uses the native payload and its original development-only selection rule. Text-only lessons and the learned router form controlled comparisons. Version every transferred artifact and freeze its contents before either recipient sees it. Represent incumbent replacement by selecting a new versioned candidate rather than overwriting an old artifact. Cross-template code must satisfy the common strategy interface; compilation/integration failures remain observed outcomes rather than being silently removed using target scores.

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

## 8. Island experiments and pre-exchange cloning

### 8.1 Shared versus solo: the primary two-agent experiment

Choose a prespecified pair of islands/agents and run the common research prefix to an exchange boundary. The first boundary supplies the cleanest initial comparison. Select donors using development results, prepare outgoing payloads, and freeze both before any message delivery or recipient-outcome measurement. Snapshot the pair immediately before sending.

| World | Agent A receives | Agent B receives | Subsequent communication |
| --- | --- | --- | --- |
| Solo control | No peer payload | No peer payload | Disabled |
| Shared treatment | Frozen payload from B | Frozen payload from A | Disabled |

```mermaid
flowchart LR
    S[Freeze state immediately before delivery] --> C[Restore solo control]
    S --> T[Restore sharing treatment]
    M[Frozen peer payload] --> T
    C --> CS[Continue with no peer information]
    T --> TS[Continue with shared information]
    CS --> E[Same horizon and sealed evaluation]
    TS --> E
    E --> D[Paired shared minus solo score]
```

Restore both agents into both worlds with the same restart procedure. Each continues its own research with matched model settings, tool access, market/order scenarios, feedback, and declared resource convention. Sharing is optional evidence unless the registered treatment is native strategy migration; it is not a transfer of ownership. At the prespecified horizon, evaluate each development-selected artifact and the declared team score. Their paired differences estimate Section 4.4's sharing gain.

For the clean directional experiment, continue two copies of A with and without B's frozen payload, leaving the donor fixed. B need not keep running. Reverse roles to estimate the other direction. These receiver forks supply local effect labels for the router. Comparing two unrelated complete agent runs would be weaker because their starting histories and selected discoveries could differ.

### 8.2 Practical checkpoint and clone mechanism

Instrument the runner just before its migration-delivery operation:

1. Pause delivery and complete or consistently record pending tool jobs. Save the donor payload IDs and immutable hashes, selected incumbents, and development-only selection decisions.
2. Save the recipient's exact visible transcript, system/task instructions, local notes, repository revision and uncommitted changes, working files, environment/data versions, tool/service state, permissions, model parameters, and remaining counters. Save accessible RNG states; record clock and market-scenario references where relevant.
3. Create new isolated workspaces and state-store namespaces from the same snapshot. Give shared and solo arms identical copies of the recipient's prior knowledge. The solo arm must not access the peer payload through a shared directory, retrieval index, cache, source-control branch, or progress file.
4. Restore both arms identically. Deliver the frozen peer information only to treatment; make no additional prompt change advertising which arm it is. Log delivery and all subsequent visible actions.
5. Run bounded continuations, write each candidate and result to a new version, select incumbents using development feedback, and score privately. Archive both successes and failures with links to the parent checkpoint.

For stateless model APIs, cloning means replaying the same visible message history and accessible tool state into new runs with the same model configuration. It does not promise access to hidden caches, private reasoning, or identical stochastic outputs. If an opaque session cannot be faithfully resumed, mark it non-forkable or use a documented replay approximation and test its effect. API seeds alone do not establish exact coupled randomness.

An uninterrupted no-sharing continuation is an additional restart diagnostic. Compare it with a restored no-sharing continuation to assess reset/replay effects. The primary treatment and control still both restart, so a treatment advantage cannot be attributed merely to keeping its original session alive. Matching files and visible histories can be verified exactly; matching stochastic continuation behavior requires repeated checks and does not establish identical private states.

Do not recursively fork every experimental descendant. Choose checkpoint locations from registered reference source runs, freeze them once, and evaluate bounded siblings. Keep descendants, directions, and repeated checkpoints together in split groups and clustered analyses. Counterfactual branches cannot send discoveries back to the source trajectory or each other.

### 8.3 Which direction helps: optional four-world diagnostic

Let \(u\) enable \(A\to B\) and \(v\) enable \(B\to A\). Restore the same pair into worlds \(00,10,01,11\), freezing both messages before either direction is delivered. Let \(T_{uv}\) denote expected team score.

\[
 \Delta_{\mathrm{bilateral}}=T_{11}-T_{00},\quad
 \Delta_{A\to B\mid v=0}=T_{10}-T_{00},\quad
 \Delta_{B\to A\mid u=0}=T_{01}-T_{00}.
\]

An exploratory interaction is \(I=T_{11}-T_{10}-T_{01}+T_{00}\). With frozen simultaneous messages, isolated post-delivery continuations, independent per-agent budgets, no later exchange, and an additive team score, \(I=0\) in expectation by construction. This diagnostic separates directions; it cannot demonstrate conversational synergy in that design. Nonadditive integration, subsequent interaction, or shared-budget coupling must be an explicit separate treatment if studying synergy.

### 8.4 Boundary history and delayed effects

Record the source communication history for every checkpoint. At a later boundary that already contains earlier migrations, the no-message arm estimates omitting this transmission, not never having shared. For primary local labels, use prespecified never-migrated reference prefixes; use native-history prefixes as a separate history stratum. Do not pool them as the same counterfactual.

In the native eight-loop schedule, a common local horizon is two additional bounded loops at all three migration boundaries. Four-loop effects are available only at the first two boundaries; six-loop effects only at the first. Analyze horizon strata explicitly. Longer continuation beyond the native run requires a separately budgeted extension. Loop counts are accompanied by common token/tool-compute caps, so later checkpoints are not credited or penalized simply for having a shorter remaining budget.

### 8.5 Learning and prospective local policy evaluation

Validate tasks, evaluators, snapshots, and message fidelity first. Use the directional forks to measure source/discovery/view effects, retaining no-transfer and both prescribed views. Train on training-family interventions, tune on separate groups, and calibrate complete deployed policies on independent calibration families. Cross compatible recipient states with receiver configurations and keep all siblings together.

Freeze policies before untouched confirmation. Every deployed selector chooses an action without future scores; counterfactual diagnostic outcomes remain inaccessible. The one-candidate study establishes accept/view selection, while the two other donor islands make the required two-candidate ranking study concrete. Test all five local actions where collecting full labels. Audit candidate prefiltering separately: the router cannot select information that was never offered.

### 8.6 Full island policies: never migrate versus scheduled sharing

Run independent complete three-island sessions with the fixed native generation schedule. Compare never-migrate, native scheduled strategy migration, and a frozen learned selection policy after the pilot supports it. A strong simple text-sharing/retrieval policy is an additional baseline selected before confirmation. Assign whole sessions to policies using blocked randomization; paired policy worlds may share an identical pre-migration prefix, but maintain separate state and all future discoveries afterward.

The never-migrate policy has no exchanges at any boundary. Native and learned policies can produce different later messages and states; these differences are part of their full-policy effect. A native-history local omission fork cannot substitute for this control. Give complete policies the same total online team allowance, including extraction, routing, reading, verification, and integration. The no-sharing team can spend resources on its own research rather than unnecessary message preparation.

For \(\Pi\), evaluate

\[
 V_B^{\mathrm{team}}(\Pi)=\mathbb E[G(\text{development-selected team artifacts under }\Pi)],
 \quad C_B(\Pi)=V_B^{\mathrm{team}}(\Pi)-V_B^{\mathrm{team}}(\Pi_{\mathrm{never}}).
\]

For a portfolio of separate strategies, report each island's native score and a prespecified weighted team mean. For a single selected or integrated deliverable, select using development feedback and check integration correctness. Never choose a hidden-test winner. Interference inside a session is allowed; cross-session leakage is prohibited. Treat the entire source-team/task-market group as the assignment and dependence structure, not the three islands as independent trials [R13].

The learned allocator may choose the recipient edge with the highest predicted local gain, with at most one edge/message at each initial learned-policy round. This is a heuristic use of local labels. Compare it with the faithful native multiple-strategy migration baseline, and add a matched-message-count simple policy to separate selection from merely sharing fewer artifacts. No additivity assumption turns local gains into team-policy effects.

## 9. Tasks, model coverage, and data construction

### 9.1 Primary execution domain and infrastructure audit

Adapt our island runner rather than assume a newly built generic research harness is the primary system. Locate the strategy templates, migration code, backtester configuration, local evaluator, runner entry points, source revisions, archived runs, and data-access rules. Record the native migration payload before adding alternative lesson formats. Existing architecture and prior exploratory runs are established by our project description; local code/data access and faithful replay still require verification.

Build independent execution tasks from registered parent-order scenarios, development/confirmation time blocks, market regimes, supported instruments, template/parameter families, and starting states. Keep order size/side, deadlines, simulator assumptions, cost model, and comparison scenarios fixed within a matched experiment. Three templates, multiple boundaries, or repeated seeds alone do not establish broad market generalization. Prespecify domain weights and date-aware dependence handling.

Validate reference strategies, scoring, completion constraints, invalid-state rejection, and valid alternative implementations before attributing differences to information sharing. Preserve historical runs for reproduction. The published legacy evaluation window must not become the revised study's untouched confirmation set.

Program/algorithm optimization is the preferred nonfinancial external-validity domain after the island study is viable. Suitable families include data structures under changed workloads, constrained numerical routines, scheduling/search, and correctness-gated performance. MLAgentBench, ScienceAgentBench, and research tasks in Beyond Final Scores can supply patterns or comparison cases [R08, R16-R17], subject to asset/license and evaluator checks [R18]. New tasks are labeled as original/adapted, and public contamination risk is disclosed. Grounded writing remains an optional further extension.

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
| Native never-migrate islands | Full-policy control for the existing infrastructure | Same initial templates, generations, total online budget, and scoring; zero exchanges throughout |
| Native scheduled strategy migration | Faithful existing-infrastructure sharing baseline | Preserve actual copied strategy/seed/replacement semantics and development-only donor selection |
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

First report the registered shared-versus-solo paired gain and the native-migration versus never-migrate team contrast as Q0 results. These establish whether exchange helps and are separate from the method comparison. The main learned-method contrast is final-budget policy value of the frozen learned selector versus the strongest practical baseline selected before confirmation, on the main unseen-family distribution. Report task-native scores and correctness-gated utility with paired confidence intervals. Define task/family weights before opening confirmation outcomes.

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

A separately budgeted mechanism-diagnostic subset bins independently predicted gains and compares them with replicated held-out average contrasts. It is distinct from calibration of complete deployed policies after their actual overhead. Also evaluate the policies selected by thresholds, because good global correlation can coexist with poor decisions near the send/no-send boundary. Freeze the number of bins and primary calibration summaries on development data. Local boundary effects use reference-history and horizon strata from Section 8.4; inference must retain their common source-team and market ancestry.

### 11.3 Statistical units and failures

Use the highest justified independent task/repository/template or team group for resampling and inference, retaining nested checkpoints, receivers, and stochastic trials. Crossed donor and recipient dependencies require either disjoint design groups or an analysis that accounts for both; they cannot be removed by treating message rows as independent.

Randomize or block execution order across method, receiver, task, and time window to reduce service-load and API-drift confounding. Log versions and outages; apply prespecified retry rules to all methods. Keep timeouts, refusals, invalid artifacts, malformed packets, and budget exhaustion in the assigned-policy analysis. Administrative service failures and agent failures are separately counted under fixed rules.

For time-to-useful-progress, report attainment probability and fixed-horizon timing. Terminal failure is a competing event or nonattainment, not ordinary independent censoring. For subjective writing extensions, blind graders, validate model judges against human experts, and keep those results distinct from executable scores.

## 12. Feasibility, sample size, and costs

### 12.1 Bounded island fork pilot

The initial pilot now directly answers the two-agent sharing question. Let \(C\) be prespecified pair-checkpoints and \(R\) stochastic repetitions. A two-world bilateral comparison continues two agents in shared and solo worlds, costing \(4CR\) agent continuations. At \(C=24,R=3\), that is 288 agent continuations, or 144 two-agent world rollouts. Every continuation covers the registered horizon and its resource cap; it is not a single model call.

A directional recipient-only fork costs \(2CR=144\). The optional four-world directional factorial costs \(8CR=576\), reusing its no-exchange world. Adding one uninterrupted no-sharing reference world costs another \(2CR=144\), so factorial plus restart diagnostic totals 720. These are alternative pilot scopes, not counts to add on top of the old pilot. Checkpoints from the same source team are dependent and are not independent trials.

Start with the 288-continuation bilateral pilot, source-fidelity checks, replay validation, and a common two-loop continuation. Expand to the factorial only if directional attribution is needed, and run the restart diagnostic when assessing replay quality. Generating source prefixes, preparing payloads, backtesting, sealed scoring, storage, and human auditing cost additional resources. The pilot is not powered confirmation and cannot train a complex selector reliably.

The later five-action local router dataset and complete-policy calibration remain separately budgeted. More packet variants or message bundles add arms; do not count a policy branch, a direction, a trade, or a repeated seed as a new independent task.

### 12.2 Confirmation planning

For independent paired cluster-level differences with pilot standard deviation \(s_D\), a rough planning calculation is

\[
 n\approx (z_{1-\alpha_*/2}+z_{1-\beta})^2s_D^2/\delta_{\min}^2.
\]

Here \(\delta_{\min}\) is a prespecified practical effect, \(1-\beta\) power, and \(\alpha_*\) the level for the primary contrast. This approximation must be checked against clustered/paired simulation and the actual score distribution. Repeated seeds reduce within-task noise but do not create new independent task families.

For illustration only, \(s_D=0.20\), \(\delta_{\min}=0.03\), 80% power, and one two-sided 5% primary test give approximately 349 independent paired units before additional dependence or multiplicity adjustments. This is not an estimate of our actual required sample, because no pilot variance exists yet. With many sibling tasks from few repositories or source-team/market-date groups, hundreds of rows may still provide few independent groups. For execution, distinguish uncertainty over model/search randomness conditional on fixed market data from generalization across market regimes; extra model seeds cannot create the latter.

A construction-sized budget illustration is:

| Phase | Illustrative count | Receiver continuations |
| --- | --- | --- |
| Bilateral shared/solo island pilot | 24 pair-checkpoints, three repeats, two worlds, two agents | 288 |
| Training/tuning label collection | 240 checkpoints, two receivers, five actions, two repeats; ancestry groups separated for tuning | 4,800 |
| Independent calibration | 60 checkpoints, two receivers, five prespecified complete deployed threshold policies, three repeats | 1,800 |
| Primary prospective confirmation | n independent groups with one canonical checkpoint, two receivers, three policies, three repeats | 18n |
| Optional factorial/restart expansion, gain-calibration forks, complete island-policy sessions, domain, and bundle studies | Sized separately; replace rather than double-count an expanded pilot | Additional |

With the basic island pilot replacing the earlier pilot, the illustrative core is `6,888 + 18n` agent continuations, or 13,170 if the example n were 349. Training uses two candidates and five action arms. Calibration runs five complete candidate policies under the end-to-end cap, rather than treating standardized action forks as deployment-policy calibration. The bilateral pilot uses one fixed payload in each direction. Optional four-world/restart expansion, separate fixed-action gain calibration, and complete island-policy studies cost additional runs. Counts for source prefixes and full-session worlds are reported separately from recipient continuations. Feasibility of that many independent groups must be established; the count is not a commitment to an available corpus. If the budget supports only a smaller confirmatory study, increase the minimum detectable effect or narrow the claim rather than imply the same precision.

To expose cost sensitivity without asserting current provider prices: an assumed average continuation cost of $0.25, $1, or $3 would make 13,170 agent continuations cost approximately $3,293, $13,170, or $39,510 before donor generation, tool compute, evaluator runs, storage, and human review. These are hypothetical unit costs, not quotes. Actual cost requires pilot telemetry and current provider terms.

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

Extend the existing island runner with a pre-delivery checkpoint hook, a fork scheduler, branch-specific directories/state stores, fixed-message delivery, complete-policy assignment, and sealed paired evaluation. Reuse its backtest runner, versioning, and archival interfaces after verifying access and reproducibility. Provider adapters, budget enforcement, evidence/view generation, selectors, and append-only telemetry complete the experiment harness. Files plus a small state store are adequate initially. Existing agent SDKs or LangGraph may supply execution and persistence; A2A/MCP can supply interoperability later. Their use is not the scientific contribution.

```mermaid
flowchart LR
    D[Donor experiment and evidence] --> M[Fixed discovery views]
    S[Pre-exchange island checkpoint] --> F[Restored shared and solo forks]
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

Before the pilot, test that the checkpoint hook runs before message delivery, both arms use the same restoration procedure, the control cannot read peer payloads, and continuations do not rejoin the source run. Verify no-message replay, snapshot invariants, resource enforcement, source-only fidelity filtering, evaluator blindness, and correct scoring of failures. During implementation, add checks for actual invariants and known failures rather than tests that simply mirror helper functions.

All raw, intermediate, cached, generated, ignored, and failed artifacts are preserved. Never delete or overwrite a checkpoint or result to rerun an experiment. Use new run IDs and versioned paths; record locations of restricted data excluded from Git. Preserve task-state copies and original PDFs even if a framework's cleanup examples suggest otherwise.

## 15. Work packages and decision gates

| Stage | Deliverable | Gate before proceeding |
| --- | --- | --- |
| 1. Prior-art and asset audit | Mechanism/access matrix, inspectable task assets, fixed scientific object | No unresolved exact-method overlap or unavailable essential evaluator |
| 2. Harness and task validation | Pre-exchange fork hook, symmetric restoration/isolation, audited backtester, sealed tests, cost telemetry | Reproducible initial states and valid reference/negative controls |
| 3. Pilot | Paired sharing gain, replay fidelity, noise, actual costs, payload quality, and policy headroom | Effects or an explanatory failure robust enough to justify further labels |
| 4. Data and learning | Ancestry-safe splits, transparent learners, strong baselines | Recipient features and outcome supervision offer held-out decision value |
| 5. Locked confirmation | Frozen policy/baseline, preregistered analysis, independent task groups | Main matched-budget claim supported with useful uncertainty |
| 6. Scope validation | Second domain/model shift and randomized team sessions | Additional claims supported; otherwise keep them out of the headline |
| 7. Manuscript and release | Reproducible results, artifact statement, failure cases, source-checked related work | Every claim linked to evidence and data-preservation/access rules honored |

An indicative schedule is roughly 8-12 weeks after essential assets and compute become available, with task validation and data collection dominating uncertainty. This is a planning assumption, not a deadline promise. The immediate next action is to locate the existing island repository and archives, inspect the migration payload and backtester, and instrument one pre-exchange shared/solo fork before scaling the pilot.

Stop or pivot if a strong fixed policy leaves little replicable headroom, replay fails, abstraction predominantly corrupts evidence, gains vanish with cost accounting, or no transparent outcome-supervised selector improves on strong practical retrieval/utility-judge policies. Parity between gain and generic action-value learners limits algorithmic novelty but does not invalidate an empirical policy-learning result. If only familiar receivers benefit, limit the generalization claim. If the best finding is a transport failure or effect-predictability limit, build the paper around that measured boundary and compare against existing audits rather than presenting a successful router.

## 16. Paper structure and required evidence

| Paper section | Main content | Evidence it must have |
| --- | --- | --- |
| Abstract and introduction | Recipient-specific discovery value as the problem; one precise contribution | A completed main comparison, with actual effect and uncertainty before result wording |
| Related work | Message-value learning, teaching, causal memory, abstraction, research reuse, handoffs | Exact differences from the closest methods and faithful baseline treatment |
| Setup | State, actions, budgets, utility, isolation, information boundaries | Executable manifests and independent split/evaluator audits |
| Method | Transparent offline selector and calibrated abstention | Matched-capacity learners and no future-label access |
| Main experiments | Paired sharing gain, native migration versus never-migrate teams, then learned-policy value and full costs | Untouched families, repetitions, paired/group uncertainty |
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

The proposal fixes the scientific design while leaving operational access explicit: the repository/archive locations and entry points for our existing island loop, the native migration payload and checkpoint support, permitted market-data windows and backtester semantics; available API/model accounts; a spending and tool-compute cap; the first audited task corpus; a reviewer for task/message validity; and the target submission year. These choices determine scale and implementation details. They do not justify changing confirmation rules after seeing results.

The supplied PDF, existing literature review, project instructions, extracted text, and working drafts remain preserved. Source extraction and draft versions are under `/private/tmp/icml-proposal-20261111-4fvtf4t0/`; the original PDF remains at `/Users/dhruvkohli/Desktop/causal_knowledge_routing_chat_answer.pdf`. The source architecture was read at `https://www.ehl.markets/posts/execution.html` on 11 November 2026 and is treated as the authors' own infrastructure/provenance, not a new external related-work citation. This version's drafts and the original-file hash manifest are preserved at `/private/tmp/icml-island-update-20261111-e6aq891t/`. New proposal files do not overwrite the earlier project record.
