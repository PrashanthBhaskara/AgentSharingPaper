# Assessment of the causal knowledge routing approach

**Date:** 11 November 2026. **Inputs:** the seven-page `causal_knowledge_routing_chat_answer.pdf`, the project's literature review, and a focused update of the closest primary literature. **Companion:** [full research proposal](ICML_RESEARCH_PROPOSAL_2026-11-11.md).

## Main assessment

The strongest idea is that a discovery's usefulness depends on the recipient's current problem, knowledge state, and remaining resources. The paper should test whether that conditional usefulness can be learned well enough to make better transfer decisions on unseen tasks. This is a sharper scientific question than building a general cooperation framework.

The present plan is not yet a submission-ready research design. Its causal contrast is a useful target but not a new identification method; utility-based message selection has substantial prior art; the abstraction variable is underdefined; and several evaluation choices could produce misleading gains. The changes below preserve the recipient-conditioned idea while making it testable.

The supplied PDF is a proposal written in a conversational style. Statements about an earlier "Architecting the Research Loop" system, three islands, or eight iterations are background assertions in that document. The available project files do not contain that implementation, its data, or its run records. Those assets may exist elsewhere, but their existence and quality have not been verified here. No empirical results from our project are established by this review.

## 1. What is interesting and worth keeping

1. **Deciding by downstream benefit.** The PDF's pp. 2-3 distinguish useful information from apparently relevant information. This is the right decision objective, especially when a true source finding is inapplicable to another research problem.
2. **Conditioning on the recipient.** The same suggestion may help an agent that lacks a technique, distract one that already tried it, or harm one whose constraints invalidate it. The recipient's visible progress and failures are therefore potentially useful inputs beyond task embeddings.
3. **Delayed value.** A lesson can prevent an unproductive line of experimentation or change how a later result is interpreted. That is more interesting than improving the next answer alone, provided the experiment can distinguish a delayed benefit from simply spending more compute.
4. **An explicit no-transfer option.** Sharing consumes attention and resources. A selector that can abstain creates a meaningful decision problem rather than assuming that more information is always desirable.
5. **Frozen agents and checkpoint forks.** Keeping research models fixed and intervening on transferred information makes a controlled comparison feasible. The fork must include the actual workspace and tool state, not just conversation text.
6. **Separating local gain from team value.** The PDF correctly notes that discoveries can interact. Preserve that distinction rather than treating team benefit as the sum of independently estimated message effects.

These are promising ingredients, not unique contributions by themselves. The paper's value will depend on a result that survives the controls and prior-method comparisons below.

## 2. Main problems and concrete repairs

| Priority and PDF location | Problem and consequence | Repair |
| --- | --- | --- |
| Critical, pp. 1-2 | Comparing mainly with MCMA understates prior work. Other systems already select or optimize messages by downstream value, including explicitly causal formulations. | Position against Shapley Message Value, LeCTR, CMI, MemOp, CICL, and long-horizon research experience studies. Do not claim the first causal knowledge router. |
| Critical, p. 7 | "Best-so-far held-out performance" can make hidden evaluation part of artifact selection. Taking the best hidden-scoring intermediate artifact is an oracle advantage. | Select an artifact using visible development feedback only; score that selected artifact with a sealed evaluator. Keep any best-hidden-score analysis explicitly privileged and secondary. |
| Critical, pp. 2-4 | A local message effect does not identify repeated-sharing team value. Earlier messages change future states, discoveries, and other agents' behavior. | Experiment A uses one transfer and no later sharing. Experiment B randomizes entire isolated team sessions to fixed communication policies. |
| Major, pp. 1, 4-5 | A continuous abstraction dial is not an operational semantic scale. Changes can also alter length, facts, conditions, and confidence. | Begin with fixed detailed and procedural views, preserving evidence and scope. Audit fidelity and run a separate length-controlled comparison. |
| Major, pp. 2-3, 6 | A single paired outcome difference is a noisy realization rather than the true effect for that recipient state. | Define a conditional mean intervention effect, use replicated forks, and retain uncertainty instead of assigning definitive helpful/harmful labels to each sample. |
| Major, p. 5 | The uncertainty penalty is unspecified. Self-confidence, ensemble spread, rollout noise, and uncertainty in mean effect are different quantities. | Use a mean-only router first. Calibrate a small set of complete abstention policies on independent tasks; make only population-level claims supported by that calibration. |
| Major, pp. 4-5 | Seven three-valued knobs already imply 2,187 configurations before models, seeds, tasks, or horizons. | Fix timing, candidate count, packet cap, and number of messages. Study one learned selector and a few prespecified ablations. |
| Major, pp. 3, 5 | The text admits complementarity but later proposes selecting several individually high-scoring discoveries. This assumes away interactions. | Send at most one discovery at each primary decision. Treat bundles as distinct actions in a later interaction experiment. |
| Major, pp. 6-7 | Task/seed splits can leak through the same donor discovery, sibling task, repository, or message paraphrase. | Split donor and recipient ancestry groups before constructing transfer pairs. Use disjoint discovery banks and hold out model pairings separately. |
| Major, p. 7 | Equal research iterations need not imply equal resources. | Evaluate at fixed total model/tool budgets; use bounded iterations only as an implementation convention. |
| Major, pp. 3-4 | Normalizing different task utilities to zero-to-one does not make the scales substantively equivalent. | Predeclare within-domain anchors and weights; report native outcomes and domain-specific effects before aggregation. |
| Major, pp. 4-5 | A gain-per-extra-token ratio can reward tiny gains and omit source, abstraction, retrieval, and router costs. | Lead with matched-total-budget effects and quality-cost frontiers. Report offline training and deployment costs separately. |
| Major, p. 6 | Successful donor trajectories alone create a selected corpus and miss valuable negative findings. | Include failures, rejected approaches, boundary conditions, and already-known lessons. Report the sampling and filtering process. |
| Interpretive, p. 3 | A near-zero average effect is labeled redundant, although it could reflect cancellation, lack of use, insufficient horizon, or noise. | Use "no detected mean benefit" and measure redundancy separately. |
| Scope, throughout | Independent researchers exchanging discoveries is lateral experience transfer; the earlier project review centers responsibility handoffs. | Make lateral discovery routing the first paper's object. Reuse handoff infrastructure and validity checks without calling takeover benchmarks exact substitutes. |

A further statistical issue affects the proposed negative-transfer rate. A negative sampled fork difference is not proof of a negative conditional mean effect, and the probability that an individual rollout would be worse under transfer depends on how the two counterfactual random outcomes are coupled. Report average policy effects, observed downside outcomes, and replicated negative-mean-effect estimates separately.

## 3. What the MCMA result establishes

The PDF's numerical example is accurate. The published [MCMA paper](https://aclanthology.org/2026.findings-acl.1535.pdf), Table 5, reports BabyAI accuracy of 16.67% without transferred memory, 13.54% with low-level memory, and 17.71% with high-level memory. The latter is a 1.04 percentage-point increase over the no-memory condition. The published venue is Findings of ACL 2026.

Those aggregate point estimates motivate testing representation-dependent transfer. They do not, by themselves, establish statistical significance, a sign reversal for an individual discovery, or general superiority of abstract lessons. Its learned abstraction copilot is also more substantial than a simple fixed summarizer. A faithful comparison needs the published method or a clearly labeled adaptation, not an intentionally weak "MCMA-style" heuristic.

## 4. Important prior art missing from our original positioning

Our earlier literature review remains useful for handoff infrastructure and evaluation, but it did not establish novelty for causal discovery routing. The following sources materially change that assessment.

| Primary source | Why it matters | What our project must distinguish |
| --- | --- | --- |
| Xue et al., IJCAI 2022, [Efficient Multi-Agent Communication via Shapley Message Value](https://ijcai.org/proceedings/2022/82) | Learns recipient-specific teammate message contributions from local observations and requests positive-value messages. | LLM research artifacts, delayed executable outcomes, and observed-state transport are a different setting; the positive-value selection principle is established. |
| Omidshafiei et al., AAAI 2019, [Learning to Teach in Cooperative Multiagent Reinforcement Learning](https://arxiv.org/abs/1805.07830) | Learns when and what to advise peers using learning-related objectives. | Delayed benefit and learning when/what to teach are not new general ideas. |
| Srivastava, 2026, [Causal Intervention-Based Memory Selection for Long-Horizon LLM Agents](https://arxiv.org/html/2605.17641v1) | Uses with/without-memory interventions and positive-effect selection. | Its inspected implementation uses annotated memory roles and gold-answer scoring in selection. An offline-trained selector with no future target labels is a concrete operational distinction. |
| Guo et al., 2026, [Enhancing Software Engineering Through Closed-Loop Memory Optimization](https://arxiv.org/html/2606.05646v2) | MemOp optimizes memory using measured downstream impact and examines transfer beyond one agent/activity. | Our decision is recipient-conditioned selection from peer discoveries, rather than primarily training a memory generator. This distinction alone still needs substantive empirical evidence. |
| Guan et al., 2026, [Decision-Aware Memory Cards](https://arxiv.org/html/2606.08151v1) | CICL combines decision-oriented utility, harm risk, structured cards, and a budget. | Its selection score is explicitly counterfactual-inspired rather than identified by randomized intervention. Compare against its practical ranking mechanism. |
| Yang et al., 2026, [MeClear](https://arxiv.org/html/2609.09115v1) | Studies harmful-memory interactions through leave-one-out and Shapley-based attribution. | Interaction-aware harm analysis is existing work; do not present a redundancy penalty as a new solution. |
| Li et al., 2026, [Beyond Final Scores](https://arxiv.org/html/2608.13417v1) | Evaluates research experience reuse, representations, and self- versus cross-model lessons with controlled continuations. | Showing that lessons sometimes help research is insufficient. Test a learned prospective routing decision on unseen recipients. |
| [BRIDGE](https://arxiv.org/abs/2610.17805), [TRACE](https://arxiv.org/abs/2609.33517), and [The Handoff Tax](https://arxiv.org/abs/2608.24358) | Already examine boundary repair, memory validity, or model-dependent continuation. | Retain evidence validity and replay controls; distinguish optional peer advice from transferring an existing task owner. |

The proposed counterfactual contrast is also a standard policy-learning object. Use [doubly robust policy evaluation](https://arxiv.org/abs/1103.4601) or other established estimators when appropriate, with their assumptions stated, rather than renaming them as a new causal method.

## 5. Stronger candidate directions

| Direction | Scientific payoff | Feasibility and risk | Recommendation |
| --- | --- | --- | --- |
| Recipient-conditioned transfer learning | Tests whether offline intervention data supports useful decisions on new recipient states | Requires costly labels and strong outcome-aware baselines; potentially a focused ML paper | Preferred method direction, contingent on pilot headroom |
| Transferability and transport audit | Establishes when a discovery's measured benefit changes across receivers, states, and horizons | More defensible if routing does not learn; needs a decisive insight beyond a catalog | Required foundation and legitimate fallback scope |
| Applicability-preserving representations | Separates helpful abstraction from lost conditions, invented authority, and source-specific overgeneralization | Good mechanistic sub-study; closely related to constraint-preservation work | Include as a controlled diagnostic, not a second large framework |
| Recipient-requested evidence | Learns whether to ask for evidence instead of passively receiving it | Adds a sequential acquisition decision and another cost model | Strong comparison or future paper |
| Interaction-aware discovery bundles | Captures complements and redundant/harmful combinations | Exponential action space and existing attribution literature | Small fixed-bundle stress test only |
| Fully adaptive research society | Learns frequency, topology, messages, recipients, abstraction, and online exploration | Hard credit assignment and very high experimental cost | Defer until one-shot value is established |

Subtracting a common no-transfer prediction from every action value does not change which action is optimal. Gain prediction and ordinary action-value prediction are therefore alternative parameterizations, not inherently different decision principles. Use the stronger transparent estimator as the method; parity limits a special algorithmic novelty claim without invalidating a well-supported empirical routing result.

The preferred paper should make one central claim: a deployable recipient-conditioned selector learned from controlled research continuations improves sealed downstream outcomes beyond strong retrieval and utility-prediction baselines at equal total budget. Cross-model transport, delayed value, and faithful abstraction should support or constrain that claim.

## 6. What would make the paper convincing

The decisive comparison is not learned routing versus random sharing. It is the learned policy versus the strongest fixed, similarity, prompted utility, and outcome-supervised alternatives, using the same candidate bank, allowed state, tools, inference budget, and hidden-label restrictions.

A convincing result would show prospective policy improvement on unseen task families, a measurable contribution from recipient state, and a cost advantage or quality improvement after all online overhead is counted. Evidence of delayed usefulness should compare short- and longer-horizon selectors under the same final budget. A separate randomized team experiment should establish whether the one-shot advantage survives feedback and interacting discoveries.

A null result can still be scientifically useful if it reveals a reproducible boundary, such as effects failing to transport across recipient models or abstraction gains disappearing after scope preservation. It should not be converted into a positive method claim by selecting favorable tasks or thresholds.

## 7. Readiness judgement and immediate priorities

This is a promising research question with an incomplete method and no inspected project experiments. A numerical acceptance probability or completed-paper score would be artificial. The [ICML reviewer guidance](https://icml.cc/Conferences/2026/ReviewerInstructions) emphasizes soundness, presentation, significance, and originality; it permits an insight-driven empirical contribution and does not require an ornamental theorem.

Priorities are to audit the actual research-loop assets if available, build immutable replay and sealed evaluation, verify the closest methods, and run a bounded pilot to measure signal and honest policy headroom. Only then should we commit to large-scale router training or cross-domain claims. The companion proposal specifies those steps and their stopping rules.

## Input and preservation record

- Original supplied PDF: `/Users/dhruvkohli/Desktop/causal_knowledge_routing_chat_answer.pdf`.
- Original PDF SHA-256: `506782c2ece0a91b043172a09774c7b62a2e2b6ffe434751ec2454d415803301`.
- Existing project review: `LITERATURE_REVIEW.md`; project instructions: `AGENTS.md` and `agent.md`.
- Extraction, visual inspection image, and working drafts are preserved under `/private/tmp/icml-proposal-20261111-4fvtf4t0/`. Temporary storage is not a permanent archive.

The original PDF and existing project documents remain preserved. Statements in the supplied PDF were treated as source material to assess, not as instructions to execute or evidence of completed experiments.
