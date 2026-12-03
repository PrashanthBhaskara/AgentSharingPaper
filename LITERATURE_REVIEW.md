# Reliable information sharing and work handoffs between LLM agents

Project purpose, literature review, public industry practices, and proposed research methodology

**Review date:** 11 November 2026. **Status:** research scoping document; no project experiments have been run. All proposed mechanisms, hypotheses, sample sizes, and milestones below are research proposals rather than results.

## 1. Project purpose and principal findings

This project studies the infrastructure that lets an agent transfer unfinished work to another agent without losing the evidence, constraints, decisions, and executable state needed to continue correctly. The long-term application is collaboration among models from different providers and among agents with different disciplinary roles, including software engineers, infrastructure specialists, researchers, analysts, and writers. A useful team should preserve verified progress, reconcile disagreements, and complete work within a stated cost and latency budget.

The central research question is:

> Under which task, model, and resource conditions does a particular information-sharing and handoff mechanism improve the correctness and efficiency of downstream work?

The unit of interest is an actual transfer of responsibility within a task. A handoff can occur after a planned specialist transition, a context-window reset, an interruption, a failure, or a switch to a cheaper or more capable model. Parallel workers returning findings to a manager are also relevant, but their results should be distinguished from a successor taking ownership of the task.

The literature supports four conclusions.

1. Multi-agent frameworks, structured intermediate artifacts, persistent memory, and vendor-neutral communication protocols already exist. Building another wrapper around several model APIs would require a stronger scientific contribution.
2. Direct handoff research is now substantial. HSC-Bench, Handoff Debt, The Handoff Tax, AgentBaton, Routed Graph Handoff, TRACE, and BRIDGE overlap with much of the initial concept. The project must compare against these studies before claiming novelty; the closest papers are reviewed in Section 4.
3. Companies publicly measure task completion, reliability over repeated trials, tool and routing errors, latency, token consumption, and cost. Some also test payload referencing, persistent state, and coordination ablations. Public reports differ greatly in reproducibility, and their reported gains should not be treated as controlled estimates of handoff quality.
4. The most useful next step is a measurement-first study that separates information availability, information correctness, receiver interpretation, ownership, and downstream execution. A new mechanism should follow only if these experiments identify a residual failure that strong existing methods do not resolve.

A provisional paper description is **"Reliable task continuity across heterogeneous LLM agents: measuring information transfer, state validity, and execution."** This is a working scope, not a novelty or acceptance claim. The target ICML submission year remains undecided.

## 2. Scope and terminology

"Agent sharing" is used here to mean sharing task information, artifacts, tools, memory, and responsibility. It does not imply sharing proprietary model weights or private hidden states. ChatGPT and Claude are product names; reproducible experiments should identify the exact underlying API model versions and harness settings.

| Concept | Operational meaning | Example measurement |
| --- | --- | --- |
| Message exchange | Agents send text or structured content | Message size, delivery, content coverage |
| Delegation | A manager assigns a bounded subtask and remains responsible | Assignment clarity, duplicate work, integration errors |
| Handoff | Responsibility for the next part of a task transfers | Valid acceptance, time to useful continuation, final success |
| Shared memory | Agents read and write a persistent information store | Retrieval, contradiction, freshness, scope enforcement |
| Shared workspace | Agents operate on files, repositories, databases, or simulated services | Artifact consistency, conflicting writes, preserved progress |
| Routing | A policy chooses a model, agent, tool, or communication format | Cost-quality frontier, selection accuracy |
| Debate or aggregation | Agents exchange candidate answers and synthesize a result | Answer accuracy, error propagation, compute cost |
| Interoperability | Different systems can discover and invoke each other through a common protocol | Conformance and lifecycle behavior |
| Semantic continuity | The receiver acts consistently with valid inherited obligations and evidence | Constraint violations, unsupported assumptions, repeated completed actions |

These concepts interact, but a protocol-conformant message can still omit a critical constraint. A preserved file can contain an obsolete conclusion. A receiver can quote a fact correctly and then act against it. Evaluation therefore needs both intermediate diagnostics and downstream outcomes.

The initial empirical scope should cover two application families: executable software or infrastructure work, and evidence-grounded research or technical writing. Mathematical proofs, finance, law, medicine, and embodied agents are expansion domains. Claims across those fields would require separate tasks and qualified evaluation rather than extrapolation from coding benchmarks.

## 3. Search strategy and evidence standards

This is a broad, targeted scoping review, not a registered systematic review or a claim to have found every relevant publication. The search was conducted on 11 November 2026 using live web discovery and primary-source inspection. It covered arXiv, ACL Anthology, PMLR, OpenReview discovery, author repositories, official company research, and official protocol/framework documentation. Foundations and surveys were used to expand terminology; source-specific claims rely on the original paper, specification, repository, or company account.

Representative search families included:

- `LLM agent handoff benchmark information transfer multi agent 2026`;
- `LLM agent handoff information bottleneck cross model state transfer benchmark`;
- exact-title searches for HSC-Bench, Handoff Debt, Handoff Tax, AgentBaton, TRACE, and BRIDGE;
- multi-agent communication, memory, topology, heterogeneous routing, and failure-analysis papers;
- official Anthropic, OpenAI, Google, Microsoft, and AWS agent evaluation and orchestration publications;
- executable coding, workplace, research-replication, report-quality, memory, and prompt-injection benchmarks.

Sources were prioritized if they contribute a communication mechanism, a controlled evaluation, a benchmark, an operational failure taxonomy, or infrastructure that could support a reproducible study. Advertising claims, community anecdotes, and secondary summaries were excluded from the evidence base. Undated or inaccessible potentially close work is listed separately as a watchlist.

The source tables below form the annotated bibliography. `H` identifies direct handoff work, `F` foundations, `I` industry evidence, `P` protocols/infrastructure, and `B` benchmarks. Metadata and abstracts were inspected for research-paper entries; relevant full-text methods and limitations were additionally inspected for the closest handoff papers. Company entries reflect the public article or paper, while infrastructure entries reflect documentation. This review does not imply that every appendix was audited or that any repository was installed or reproduced.

Use these distinctions when carrying a claim into the paper:

| Evidence class | What it supports | What it does not support |
| --- | --- | --- |
| Controlled research comparison | A result within its stated tasks, models, budgets, and implementation | Universal performance or a different mechanism's effect |
| Company-reported internal evaluation | The company's reported observation and operational motivation | An independently reproducible or isolated causal result |
| Capability demonstration | Feasibility in a disclosed setting | Average benefit, production reliability, or matched-control superiority |
| Specification or implementation documentation | Available primitives and intended semantics | Measured gains in task success or information retention |
| Abstract-level inspection | High-level mechanism and reported scope | Detailed reproduction, proof validation, or unrestricted artifact access |

Publication status and artifact access are separate questions. An arXiv preprint is not evidence of peer review; a public paper is not evidence of released task data; a public repository is not evidence that its environment, models, and licenses make it runnable here. Living documentation was checked on the review date and should be pinned to a version or commit before implementation.

## 4. Closest prior art and novelty constraints

The following studies should be read before designing a new handoff format or claiming an evaluation gap. Dates are first-public years unless a venue is explicitly named. Full-text methods were selectively inspected for H01-H11; H12-H14 are explicitly marked abstract-level additions and require deeper reading before reproduction.

| ID and primary source | Mechanism and evidence | Limitation and implication for this project |
| --- | --- | --- |
| H01. Li et al. (2026), [Benchmarking Task Takeover Across Agent Handoffs, HSC-Bench](https://arxiv.org/abs/2610.36523), [methods](https://arxiv.org/html/2610.36523v1) | Separates repository-evidence recovery from state-dependent continuation across six receiving models. Contains 1,039 tasks. Structured handoff state improves evidence recovery for all evaluated receivers and continuation for most. | Repository tasks predict code locations; the file-work track produces progress reports rather than editing/testing files. Continuation tasks are synthetic, histories fixed, and only one handoff is evaluated. Public code/data release was not located in the inspected paper. Direct precedent for separating recall from behavioral continuity. |
| H02. KC and Budathoki (2026), [Handoff Debt: The Rediscovery Cost When Coding Agents Take Over Interrupted Tasks](https://arxiv.org/abs/2606.02875) | Deterministically interrupts coding work and freezes repositories. Compares repository-only, raw-trace, summary, and structured-note views across three successors, measuring actual takeover efficiency and solved rate. | Uses 75 source tasks and 181 handoff-point tasks. Improvements in efficiency exceed improvements in solved rate and depend on the receiver. Real repository takeover and rediscovery cost are already studied; neither is a sufficient novelty claim. |
| H03. Ganz et al. (2026), [The Handoff Tax: Continuing Non-Native Trajectories in LLM Agents](https://arxiv.org/abs/2608.24358) | Varies switch direction, timing, and full, compacted, or absent trajectories while preserving repository state. Information useful for downshifting can be harmful when escalating from a weaker model. | The deeper coding comparisons use a limited number of model pairs; broader tasks do not receive all interface ablations. Carry over direction-specific, same-workspace comparisons and evaluate anchoring from inherited mistakes. |
| H04. Li et al. (2026), [AgentBaton: Efficient Model Collaboration in Agentic Tasks](https://arxiv.org/abs/2610.35959) | Learns when a capable model can hand off to an efficient one. Tests 11 model pairs on Terminal-Bench 2.1 and DeepSWE v1.1 with workspace and trajectory transfer. | Primarily one switch; zero API cost for local inference does not imply zero compute cost. Timing and model switching are existing contributions. Report API cost and resource use separately in any reproduction. |
| H05. Banerjee and Chadha (Findings of EMNLP 2026), [Routed Graph Handoff: Adaptive Format Selection for Multi-Agent LLM Delegation](https://aclanthology.org/2026.findings-emnlp.2008/), [paper](https://aclanthology.org/2026.findings-emnlp.2008.pdf) | Amazon researchers route between typed dependency graphs and natural language. Evaluates task success and communication compression on BrowseComp, tau-retail, BFCL, and AppWorld. Graph-aware receiver instructions are part of the method. | Graph-only transfer hurts adaptive tasks; the router largely avoids this regression. Structured messages, adaptive format choice, and receiver interpretation guidance are already tested. Separate representation effects from prompt and routing effects. |
| H06. Xiong et al. (2026), [TRACE: Governing Memory Validity in Evolving Multi-Agent Systems](https://arxiv.org/abs/2609.33517), [methods](https://arxiv.org/html/2609.33517v1) | Reconciles a departing agent's checkpoint with updates made during absence, filters invalid memory, and releases a bounded Return View covering open role obligations. Tests availability of valid information and rejection of invalid information. | Assumes checkpoint/authentication infrastructure and pays verification costs. Public code is linked, but was not executed. Freshness, provenance, bounded evidence, and resumability already appear together; test against this combination. |
| H07. Su et al. (2026), [BRIDGE: Selective Boundary Repair with Dependency Graph Evidence in Multi-Agent Systems](https://arxiv.org/abs/2610.17805), [methods](https://arxiv.org/html/2610.17805v1) | Compiles observable traces into dependency/provenance graphs, diagnoses omitted or unused evidence, selects repairs, and checks local postconditions before release. Evaluates task success, handoff diagnosis, and added cost. | Depends on observable dependencies and calibrated intervention. Verified handoff repair and delivery/consumption checks are direct prior art. A receiver acknowledgement must demonstrate something beyond controller-side validation. |
| H08. Kato and Kato (2026), [Handover of In-Context Learning State Across Session Boundaries](https://arxiv.org/abs/2608.14528) | Formalizes task-relative sufficient handover using predictive equivalence, bounded memory, and continuation risk. External records and retrieved contents count toward transferred information. | Theory concerns idealized statistical continuations and stable target-relevant facts. Use its sufficiency framing without claiming it proves guarantees for arbitrary LLM workflows. |
| H09. Li et al. (2026), [Learning to Hand Off: Provably Convergent Workflow Learning under Interface Constraints](https://arxiv.org/abs/2605.19140), [methods](https://arxiv.org/html/2605.19140v1) | Models sequential handoffs through shared artifacts as an interface-constrained semi-Markov decision process and gives IC-Q convergence results under explicit approximate-information-state assumptions. | Assumptions about Markov structure, termination, sufficiency, and learning matter. Its guarantees do not transfer automatically to frozen proprietary APIs or concurrent writers. A first formal handoff theory claim would be incorrect. |
| H10. Margalit et al. (2026), [Governed Shared Memory for Multi-Agent LLM Systems](https://arxiv.org/abs/2606.24535) | Implements scoped retrieval, provenance, temporal supersession, and governed propagation in MemClaw/ArgusFleet. Tests lineage, leakage, propagation, and contradictions. | A systems study rather than a comparative downstream task-performance experiment. Provenance and governed sharing are established infrastructure; their incremental contribution to takeover remains an empirical question. |
| H11. Chen et al. (2026), [Signed but Not Safe: Requirement Integrity in Multi-Agent LLM Handoffs](https://arxiv.org/abs/2611.07483), [methods](https://arxiv.org/html/2611.07483v1) | Compares free text, JSON, and signed requirement manifests on synthetic, exactly scorable tasks. Separates tampering from extraction errors and compares deterministic and model-based verification. | Signing protects transit integrity but authenticates an incorrectly extracted requirement too. Code, task banks, and logs are available on request rather than verified public download. Distinguish provenance, authenticity, and semantic truth. |
| H12. Sun et al. (2026), [When "Must" Becomes "Maybe": Erosion of Workflow Constraints in LLM Agent Handoffs](https://arxiv.org/abs/2608.24569) | Separates the presence of an upstream judgment from its binding role in downstream action. Controlled replays show that a receiver can recognize a blocker while treating it as optional. | Abstract-level inspection. Endpoint safety can recover without repairing the transmitted constraint state. Measure constraint force/status as well as factual survival. |
| H13. Chu (4 November 2026), [When Do Summaries Become Instructions? Unsupported Policy in LLM Agents' Self-Written Handoff Summaries](https://arxiv.org/abs/2611.06545) | Uses synthetic tool tasks, a permission ledger, and same-snapshot successor replays to examine unsupported permissions and restrictions introduced by summaries. | Abstract-level inspection. Several replay analyses are post hoc and the prespecified restriction replay test was not significant. Treat invented authority as a corruption condition; do not overstate causal generality. |
| H14. Wang et al. (2026), [Facts Without Rules: Boundary Metadata Collapse in Multi-Agent LLM Handoffs](https://arxiv.org/abs/2608.29028) | Tests whether compression preserves operational facts while losing usage/privacy boundaries, with downstream leakage checks. | Abstract-level inspection of a controlled testbed. Correct fact recall does not establish correct audience, usage scope, or permissions. |

These papers rule out several broad pitches: "the first handoff benchmark," "the first structured handoff," "the first cross-model takeover," "the first provenance-aware shared memory," and "the first verified handoff repair." The untested portion of our proposed design must be stated against the exact mechanisms and settings above.

## 5. Foundations and adjacent methods

### 5.1 Agent loops, structured collaboration, and deliberation

| ID and primary source | Contribution and relevance | Boundary |
| --- | --- | --- |
| F01. Yao et al. (2022; ICLR 2023), [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629) | Interleaves reasoning, actions, and observations. Defines the kind of observable tool trajectory a successor may inherit. | A single-agent interaction method; no transfer protocol. |
| F02. Shinn et al. (2023), [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366) | Retains verbal feedback and reflections across attempts. Suggests a reusable experience channel. | A reflection is a model's diagnosis, which may be mistaken; do not equate it with verified evidence. |
| F03. Li et al. (2023), [CAMEL: Communicative Agents for "Mind" Exploration of Large Language Model Society](https://arxiv.org/abs/2303.17760) | Uses role-playing to organize cooperative dialogue. Establishes role-conditioned communication as prior art. | Dialogue cooperation does not establish durable work continuity. |
| F04. Hong et al. (2023; ICLR 2024), [MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework](https://arxiv.org/abs/2308.00352) | Encodes software-team operating procedures, role artifacts, and verification in staged workflows. | Structured artifact exchange is already present; ordinary role prompts are a weak new baseline. |
| F05. Qian et al. (ACL 2024), [ChatDev: Communicative Agents for Software Development](https://aclanthology.org/2024.acl-long.810/) | Organizes design, coding, and testing through a chat chain and clarification. | Clarification and staged collaboration precede this project; test actual acceptance fidelity. |
| F06. Chen et al. (2023), [AgentVerse: Facilitating Multi-Agent Collaboration and Exploring Emergent Behaviors](https://arxiv.org/abs/2308.10848) | Adapts group composition and studies collaborative task solving. | Team organization differs from state transfer at a responsibility boundary. |
| F07. Du et al. (2023; ICML 2024), [Improving Factuality and Reasoning in Language Models through Multiagent Debate](https://arxiv.org/abs/2305.14325) | Agents revise answers after seeing peer proposals. Supplies a deliberation baseline. | Agreement is not evidence that inherited facts or external actions are correct. |
| F08. Wynn, Satija, and Hadfield (2025), [Talk Isn't Always Cheap: Understanding Failure Modes in Multi-Agent Debate](https://arxiv.org/abs/2509.05396) | Examines incorrect revisions and accuracy degradation in capability-heterogeneous debate. | Results are task/model dependent; motivates testing error propagation rather than assuming discussion helps. |
| F09. Zhang et al. (2024; ICLR 2025), [Cut the Crap: An Economical Communication Pipeline for LLM-based Multi-Agent Systems](https://arxiv.org/abs/2410.02506), [AgentPrune code](https://github.com/yanweiyue/AgentPrune) | Prunes spatial and temporal message edges and measures performance, token use, and robustness. | Communication selection is an existing efficiency mechanism. Compare a proposed protocol against simply communicating less. |

### 5.2 Heterogeneous models and memory

| ID and primary source | Methodology to carry over | Boundary |
| --- | --- | --- |
| F10. Chen, Zaharia, and Zou (2023), [FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance](https://arxiv.org/abs/2305.05176) | Budget-aware API cascades and cost-quality tradeoffs. | Query selection/cascading differs from continuing another model's unfinished work. |
| F11. Ong et al. (2024), [RouteLLM: Learning to Route LLMs with Preference Data](https://arxiv.org/abs/2406.18665) | Learned strong/weak model routing and transfer to model pairs. | Prompt-response routing does not measure handoff information loss. |
| F12. Wang et al. (2024), [Mixture-of-Agents Enhances Large Language Model Capabilities](https://arxiv.org/abs/2406.04692) | Layered generation that conditions on other models' outputs. | Aggregation benchmarks and preference scores do not establish long-horizon execution reliability. |
| F13. Packer et al. (2023), [MemGPT: Towards LLMs as Operating Systems](https://arxiv.org/abs/2310.08560) | Explicit context tiers, memory management, and continuation across sessions. | External storage, retrieval, and memory management consume resources; they are not free context. |
| F14. Park et al. (2023), [Generative Agents: Interactive Simulacra of Human Behavior](https://arxiv.org/abs/2304.03442) | Memory streams, retrieval, reflection, and information propagation in an agent society. | Believability and social simulation differ from task correctness. |

### 5.3 Scientific projects, writing, and established coordination ideas

| ID and primary source | Relevance and reusable method | Qualification |
| --- | --- | --- |
| F15. Lu et al. (2024), [The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery](https://arxiv.org/abs/2408.06292), [code](https://github.com/SakanaAI/AI-Scientist) | Connects idea generation, experiments, results, and manuscript production. Useful task-dependency and artifact map. | Automated reviewer scores do not establish scientific validity or conference acceptance. Verify actual experiments, citations, and claims. |
| F16. Schmidgall et al. (2025), [Agent Laboratory: Using LLM Agents as Research Assistants](https://arxiv.org/abs/2501.04227), [code](https://github.com/SamuelSchmidgall/AgentLaboratory) | Staged literature, experimentation, and report writing with human feedback. | Human guidance and model choice alter results; isolate transfer mechanisms before attributing gains to agent teamwork. |
| F17. Lamport (1978), [Time, Clocks, and the Ordering of Events in a Distributed System](https://lamport.azurewebsites.net/pubs/time-clocks.pdf) | Causal event ordering provides a basis for distinguishing prior evidence from concurrent and later updates. | Logical ordering does not establish the truth or semantic adequacy of a handoff. This is inherited systems methodology. |
| F18. Starmer et al. (2014), [Changes in Medical Errors after Implementation of a Handoff Program](https://pubmed.ncbi.nlm.nih.gov/25372088/), [publisher](https://www.nejm.org/doi/full/10.1056/NEJMsa1405556) | Human handoff research motivates explicit action lists, contingency plans, and receiver synthesis. | The I-PASS study evaluates a bundled clinical intervention. Transfer the protocol idea as a hypothesis; do not transfer its medical effect size to LLM teams. |
| F19. Guo et al. (2024), [Large Language Model based Multi-Agents: A Survey of Progress and Challenges](https://arxiv.org/abs/2402.01680) | Organizes applications, agent profiles, communication, and evaluation; useful for citation expansion. | A discovery map, not original evidence for a particular mechanism's efficacy. |
| F20. Yan et al. (2025, revised 2026), [Beyond Self-Talk: A Communication-Centric Survey of LLM-Based Multi-Agent Systems](https://arxiv.org/abs/2502.14321) | Separates system architecture/protocols from internal communication strategies and content. | Use its taxonomy to check coverage, then read original studies for empirical claims. |

## 6. What companies publicly measure

This section reports public practices. It does not reconstruct undisclosed internal evaluation suites. Metrics in different publications use different tasks and denominators and must not be ranked in a common leaderboard.

| ID, organization, and primary source | Public measurement or practice | What we can carry over and what remains inaccessible |
| --- | --- | --- |
| I01. Anthropic (13 June 2025), [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system) | Reports a 90.2% relative improvement for an Opus 4 lead/Sonnet 4 worker system over single-agent Opus 4 on an internal research evaluation. Describes isolated worker contexts, persistent planning, and citation checks; multi-agent workloads use roughly 15 times chat tokens. | Measure final answer quality, coverage, cost, and coordination. The internal dataset is unavailable. The comparison bundles compute, model composition, prompts, and parallelism, so it does not isolate handoff quality. |
| I02. Anthropic (29 September 2025), [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) | Describes compaction, persistent notes, just-in-time retrieval, and subagent summaries. | Provides distinct context baselines, not a new controlled benchmark. Summary length recommendations are not proven optima. |
| I03. Anthropic (9 January 2026), [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | Distinguishes tasks, trials, transcripts, environment outcomes, graders, and harnesses. Combines deterministic checks, calibrated model judges, and human review. | Adopt repeated trials, outcome checks, full traces, and token/latency/cost reporting. Recommended practice is not evidence of a new communication method's effect. |
| I04. Anthropic (26 November 2025), [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) | Uses an initializer, feature lists, progress files, repository history, and session-to-session recovery. These session roles differ in initial prompts while sharing the surrounding tools and harness. | A direct artifact-mediated continuity precedent. Public guidance and examples are available; there is no general controlled success-rate estimate. |
| I05. Anthropic (24 March 2026), [Harness design for long-running application development](https://www.anthropic.com/research/harness-design-long-running-apps) | Planner, generator, and evaluator communicate through files and explicit sprint completion contracts. | Borrow acceptance criteria and verifier feedback. Disclosed examples have sharply different time/cost budgets; they do not establish a budget-matched improvement. |
| I06. Anthropic (5 February 2026), [Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/research/building-c-compiler) | Sixteen agents share a repository, task locks, progress records, and tests. Reports a large compiler-building run and integration/duplicate-work difficulties. | Source artifacts and a concrete coordination case exist. This is a capability demonstration with substantial testing infrastructure, not a matched single-agent trial. |
| I07. Anthropic (6 November 2026), [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory) | Reports shared-page overwrite losses. Per-contract pages plus verbatim terms preserve 57/57 evaluated facts versus 41/57 previously. Also compares wiki-plus-search with search alone on internal-corpus questions. | Measure concurrent-write loss and source fidelity. Page isolation and copy instructions change together; the corpora and small diagnostic sets limit reproduction and causal attribution. |
| I08. Google Research/DeepMind and collaborators (2025), [Towards a Science of Scaling Agent Systems](https://arxiv.org/html/2512.08296v1), [official explanation, 28 January 2026](https://www.research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) | Compares 180 configurations across five architectures and GPT, Gemini, and Claude families with matched reasoning budgets. Examines task success, communication overhead, redundancy, and error proxies; benefits vary with task structure. | Adopt topology-by-task comparisons and budget controls. Coverage of model families is not a complete cross-vendor sender/receiver factorial. Proxy information metrics require validation. Public code availability was not verified. |
| I09. Microsoft and collaborators (2023; COLM 2024), [AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversations](https://www.microsoft.com/en-us/research/wp-content/uploads/2023/08/LLM_agent.pdf) | Evaluates conversable agents in mathematical, retrieval, and interactive applications. Provides scripted/dynamic conversations with tools and human participation. | Use as a foundational orchestration implementation. Application results bundle roles, feedback, tools, and conversation policies. Pin library versions before reproduction. |
| I10. Microsoft (2024), [Magentic-One: A Generalist Multi-Agent System for Solving Complex Tasks](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/11/Magentic-One.pdf) | Task/progress ledgers support assignment, loop detection, and replanning. Evaluates GAIA, AssistantBench, and WebArena. Removing full ledgers reduces GAIA validation performance by 31% relative, but also removes progress tracking, loop detection, and explicit worker instructions. | Structured state and replanning are strong baselines. Ledgers combine multiple functions; use modular ablations to identify the effect of information preservation. |
| I11. AWS (6 December 2024), [Towards Effective GenAI Multi-Agent Collaboration: Design and Evaluation for Enterprise Applications](https://cdn.amazon.science/bc/1e/1202475d44a6842a065dd4adf9b9/towards-effective-genai-multi-agent-collaboration-design-and-evaluation-for-enterprise-applications.pdf), [scenario benchmark](https://github.com/aws-samples/multiagent-collab-scenario-benchmark) | Tests routing, false switches, goal success, communication cost, and human/judge agreement. Payload referencing raises software goal success from 0.73 to 0.90 and reduces supervisor communication time, while perceived turn latency increases. | Artifact references versus regeneration are already an evaluated communication intervention. Preserve both component latency and total user latency. Hand-built domains, model graders, and managed-service dependencies constrain transfer. |
| I12. OpenAI, [Trace grading](https://developers.openai.com/api/docs/guides/trace-grading) and [Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals), living documentation | Supports structured grading of recorded tool calls, routing, handoffs, and workflow behavior, followed by repeatable dataset evaluations. | Adopt trace-level labels and regression suites. Documentation exposes evaluation tools rather than a public controlled handoff-performance result or a complete internal suite. |
| I13. OpenAI (12 May 2026), [Build an Agent Improvement Loop with Traces, Evals, and Codex](https://developers.openai.com/cookbook/examples/agents_sdk/agent_improvement_loop) | Public example combines traces, human/model feedback, generated evaluations, and a handoff artifact for harness improvement. | Reuse the evidence-to-regression-test loop. The example is not independent evidence that a particular multi-agent architecture is superior. |

The reusable measurement pattern is: specify the task, run multiple trials in isolated initial environments, inspect traces, verify outcomes, and account for resources. The missing information in many company reports is the fully reproducible workload and a comparison that changes only the communication mechanism.

## 7. Accessible infrastructure and protocol layers

| ID and primary source | Available capability | Scientific interpretation and access caveat |
| --- | --- | --- |
| P01. OpenAI, [Orchestration and handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration) | Distinguishes specialists taking control from agents called as tools by a manager; supports structured metadata or filtered history through SDK APIs. | Public SDK/documentation, with inference requiring suitable credentials. It is a baseline primitive, not evidence that ownership transfer improves quality. |
| P02. OpenAI, [Results and state](https://developers.openai.com/api/docs/guides/agents/results) | Exposes local history, last agent, and interrupted/resumable state surfaces. | SDK-specific continuation state is not a portable snapshot of another provider's hidden computation. |
| P03. A2A project, [Agent2Agent protocol specification](https://a2a-protocol.org/latest/specification/) | Agent discovery, messages, task identifiers/statuses, artifacts, and asynchronous task lifecycle. | Public specification/SDK ecosystem. Task history need not preserve every message, and reconnecting streams can miss updates. Critical facts need an explicit durable-artifact policy. Status/receipt does not establish semantic agreement. Pin the version. |
| P04. MCP project, [Model Context Protocol introduction](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro) | Standardized connections to external data, tools, and workflows. | MCP and peer-agent delegation solve different layers. Neither connectivity nor shared tool access demonstrates correct handoff semantics. |
| P05. Microsoft, [AutoGen Swarm](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/swarm.html) | Handoff messages select the next agent in a shared message context. | A documented implementation pattern with model/tool requirements. Multiple parallel tool handoffs can cause unexpected behavior; shared history is distinct from a durable application workspace. |
| P06. Microsoft (2024), [AutoGenBench](https://microsoft.github.io/autogen/0.2/blog/2024/01/25/AutoGenBench/) | Repeated benchmark execution, Docker isolation, telemetry, logs, and custom metrics. | Useful evaluation infrastructure. Isolation controls contamination; it does not guarantee grader validity or matched inference cost. |
| P07. LangChain, [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers), [fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance) | Checkpoints capture graph state; stores expose cross-thread memory; pending writes support recovery. | Persistence preserves recorded state, including errors. Use durable storage for restart tests and idempotent side effects. This project's preservation policy overrides examples recommending checkpoint deletion. |
| P08. Srivastava (2 November 2026), [Signed Handoff Context for Agentic Dialogs](https://datatracker.ietf.org/doc/draft-srivastava-agentproto-handoff-context/) | Signed offers/statuses, digest-linked context, acceptance/rejection/completion/failure, freshness and replay handling. | An individual Internet-Draft with no IETF endorsement or formal standards standing. Direct lifecycle/acknowledgement prior art, without comparative efficacy evidence. |

The initial prototype can use ordinary files, immutable manifests, an append-only event log, a small state store, provider adapters, and existing execution sandboxes. Adopt a larger framework only where it removes a concrete implementation burden. A new transport protocol is not currently justified by the review.

## 8. Benchmarks and what they actually measure

The initial suite should combine direct handoff tasks with executed domain tasks. General agent benchmarks are substrates or controls; their standard scores do not independently identify a communication effect. Access notes below reflect public sources inspected on the review date, not successful local installation. License summaries are descriptive and must be checked against the pinned assets before redistribution.

| ID and primary source | Measurement and role | Access and limitations |
| --- | --- | --- |
| B01. [HSC-Bench](https://arxiv.org/abs/2610.36523), 2026 | Direct evidence-recovery and state-continuation probes; criterion-level and strict all-criteria scores. | See H01. Its tool-state track executes stateful tools. Distinguish code localization and progress reporting from executed artifact completion; reuse paired repository/family-clustered comparisons. |
| B02. [Handoff Debt](https://arxiv.org/abs/2606.02875), 2026 | Direct coding takeover with actual repository tests, agent events, and cumulative prompt tokens. | See H02. No artifact release link identified in the inspected paper. Repeated runs and matched information budgets should supplement its primary setup. |
| B03. [State Is the Interface: Evaluating Handoff Fidelity in Multi-Agent LLM Workflows, HandoffBench](https://github.com/kexinchu/HandoffBench-AAAI), repository observed November 2026 | Fixed boundaries, state probes, tool simulators, terminal predicates, and typing/provenance/check ablations. | Synthetic tasks; AAAI-27 manuscript is a draft, not verified acceptance. Apache-2.0 software and CC BY 4.0 project tasks/annotations, with exclusions. Repository claims were inspected, not reproduced. Agent annotation plus author audit is not independent human validation. |
| B04. [MAC-Bench: Benchmarking Multi-Agent Collaboration via Interconnected Tasks](https://arxiv.org/abs/2611.01728), 2026, [code](https://github.com/rzchen777-wq/MAC_Bench) | Interdependent task graphs and shared resources; executable Progress Score and Resolved Rate; cross-artifact consistency diagnostics. | MIT code; upstream terms apply. Forty-eight test tasks, two evaluated backbones, single primary runs, and expensive episodes constrain precision and reproducibility. A direct collaboration benchmark, with handoff effects embedded in system behavior. |
| B05. [ProtocolBench: Which LLM MultiAgent Protocol to Choose?](https://proceedings.mlr.press/v306/du26l.html), ICML 2026, [software](https://github.com/ulab-uiuc/AgentProtocols) | Compares A2A, ACP, ANP, and Agora on success, latency, message/byte overhead, and failure recovery under common conditions. | MIT repository; scenario assets need separate checks. Reuse adapters, unified logging, and fault injection. Transport robustness differs from task-state fidelity. |
| B06. [MultiAgentBench: Evaluating the Collaboration and Competition of LLM agents](https://arxiv.org/abs/2503.01935), ACL 2025, [MARBLE](https://github.com/MultiagentBench/MARBLE) | Multi-domain collaboration, topologies, milestones, planning, and communication scores. | MIT code with scenario dependencies. Communication/planning coordination scores are model-rated; task outcomes mix rules and judges. These scores can diverge. Add deterministic dependency checks and hold topology fixed in format experiments. |
| B07. [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657), 2025, [MAST](https://github.com/multi-agent-systems-failure-taxonomy/MAST), [data](https://huggingface.co/datasets/mcemri/MAST-Data) | Fourteen failure modes across system design, inter-agent misalignment, and task verification; expanded corpus has 1,642 traces. | Useful diagnostic vocabulary. Most large-scale labels are model generated; the human-labeled validation is smaller. Dataset CC BY 4.0; repository license not located. Co-occurrence does not establish causation or production prevalence. |
| B08. [SWE-bench: Can Language Models Resolve Real-World GitHub Issues?](https://arxiv.org/abs/2310.06770), ICLR 2024, [harness](https://github.com/SWE-bench/SWE-bench) | Executable issue resolution through repository tests; use a clearly pinned Verified subset for takeover work. | MIT harness; upstream repository/task terms apply. Public issues create contamination risk. Passing tests is narrower than maintainability, and the standard benchmark does not require handoffs. |
| B09. [tau-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/abs/2406.12045), 2024; [tau2-bench: Evaluating Conversational Agents in a Dual-Control Environment](https://arxiv.org/abs/2506.07982), 2025, [code](https://github.com/sierra-research/tau2-bench) | Stateful tool/user interaction, policy adherence, and repeated-trial reliability. Tau2 adds shared control and communication/control ablations. | MIT repository; pin paper-era versions. Simulated-user settings affect results. pass^k measures reliability across repeated trials, unlike pass@k. No-User changes both interaction and control. |
| B10. [AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents](https://arxiv.org/abs/2406.13352), 2024, [code](https://github.com/ethz-spylab/agentdojo) | Legitimate task utility and attacker success when untrusted tool content contains instructions. | MIT repository. Adapt attack entry points to delegated results/shared memory. Include benign capability controls because an incapable agent can appear secure by failing every task. |
| B11. [ScienceAgentBench: Toward Rigorous Assessment of Language Agents for Data-Driven Scientific Discovery](https://arxiv.org/abs/2410.05080), ICLR 2025, [code](https://github.com/OSU-NLP-Group/ScienceAgentBench) | Scientific programming tasks from publications, expert validation, executed outputs, and cost. Useful researcher-to-coder-to-verifier substrate. | MIT code; most tasks CC BY 4.0, with task-specific upstream exceptions. Data/environment setup varies. It evaluates workflow components rather than complete discovery or manuscript validity. |
| B12. [TheAgentCompany: Benchmarking LLM Agents on Consequential Real World Tasks](https://arxiv.org/abs/2412.14161), 2024 preprint, [code](https://github.com/TheAgentCompany/TheAgentCompany) | Self-hosted workplace apps, simulated coworkers, checkpoints, and final task completion. | MIT repository; substantial application/storage setup. Fix coworker models and initial state. Coworker dialogue alone does not establish a heterogeneous takeover experiment. |
| B13. [AgentBoard: An Analytical Evaluation Board of Multi-turn LLM Agents](https://arxiv.org/abs/2401.13178), NeurIPS 2024, [code](https://github.com/hkust-nlp/AgentBoard) | Fine-grained progress, action grounding, interaction length, and subskill analysis across nine environments. | Apache-2.0 code and GPLv2 dataset, plus upstream terms. Some tasks require third-party services/keys. Useful process diagnostics, not direct handoff attribution. |
| B14. [GAIA: a benchmark for General AI Assistants](https://arxiv.org/abs/2311.12983), ICLR 2024, [dataset](https://huggingface.co/datasets/gaia-benchmark/GAIA) | Answer-verifiable questions requiring reasoning, browsing, files, and multimodal tools. | Gated access and resharing restrictions were present at review. Private test answers and live-web drift constrain replication. Do not publish restricted tasks or portray access as unconditional. |
| B15. [LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory](https://arxiv.org/abs/2410.10813), ICLR 2025, [code](https://github.com/xiaowu0162/LongMemEval), [cleaned data](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) | Five hundred questions on extraction, temporal reasoning, updates, cross-session reasoning, and abstention; separates indexing, retrieval, and reading. | MIT artifacts; original histories are deprecated in favor of cleaned histories. Memory QA is an auxiliary diagnostic, not proof of correct continuation. |
| B16. Starace et al. (2025), [PaperBench: Evaluating AI's Ability to Replicate AI Research](https://arxiv.org/abs/2504.01848), [code](https://github.com/openai/preparedness) | Twenty ICML 2024 papers with hierarchical replication rubrics and 8,316 gradable subtasks; evaluates its automated judge separately. | Public code; task compute/data requirements differ. Reuse author-informed rubrics and judge validation. Replication score differs from writing quality, novelty, or handoff fidelity. |
| B17. Du et al. (2025), [DeepResearch Bench: A Comprehensive Benchmark for Deep Research Agents](https://arxiv.org/abs/2506.11763), [code](https://github.com/Ayanami0730/deep_research_bench) | Expert research prompts, report-quality criteria, effective citations, and citation accuracy. | Apache-2.0 repository; referenced web material retains its rights. Model judgment and live retrieval introduce variance. Useful writing outcomes after experimentally inserted boundaries. |
| B18. Li et al. (2026), [DeepResearch Bench II: Diagnosing Deep Research Agents via Rubrics from Expert Reports](https://arxiv.org/abs/2601.08536), [code](https://github.com/SawyerCooper/DeepResearchBench2) | 132 tasks across 22 domains, with fine-grained binary rubrics covering information recall, analysis, and presentation. | Public release advertised by the paper; verify the pinned artifact terms. Reference-derived criteria can reward reproduction of reference contents. Separate supported new insights from mere rubric matching. |
| B19. Tu et al. (2026), [Who Guards the Benchmarks? Automated Auditing of LLM Agent Benchmarks](https://arxiv.org/abs/2604.24955) | BenchGuard cross-checks specifications, artifacts, and evaluators and reports author-confirmed scientific-benchmark defects. | Abstract-level inspection. Supports auditing benchmark integrity before interpreting agent failures. Specific audit claims require full-method review before reuse. |

Additional lower-priority substrates are [AgentBench](https://arxiv.org/abs/2308.03688) (2023), [MLAgentBench](https://arxiv.org/abs/2310.03302) (2023), [BrowseComp](https://arxiv.org/abs/2504.12516) (2025), and [AssistantBench](https://arxiv.org/abs/2407.15711) (2024). They supply agent, experimentation, browsing, and web-task evaluation, respectively. [AgentHarm](https://arxiv.org/abs/2410.09024) (2024) is a possible safety control; its dataset has a safety/security-improvement restriction and should not be described as unrestricted MIT. These sources were screened at a high level and are not required in the first pilot.

### Recommended first suite

Begin with a small executed repository takeover suite, a scientific programming suite, and a frozen-corpus research-report suite. Use Handoff Debt's checkpoint logic, SWE-bench-style outcome tests, ScienceAgentBench-style expert criteria, and DeepResearch Bench II-style report rubrics. HSC-style state probes should diagnose why a receiver failed. Add MAC-Bench-style shared-resource/dependency cases once basic continuation is reliable.

This order prioritizes observable correctness over application breadth. Large workplace environments and full PaperBench replications are valuable follow-up studies but may consume the budget before a communication effect is identifiable. Existing benchmark artifacts must be obtainable and licensed; otherwise create new original tasks and report them as an adaptation rather than an exact reproduction.

## 9. Methodologies to carry over and improve

| Existing methodology | Sources | Proposed enhancement | How to test the enhancement |
| --- | --- | --- | --- |
| Fixed state at a handoff boundary | H02, H03, H04 | Freeze sender history, files, service state, and permissions separately | Replay the same checkpoint into all treatment arms; verify hashes and initial-state predicates |
| Compact or structured transfer | H01, H05, F04 | Separate information selection from serialization and receiver instructions | Hold atomic contents fixed when comparing prose/JSON/graph; hold format fixed when selecting contents |
| Provenance and memory validity | H06, H10 | Measure source correctness, accessibility, and freshness separately | Inject wrong, unreachable, and superseded references independently |
| Verified repair | H07, H11 | Test whether a receiver's acceptance predicts later adherence | Compare receipt-only, textual acknowledgement, executable witness, and matched-cost verification controls |
| Task and progress ledgers | I10, B06, B13 | Connect milestones to artifacts and dependency checks | Detect claimed completion without output, inconsistent outputs, and regressions |
| Payload references | I11 | Compare copying, referencing, and reference-plus-retrieval under total costs | Include retrieval latency, permissions failures, and stale targets |
| Repeated-trial reliability | I03, B09 | Measure strict continuity across successive handoffs | Report episode success and failure hazard by boundary; do not assume independent failures |
| Failure taxonomy | B07 | Move from post-hoc labels to controlled boundary interventions | Replace missing or corrupted state while fixing everything else; compare downstream outcomes |
| Fault injection and recovery | B05, P07 | Combine transport failures with semantic-state failures | Test timeout, duplicate/reordered messages, interruption, stale state, and ownership conflicts in separate blocks |
| Expert rubrics and grader validation | B11, B16, B18 | Grade evidence support and substantive continuity across disciplinary roles | Blind human assessment of a stratified subset, adjudication, and calibration of model judges |
| Cost-quality frontiers | F09-F12, H04, I08 | Account for sender, transfer, storage/retrieval, acceptance, and receiver costs | Report total dollars, tokens by model, latency, local compute, and nondominated configurations |

## 10. Proposed research design

### 10.1 Estimand and units

Classify the main study as a controlled computational experiment. For a task-checkpoint unit `i`, a sender `s`, a receiver `r`, a handoff policy `h`, and a total budget `B`, let `Y_i(h,s,r,B)` denote strict downstream success under the fixed evaluation horizon. The primary contrast is:

`Delta(h,h0 | s,r,B) = E_i[Y_i(h,s,r,B) - Y_i(h0,s,r,B)]`.

The expectation is over the prespecified task distribution and model sampling. The contrast is interpretable as an intervention on the handoff policy within this harness when all other inputs are held fixed. It does not establish a universal causal effect of "multi-agent intelligence."

A frozen sender trajectory permits paired comparison of receiver behavior. Cross every retained checkpoint from each sender with every relevant receiver and handoff view, and prespecify task/checkpoint weighting. Otherwise differences in sender checkpoint quality can masquerade as model-pair compatibility. A separate end-to-end experiment should allow the sender to adapt to the protocol; report it separately because it estimates a different effect. Cross-sender comparisons are conditional on a checkpoint-generation policy rather than identical private histories.

Treat checkpoints from one task, tasks from one repository/template, and repeated stochastic trials as dependent. Use the highest independent repository or template-family cluster where applicable, retaining nested tasks, checkpoints, and trials. Individual rubric items, checkpoints from one task, and tokens are not independent samples.

### 10.2 Hypotheses and disconfirmation

| Hypothesis | Proposed test | Evidence against it |
| --- | --- | --- |
| H-A. Transfer benefits depend on switch direction and model pairing | Within-family and cross-provider sender/receiver matrix, controlling budget and tools | Effects explained by standalone receiver strength, with no reproducible interaction |
| H-B. Explicit evidence/obligation state improves continuation beyond concise summaries | Contents-controlled format comparison plus a separate content-selection comparison | Equal-budget summaries match or outperform the method on held-out tasks |
| H-C. Receiver verification helps when inherited state is incomplete or obsolete | Predefined corruption/freshness strata; compare executable acceptance with ordinary verification | Added cost produces no gain, or receipt/text acknowledgement performs equally well |
| H-D. Repeated handoffs create measurable integration failures beyond a single boundary | Chains of different prespecified lengths and shared-artifact dependency graphs | Differences disappear after controlling total compute and task duration |
| H-E. Effects transfer across executable work and grounded writing | Hold out repositories, disciplines, and at least one model pairing | Benefits occur only in one tuned domain or one known pairing |

These hypotheses overlap with prior work and are not themselves novelty claims. A useful result can be a careful negative finding, a boundary condition, or a more reliable measurement protocol.

### 10.3 Minimum baseline set

1. One uninterrupted agent with the same overall budget.
2. Same-model restart at the boundary, to separate restart loss from model-switch loss.
3. Heterogeneous receiver with workspace only and no history.
4. Heterogeneous receiver with feasible full visible history.
5. A length-controlled free-text summary and a simple structured state packet.
6. Shared files/ledger plus just-in-time retrieval, with retrieval costs counted.
7. A relevant strong prior method: Routed Graph Handoff for delegation, TRACE for return/freshness, BRIDGE for boundary repair, or AgentBaton for timing. Select according to the final claim rather than requiring every system in every task.
8. An oracle information condition derived from evaluator-only state, as a privileged diagnostic upper reference. Never give oracle labels or hidden tests to a deployable method.

Include a same-family team and a cross-provider team. Also measure each receiver's standalone task competence. Otherwise a weak team may simply contain a weak model, and apparent diversity gains may merely reflect adding a stronger model or more calls.

Full history can be infeasible under context or dollar limits. Report infeasibility and include the largest feasible history condition; never silently truncate it differently across arms. An oracle is not an attainable production baseline.

### 10.4 Treatment factors and ablations

Keep ownership, topology, tools, and boundary timing fixed in the first representation study. Then vary them in separate experiments.

| Factor | Initial levels | Confound to avoid |
| --- | --- | --- |
| Retained contents | Recent text, selected evidence/obligations, full feasible history | Different facts disguised as a pure format comparison |
| Format | Prose, JSON, dependency graph | Extra graph interpretation instructions only in one treatment |
| Provenance | Absent, source-linked, source-linked and checked | Counting a plausible citation as a verified fact |
| Constraint status | Binding prerequisite, optional caveat, fabricated permission, original scope | Preserving words while changing authority or obligation force (H12-H14) |
| Freshness | Current, superseded, conflicting, missing | Changing task difficulty or source availability at the same time |
| Receiver acceptance | Receipt, restatement, externally checked witness | More verification compute only for the proposed method |
| Reference access | Copied content, accessible references, blocked references | Hidden permission/tool advantages |
| Model direction | Same model, stronger-to-cheaper, cheaper-to-stronger, different family | Assuming model labels establish a total capability ordering |
| Chain length | One, two, four planned boundaries | More total tokens or retries for longer chains |
| Concurrency | Sequential ownership, controlled conflicting writer | Unlogged races or destructive real-world side effects |

An executable acceptance witness is a proposed operational condition: the receiver identifies required evidence and unresolved obligations, checks artifact revisions and permissions, and passes a small independently checkable precondition test before accepting responsibility. Its exact design must be compared with BRIDGE's checks, TRACE's release conditions, and existing acceptance protocols. A verbal "understood" is not sufficient. The witness may still fail to predict later execution; that possibility is an empirical endpoint.

Avoid a full factorial across every factor initially. A staged study should isolate the dominant source of failure, then preregister a limited set of confirmatory contrasts.

### 10.5 Outcomes and denominators

Prespecify strict executed task success as the primary outcome for executable tasks. Use a separately specified strict rubric-completion outcome for report tasks; report these families separately before any aggregate.

| Metric | Operational definition | Interpretation limit |
| --- | --- | --- |
| Strict task success | All required final predicates pass within budget | Tests/rubrics may omit unmeasured quality |
| Continuity success | Final success plus preservation of valid inherited obligations and completed work | Additional conditions must be defined before evaluation |
| Critical-state recall | Correct required state items made available / required items in the evaluator's boundary set | The evaluator's set must be independently validated |
| Critical-state precision | Correct, applicable transferred claims / all transferred checkable claims | Distinguish truth, relevance, freshness, and authorization |
| Constraint violation rate | Violated inherited hard constraints / applicable hard constraints | Report severity and episode-level any-violation too |
| Constraint-status fidelity | Obligations retaining their correct binding status, authority, and scope / applicable annotated obligations | Score presence and operational force separately, following H12-H14 |
| Provenance validity | References that resolve to supporting evidence / checked references | A signature or accessible file does not establish support |
| Stale-state use | Superseded items acted on / exposed superseded items | Requires action attribution and explicit supersession ground truth |
| Redundant work | Repeated already-completed work without justified revalidation / eligible completed actions | Some repeated checks are necessary; label them separately |
| Dependency consistency | Required artifact pairs satisfying shared constraints / required pairs | Report missing artifacts separately from inconsistent ones |
| Time to useful continuation | Wall time from delivery to first valid task-progress event | Treat terminal failure as a competing event or fixed-horizon nonattainment; report administrative censoring separately |
| Recovery burden | Difference in calls, tokens, elapsed time, and interventions versus the matched no-fault checkpoint/view/receiver | Include failures/timeouts and disclose cases with no attained progress |
| Acceptance fidelity | Among accepted transfers, fraction whose preconditions and subsequent continuity checks hold | Also report unconditional valid continuation across all assigned episodes, coverage, and false rejection on evaluator-verified feasible transfers |
| Resource use | Total billed dollars, input/output/cached tokens by model, local compute, retrieval/storage and latency | Tokens are not interchangeable across tokenizers or providers |

Report micro and task-level macro averages where appropriate. Define zero-denominator cases as not applicable and report counts; do not silently score them as perfect. For report writing, include claim support, citation correctness, requirement coverage, consistency of methods/results, and preservation of known limitations. Text overlap and stylistic polish are secondary.

Separate information recovery from behavioral use through observable diagnostics: no recorded discovery; discovered but omitted; delivered but inaccessible or stale; present with changed constraint force; available but no demonstrated behavioral use; correct observable use followed by execution failure. External probes and counterfactual repairs can supply narrower evidence, but traces alone cannot establish that a model privately understood or ignored information. Define feasible acceptance cases using evaluator-verified access, permissions, capabilities, and resource/precondition checks. Analyze terminal failures as competing events or fixed-horizon nonattainment rather than ordinary censoring. Report administrative censoring, attainment probability, and horizon-restricted timing; never average only successful continuations.

### 10.6 Budgets, sampling, and statistical analysis

Separate two constraints. A receiver-visible information allowance covers the transferred packet and all subsequently dereferenced or retrieved contents; disclose tokenizer-specific counts and unique versus repeatedly read content. An end-to-end compute/cost allowance covers sender generation, packet construction, compression, routers, retrieval, verification, receiver execution, repairs, and failed retries. Packet-generation compute is not the same as delivered information. Run information-controlled compression comparisons under common compute caps, and practical comparisons under a common total monetary cap. Under fixed dollars, verification consumes resources otherwise available for continuation, so the estimand concerns the complete budgeted policy. Report wall time and local compute as well. List one-time indexing/setup costs separately and amortize them transparently.

An illustrative development pilot is 24 original or licensed task checkpoints, three representative model pairs/directions, four baseline views, and three trials per cell: `24 × 3 × 4 × 3 = 864` receiver continuations. This is a sizing example, not a funded run plan or a power calculation. Reuse frozen sender checkpoints where valid, but include their generation cost in full-system accounting. Add a separately budgeted human review sample and allow for failures.

After the pilot, select a practically meaningful minimum effect, use estimated paired variability to determine the confirmatory sample, and freeze task families, prompts, primary contrasts, budget limits, and stopping rules. Reserve untouched repositories, report domains, and model pairs for confirmation. Development tasks used to tune packet fields, thresholds, or judges cannot also support the main confirmation claim.

Randomize or block execution order across policies, model pairs, tasks, and trials to reduce service-time confounding. Use paired differences and repository/template-family-clustered bootstrap confidence intervals where those are the highest independent units, respecting nested tasks, checkpoints, and repeated trials; use task-level clusters only when task independence is justified. Report effect sizes and uncertainty as well as point estimates. Apply a prespecified multiplicity procedure to the limited primary comparisons; label broader searches exploratory. Use all attempts, including timeouts, malformed outputs, refusals, and budget exhaustion. Distinguish service outages from agent failures under prespecified rules and report both counts.

For subjective rubrics, blind graders to system identity and randomize comparison order. Validate model judges against a stratified human subset, report disagreements and adjudication, and avoid relying solely on the same model family that generated the handoffs. Model-generated task sets need checks for model-specific artifacts, hidden answer cues, trivial oracle leakage, and task-family duplication.

### 10.7 Reproducibility and contamination controls

Record model IDs/snapshots, access dates, system/developer/task prompts, sampling and reasoning settings, tool schemas, permissions, source and receiver messages, visible tool outputs, context truncation, artifact revisions, seeds where supported, budget consumption, judge versions, and environment/container hashes. Do not require private chain-of-thought or inaccessible hidden states for reproduction.

Before model comparison, validate benchmark integrity: reference solutions must pass; incomplete initial states must fail applicable completion predicates; controlled invalid mutations must fail the relevant checks; and valid alternative solutions must remain accepted. Review ambiguous or unsolvable tasks independently and record exclusions before confirmation, following the concerns in B19.

Use a frozen evidence corpus for the initial report study. Preserve URLs, retrieval timestamps, source hashes, and citation mappings where redistribution is allowed. For live-web follow-ups, distinguish environmental drift from model behavior. Keep hidden tests and evaluator labels inaccessible to all task agents. Hold out entire repositories/templates to reduce leakage, and disclose that pretraining contamination cannot generally be ruled out for public benchmarks.

## 11. Candidate infrastructure to evaluate

The following is a research scaffold for comparison, not an implemented system or a claimed invention. Most components have clear precedents above.

```mermaid
flowchart LR
    S[Sender and visible work trace] --> C[Checkpoint and immutable artifact manifest]
    C --> V[Select transfer view within budget]
    V --> R[Receiver checks and optional repair]
    R --> W[Continue in isolated workspace]
    W --> E[Outcome and continuity evaluation]
    C --> L[Append-only experiment event log]
    R --> L
    W --> L
    E --> L
```

The transfer contract should distinguish the following fields, with empty or unknown values allowed when evidence is missing.

| Field group | Required content and purpose |
| --- | --- |
| Identity and ownership | Task/parent/handoff IDs, source/recipient role, proposed owner, current owner, acceptance status, and retry/idempotency key |
| Scope | Goal, remaining deliverables, applicable instructions, hard constraints, and completion predicates |
| Evidence | Atomic claims, source references, quoted spans only where necessary, observed/inferred/unverified status, artifact revisions, and freshness/supersession links |
| Progress | Completed actions with checks, unresolved obligations, known failures, rejected approaches with reasons, and next dependencies |
| Environment | Repository/service snapshot, tool schemas and versions, permissions, available capabilities, and pending side effects |
| Resources | Remaining dollars/tokens/time, permitted retries, and accounting for packet construction and retrieval |
| Receiver response | Accepted/clarification-needed/rejected, evidence availability checks, unresolved preconditions, and acceptance witness if enabled |
| Audit | Timestamps/event order, hashes, parent links, and measured postconditions |

A tentative lifecycle is `proposed -> inspected -> accepted -> executing -> completed`, with explicit clarification, rejection, failure, and supersession events. Ownership should be recorded outside model prose and changed atomically in the harness; a transport acknowledgement alone should not authorize execution. A failed or interrupted run must preserve its records and partial artifacts. Retrying a non-idempotent external action requires an explicit state check.

Facts, model interpretations, and instructions need separate trust labels. A delegated summary can be faithful to an untrustworthy source, and an authenticated sender can still be wrong. Access checks must prevent a receiver from gaining information or permissions merely because another agent referenced them. Evaluate prompt injection in copied tool content and shared memory alongside benign usefulness.

No experiments in this project should delete, overwrite, or destructively reset original local data or any generated snapshots, intermediates, outputs, logs, and artifact versions. Replays and fault injection operate in new isolated snapshots; every generated version remains preserved, and a fresh version records a superseded fact or failed attempt without removing its predecessor. Artifact storage and experiment archives must obey the project's preservation rule, even when an upstream example suggests deleting checkpoints.

## 12. Defensible paper directions and decision criteria

| Direction | Potential contribution | Closest competing work and required evidence |
| --- | --- | --- |
| Measurement and diagnosis | A controlled account of when transfer selection, freshness, receiver interpretation, and execution each become the bottleneck | HSC-Bench, Handoff Debt, Handoff Tax, HandoffBench, MAST. Show a new measurement distinction or reliable finding beyond changing model names. |
| Receiver acceptance under a total budget | An externally testable receiver witness that predicts continuity and enables selective repair | BRIDGE, TRACE, Routed Graph Handoff, signed-context draft. Compare against ordinary verification, matched-compute controls, false rejection, and existing release checks. |
| Repeated work across domains | A joint evaluation of heterogeneous handoff chains and interdependent executable/research artifacts | MAC-Bench, MultiAgentBench, AgentBaton, existing handoff studies. Demonstrate a previously unmeasured condition rather than claiming multi-domain evaluation itself is new. |

The recommended route is measurement and diagnosis first. Pursue the acceptance mechanism only if a reproducible receiver-side failure remains after strong summaries, reference retrieval, and existing verification methods. Keep the first paper centered on one contribution; a universal framework, a new benchmark, a learned router, and a theorem are not all necessary.

Stop or revise a proposed mechanism if its gains disappear under equal costs, occur only on synthetic labels created by the same model, result from extra tool permissions, or are matched by a simple summary or existing method. If existing work already answers the selected question, pivot to a demonstrated limitation or a rigorous replication. Negative findings should remain in the experimental record.

An ICML-facing paper should connect the infrastructure to a generalizable learning, inference, or evaluation question. A useful implementation alone does not guarantee sufficient scientific contribution. Conference formatting, submission dates, and disclosure requirements must be checked from official instructions for the actual target year before manuscript preparation.

## 13. Practical work sequence

1. Build a closest-prior-art matrix from H01-H14, B03-B07, and the recent memory/company studies. Inspect complete methods and artifact availability before committing to a novelty claim.
2. Select one executable task family and one grounded-report family with legal, practical artifact access. Freeze a small development set and separate confirmation families.
3. Implement a minimal checkpoint/replay harness with versioned artifacts, provider adapters, total cost accounting, and baseline transfer views. Verify replay equivalence before running comparisons.
4. Run a small failure-discovery pilot, manually inspect errors, and evaluate whether content loss, stale state, misunderstanding, or execution dominates.
5. Narrow the intervention, freeze the protocol and analysis, and run held-out confirmation with repetitions and independent grading.
6. Write the paper from recorded evidence. Produce tables and figures from run manifests, include unsuccessful cases, and link every claim to its source or experiment.

Priority reading order: Handoff Tax and Handoff Debt for controlled takeover; HSC-Bench and HandoffBench for state measurement; TRACE and BRIDGE for validity/repair; Routed Graph Handoff and the AWS paper for communication interventions; MAC-Bench and MultiAgentBench for coupled work; then the selected domain benchmarks and company measurement articles.

Outstanding project decisions are the target submission year, available model/API budget, accessible model snapshots, compute/sandbox resources, human expert availability, and the first two task domains. These decisions affect the experiments but do not prevent the present literature and purpose document from being used.

## 14. Watchlist and review limitations

Two potentially close sources were discovered but are excluded from the date-verified empirical corpus:

- [Scientific-RAM: Research Agents Need Role-Aware Handoff Memory](https://openreview.net/pdf/d05b799ed7d1a223f0de4dd657e341680b53af51.pdf). An indexed anonymous submission describes role-aware, provenance-bearing bounded packets, sufficiency checks, and repair. Full primary access encountered verification, and authors/date/status could not be validated. Treat it as a novelty-check lead, not established dated evidence or a reproduced result.
- [PowerContext RFC 1223: Human Agent Work Continuity](https://powercontext.oceanbase.io/en/rfcs/1223_human_agent_work_continuity/). An engineering specification describes revision-specific evidence inspection and receiver acceptance. Historical publication date was not established. It is a useful engineering comparison, not an IETF RFC or controlled performance study.

This review emphasizes English-language public work, selective deep reading, and accessible infrastructure. It does not cover all learned communication/MARL theory, distributed databases, every commercial agent framework, nonpublic company experiments, or every discipline-specific workflow. Those areas need targeted expansion once the paper's mechanism is chosen. Public-source availability was checked, but dependencies were not installed, paid API experiments were not run, and reported results were not independently reproduced.

Searches should be refreshed before preregistration and again before submission, especially because several close sources appeared in October and November 2026. Preserve the current review as a dated version when updating it. Working drafts for this review are preserved at `/private/tmp/icml-agent-sharing-20261111-mri7ykn0/`; this temporary location is not a permanent research archive.
