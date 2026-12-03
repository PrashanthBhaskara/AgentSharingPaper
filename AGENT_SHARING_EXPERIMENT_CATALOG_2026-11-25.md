# Small, verifiable experiments for agent information sharing

**Date:** 25 November 2026. **Status:** experiment catalog and proposal addendum; no agent experiments have been run. Public primary sources were inspected, but the datasets and dependencies were not installed or reproduced. Suggested sizes and budgets are starting choices, not measured difficulty, runtime, or cost.

**Companion proposal:** [Recipient-conditioned knowledge routing, version 2](ICML_RESEARCH_PROPOSAL_2026-11-11_v2.md). This catalog adds inexpensive testbeds for learning and testing transfer gain before scaling to the execution-island infrastructure. It preserves the existing proposal and its distinction between local message effects and complete sharing policies.

## 1. Recommendation

Start with **small logic grids, compact Python repairs, and small whole-class programming tasks**. These provide complementary conditions: explicit deductions, evidence about failed approaches, and dependencies between components. Use **ZebraLogic, original QuixBugs, and a screened ClassEval subset**, respectively. If ClassEval is too difficult or expensive at the chosen budget, use MBPP+ as a simpler coding pilot and report that substitution.

Begin with **24 task instances: eight per family**, selected after a separate development screen. Compare no exchange, early exchange, and late exchange. All three conditions use identical initial tasks and the same frozen outgoing messages; only delivery changes. Run repeated-sharing policies afterward. Do not start by crossing every task, message format, sharing interval, model pair, and recipient count.

The intended tasks are **solvable by one agent but offer opportunities for collaboration**. A task cannot both logically require multiple unrestricted agents and be solvable by one unrestricted agent. We want useful decomposition, competing approaches, and shared constraints, rather than making communication necessary by hiding half the input.

Every worker in the primary comparison sees the **complete task** and can submit a complete answer. Workers can prioritize different approaches. A separate division-of-labor experiment can assign components and measure integration, with the work allocation held identical across communication arms.

## 2. What counts as a known solution

A useful solution package contains a task statement, at least one valid reference answer or implementation, and a checker that accepts valid alternatives. It need not enumerate every possible answer.

- For a unique logic grid, retain the complete reference assignment and check all clues.
- For graph coloring or SAT, accept any valid assignment; comparison with one stored witness is insufficient.
- For planning, execute the action sequence and check preconditions and goals. A reference plan does not prove shortest length.
- For optimization, retain a feasible witness **and a certified optimum** if reporting optimality gaps. A best-known value is a different object.
- For code and SQL, use executable behavioral tests. A reference implementation helps construct and audit tests, but neither reference agreement on a few cases nor test passage proves correctness on every input.

All reference solutions, hidden tests, solver outputs, and grader metadata stay outside agent-visible workspaces. Publicly available answers remain a contamination risk even when hidden by our harness.

## 3. Task catalog: answer-bearing releases and generators

The nine families below already expose reference answers, reference implementations, or generators that retain a valid witness. Their **multiagent adaptations are our proposed experiments**, not features claimed by the original benchmarks.

| ID and priority | Known task and source | Available solution/checker | Proposed small unit | What agents could usefully exchange |
| --- | --- | --- | --- | --- |
| T01, start | **Zebra / logic grids:** [WildEval/ZebraLogic](https://huggingface.co/datasets/WildEval/ZebraLogic) | The public grid release displays 1,000 puzzles with solution tables. | One complete 3–4-house, 3–4-attribute puzzle, moving to five houses only if needed. | A emphasizes positional deductions; B emphasizes attribute relations and contradictions. Exchange a derived placement, eliminated alternatives, and supporting clue IDs. |
| T02, start | **Short algorithm repair:** [original QuixBugs](https://github.com/jkoppel/QuixBugs) | Forty Python/Java programs with one-line defects, tests, and corrected Python versions. | One whole Python program, including its required helpers. | A searches for the broken invariant; B constructs counterexamples and a patch. Share the concrete failing case and diagnosis, rather than only a replacement answer. |
| T03, start after screening | **Small class implementation:** [ClassEval](https://github.com/FudanSELab/ClassEval), [actual task JSON](https://github.com/FudanSELab/ClassEval/blob/master/data/ClassEval_data.json) | Class skeletons, full reference implementations, tests, and dependency metadata. | Whole classes with roughly 3–6 methods, standard-library-only dependencies, and stable inputs. The qualifying subset has not been counted or timed. | Workers study different methods while retaining the full task. Exchange field invariants, helper contracts, and call sequences that expose integration errors. |
| T04, good alternative | **Mini crosswords:** [Tree of Thoughts repository](https://github.com/princeton-nlp/tree-of-thought-llm), [puzzle and answer file](https://github.com/princeton-nlp/tree-of-thought-llm/blob/master/src/tot/data/crosswords/mini0505.json) | Clues paired with completed 5×5 boards; code computes board, word, and letter scores. | One full 5×5 puzzle. | A prioritizes horizontal clues; B vertical clues. Share candidate words and crossing constraints. Both still receive every clue. |
| T05, easy coding alternative | **Function implementation:** [EvalPlus](https://github.com/evalplus/evalplus), [MBPP+](https://huggingface.co/datasets/evalplus/mbppplus), [HumanEval+](https://huggingface.co/datasets/evalplus/humanevalplus) | Canonical implementations plus original and expanded test inputs. | One whole function; prefer MBPP+ initially. | Exchange specification interpretations, boundary cases, mutation behavior, and counterexamples. This primarily tests review and parallel search, with less natural component decomposition. |
| T06, controlled reasoning | **Fixed-k graph coloring:** [Reasoning Gym source](https://github.com/open-thought/reasoning-gym/blob/main/reasoning_gym/algorithmic/graph_color.py) | Seeded generator, retained witness, and a Boolean constraint checker. | Three colors on approximately 10–20 vertices. | Explore different vertex orders or subgraphs; communicate assignments and branch-conditioned exclusions at shared boundary vertices. |
| T07, controlled reasoning | **Sudoku:** [9×9 generator](https://github.com/open-thought/reasoning-gym/blob/main/reasoning_gym/games/sudoku.py), [4×4 generator](https://github.com/open-thought/reasoning-gym/blob/main/reasoning_gym/games/mini_sudoku.py) | Solved boards and generated puzzles with uniqueness checks. | 4×4 for harness checks; 9×9 for substantive trials after difficulty screening. | Exchange forced cells with their row/column/box justification. Compare new deductions with duplicated ones. |
| T08, small reasoning control | **Code input/output reasoning:** [CRUXEval](https://github.com/facebookresearch/cruxeval) | Short functions, inputs/outputs, and executable grading. | One output-prediction or input-prediction item. | Trace independently, then exchange intermediate values or constraints on the missing input. Keep code execution unavailable in this reasoning condition. |
| T09, later data domain | **Text-to-SQL:** [Spider 1.0](https://yale-lily.github.io/spider), [semantic test-suite evaluator](https://github.com/taoyds/test-suite-sql-eval) | Questions, gold SQL, schemas/databases, and evaluation code. Download bytes were not verified in this review. | One query with a few joins or one aggregation/nested operation. | Exchange join keys, row granularity, duplicate handling, NULL behavior, and aggregation scope. Each worker can independently write the whole query. |

### Important qualifications for these sources

**ZebraLogic:** use the answer-bearing WildEval release. The similarly named [allenai/ZebraLogicBench](https://huggingface.co/datasets/allenai/ZebraLogicBench) currently masks solution entries with placeholders. The [official evaluator](https://github.com/WildEval/ZeroEval/blob/main/src/evaluation/zebra_grid_eval.py) references an older private dataset name, so an adapter is needed. Fresh puzzles are possible with the [Reasoning Gym logic-puzzle generator](https://github.com/open-thought/reasoning-gym/blob/main/reasoning_gym/logic/contrib/logic_puzzle/generate.py), but its standard wrapper asks a single question; full-grid evaluation is an adaptation. Record the exact release and applicable asset terms before packaging data.

**ClassEval:** its README distinguishes MIT repository code from **CC BY-NC 4.0 data**, despite MIT metadata on the official Hugging Face card. Follow the explicit data restriction and record the discrepancy. Screen out date-sensitive, network-dependent, or environment-sensitive tasks. Do not truncate a class and continue reporting it as the original benchmark task.

**QuixBugs/EvalPlus:** small public problems may already be near a ceiling. Keep reference code and expanded evaluation tests inaccessible. Validate repaired references and add independently specified test cases where needed. EvalPlus release versions matter: the current README records removal of broken MBPP+ items, leaving 378 tasks. Preserve upstream notices; repository licensing alone does not resolve every originating dataset's terms. Original QuixBugs is the `jkoppel` repository. Preserve its [upstream legal notes](https://github.com/jkoppel/QuixBugs/blob/master/legal_notes.txt), which document ownership-provenance uncertainty despite the MIT repository license, before redistributing benchmark assets.

**Crosswords:** the source [environment implementation](https://github.com/princeton-nlp/tree-of-thought-llm/blob/master/src/tot/tasks/crosswords.py) exposes ground-truth rewards and stops at a solved board. Its reward, correctness-based stopping, and answer-rendering methods must remain evaluator-only: intermediate correctness feedback would reveal the answer. Use a fixed work allowance and agents' own final submissions. Some clues are vocabulary-heavy; a small board is not proof of easy difficulty. Inspect puzzle-specific reuse rights before redistribution.

**Graph coloring/Sudoku:** stock reward values are unsuitable as strict success. Graph coloring gives a small nonzero reward to some invalid outputs; use the Boolean validity checker. Its generator accepts graphs only when a fixed-order greedy coloring succeeds, creating an easy-instance bias. Sudoku includes partial-credit scoring; require a complete board preserving every given, with exactly the allowed digits in every row, column, and box. Count actual blank cells because uniqueness checks may stop clue removal early. Canonicalize equivalent color labels for overlap features, and preserve assumptions: an assignment true under one branch need not hold under another.

**CRUXEval and SQL adapters:** the [native CRUXEval grader](https://github.com/facebookresearch/cruxeval/blob/main/evaluation/utils_general.py) executes submitted expressions. For output prediction, accept only typed literal answers; for input prediction, constrain syntax to the provided function with literal arguments. Withholding an agent execution tool alone does not prevent calling the function through an answer expression. Record this grader change as an adaptation. For Spider, require complete queries and leave `--plug_value` disabled; it inserts gold constants. Grade semantic behavior rather than reference-string similarity.

**Tools:** an unrestricted SAT solver, planner, Sudoku solver, or Python execution of a supplied CRUXEval function can remove most reasoning work. Keep exact solvers evaluator-only in a reasoning track, with identical bounded calculators or local checks for every arm. In a separate tool-enabled track, allow the same tools to all arms and measure end-to-end benefit. If a standard solver wins cheaply, retain it as a practical baseline; do not hide that result.

## 4. Five canonical families needing reference preparation

These are established problems with public specifications, generators, or solver implementations. They are **not being presented as a downloaded, ready-to-run solved corpus**. Create and validate the reference package before any agent trial.

| ID | Family and primary source | Proposed scale and reference preparation | Collaboration opportunity |
| --- | --- | --- | --- |
| T10 | **Job-shop scheduling:** [OR-Tools worked problem](https://developers.google.com/optimization/scheduling/job_shop) | Start with three jobs and two or three machines, around 6–9 operations. The official example provides a worked schedule; a bank of dozens of fresh instances requires offline solving. Require CP-SAT `OPTIMAL` status before treating a makespan as the optimum. | Explore alternative machine orders; exchange a bottleneck, precedence implication, or feasible improvement. Useful for globally coupled decisions. |
| T11 | **0/1 knapsack:** [OR-Tools worked problem and solver](https://developers.google.com/optimization/pack/knapsack) | Approximately 12–18 positive-value items with one capacity constraint. Save an exact dynamic-programming or exhaustive-search witness and optimum for every generated instance. This downsized bank is our adaptation. | Explore different item subsets or search branches; share dominance observations and bounds. Do not combine partial selections without checking total capacity. |
| T12 | **Blocksworld:** [public generator instructions](https://github.com/AI-Planning/pddl-generators/blob/main/blocksworld/README) | Fix the four-operator domain and begin with 4–6 blocks. Produce reference plans offline with [Fast Downward](https://www.fast-downward.org/latest/documentation/planner-usage/) and validate with [VAL](https://github.com/KCL-Planning/VAL). | Exchange subgoal ordering, a valid prefix, or a discovered obstruction. Goals interact, so concatenating separately valid subplans can fail. |
| T13 | **Small Logistics planning:** [public generator](https://github.com/AI-Planning/pddl-generators/tree/main/logistics) | Two cities, two locations per city, one plane, one truck per city, and 2–4 packages. Prepare and validate plans as above. Reject or separately tag already-satisfied initial goals. | Plan different deliveries while exchanging shared vehicle locations and rendezvous constraints. Generator source restricts use and copying to non-commercial research. |
| T14 | **Satisfiable 3-SAT:** [SATLIB benchmark family](https://www.cs.ubc.ca/~hoos/SATLIB/Benchmarks/SAT/RND3SAT/descr.html), [PySAT solver API](https://pysathq.github.io/docs/html/api/solvers.html) | The public uf20-91 family has 20 variables and 91 clauses. Obtain assignment witnesses offline and check every clause. Merely answering SAT is trivial on an all-satisfiable set. | Explore opposite branches, sharing conditional implications or contradictions supported by clause IDs. Do not treat an unsupported model claim of impossibility as a proof. |

For optimization, `FEASIBLE` does not certify an optimum; the [official CP-SAT status documentation](https://developers.google.com/optimization/cp/cp_solver) distinguishes it from `OPTIMAL`. For planning, use a valid-plan endpoint first; only add optimal plan length if separately certified. These families are particularly useful for fresh, controllable instances, but their model difficulty is unknown until piloted.

## 5. Concrete messages we want to study

Messages should record a discovery, its evidence, assumptions, and status. They can include a failed approach. Illustrations below are proposed content patterns, not findings from the cited datasets.

| Task | Potentially useful discovery | Why repeated or premature sharing might fail |
| --- | --- | --- |
| Logic grid | “Clues 2 and 7 eliminate houses 1 and 3 for the dog owner; remaining houses are 2 and 4.” | Receiver may already have that deduction, or the sender may have silently assumed an unproved placement. |
| Repair | “The candidate fails on input X; the state at iteration 3 violates invariant Z.” | A diagnosis without a reproducing case may anchor the receiver to the wrong fix. |
| Class implementation | “Method `remove` must update both the index and the stored count; otherwise `lookup` observes stale state.” | A local method change can break a contract used elsewhere. |
| Scheduling | “Ordering operation a before b gives a feasible schedule with makespan c; here is the full assignment.” | A shorter-looking local order may violate a different job's precedence constraint. |
| Planning | “Achieve the supporting block's position before placing the upper block.” | The recommendation may apply to a different current state or make another goal unreachable without undoing work. |

A fixed packet can use five fields: **claim; evidence; assumptions; verified versus tentative status; next useful check**. Begin with one bounded packet per direction. Do not let a summary falsely upgrade a tentative guess into verified evidence.

## 6. Core comparison: one agent, independent parallel agents, sharing agents

| Condition | Work during the task | Purpose |
| --- | --- | --- |
| One agent | One agent gets the full team resource allowance. | Tests whether dividing work is worthwhile at all. |
| Two independent agents | Both get the full task, separate workspaces, and no intermediate exchange. | Controls for parallel search and multiple attempts. |
| Two agents with one exchange | Same task and work allocation; deliver one frozen packet per direction at a prespecified boundary. | Measures a clean sharing effect. |
| Two agents with repeated exchange | Exchange bounded packets at every eligible work boundary. | Operationalizes “always share,” subject to a fixed message cap. |
| Two agents with selective exchange | Use a fixed simple gate, then an independently trained gain policy. | Tests whether selection improves on both no sharing and repeated sharing. |

“Always” must be finite: for example, use four bounded work rounds and send at most one 150-word packet per direction after rounds 1, 2, and 3. These numbers are proposed defaults. Record message count and actual tokens; a word cap is not a cross-model token cap. Sharing raw histories is a separate treatment.

Use identical total tools, task information, role instructions, candidate-selection rules, and end-to-end budgets for policy comparisons. Charge packet generation, routing, reading, verification, and integration. Independent agents can spend unused communication resources on their own work. A single agent gets the full allowance rather than half the team's compute.

For a task-level deliverable, prescribe **one final submission rule**. Options include selecting a candidate using visible development checks with deterministic tie-breaking, or using the same budgeted terminal reducer in every arm. The reducer may inspect both terminal candidates, which is final aggregation rather than intermediate exchange. State this explicitly. Do not select whichever candidate passes hidden tests. “At least one candidate passes” is an oracle portfolio diagnostic, not an executable submission policy.

Also report each worker's final score and their mean. Those measure average worker benefit; they do not replace evaluation of an integrated artifact.

For a component-allocation extension, assign the same methods or subproblems in both arms, specify a common interface initially, and use the same assembly procedure. Comparing independently attempted complete solutions against specialized component workers changes both communication and work allocation; report it as a separate system comparison.

## 7. Clean timing and checkpoint protocol

1. Let both agents work in isolation to an initial boundary, saving accessible histories, files, tool state, model settings, and budget counters.
2. Construct and freeze both outgoing packets before either is delivered. Preserve content hashes and provenance.
3. Restore both agents identically into isolated sibling worlds: **never deliver**, **deliver early**, and **deliver late**.
4. Deliver the exact same packets in the two delivery worlds. Keep a common final work/resource limit; the late arm has less opportunity to use the packet.
5. Allow no further intermediate exchange. Preserve every output and failure, including budget exhaustion.
6. Select final answers with the prescribed development-only rule; score them privately against the solution package.

Use token/work-round checkpoints, rather than elapsed seconds alone, for the primary timing definition. Both shared and control arms undergo the same restart. Replaying API-visible state does not clone inaccessible private model state; validate accessible-state equivalence and repeat stochastic continuations.

This estimates **delivery timing of a fixed discovery**. If later packets are generated after additional donor work, their comparison estimates a different packet-generation-and-delivery policy. Both questions matter; do not merge their labels.

The one-shot fork does not establish the effect of repeatedly exchanging evolving discoveries. Evaluate complete never/always/selective policies on separate isolated whole-task sessions. Local positive-gain labels also do not identify the optimal choice between sending now and waiting to decide again later.

## 8. Twelve experiments, in priority order

These are contrasts to stage over time, not a full factorial grid.

| Experiment | Treatment and control | What it answers |
| --- | --- | --- |
| E01, essential | Two independent full-task attempts versus the same agents with a fixed exchange. | Does information exchange help beyond parallel sampling? |
| E02, essential | Early versus late delivery of the **same** frozen discovery, with never-deliver control. | When can a fixed discovery improve the recipient's remaining work? |
| E03, essential | Never exchange versus exchange at every eligible boundary. | Is a practical always-share policy beneficial after its costs? |
| E04, essential after training | Selective exchange versus both never and always; add a simple novelty gate. | Does expected-gain selection beat simpler sharing rules? |
| E05 | One agent with full budget versus two independent agents and two sharing agents. | Are apparent communication gains actually gains from additional compute or search diversity? |
| E06 | Same packet delivered to recipient histories that already contain or do not contain its discovery; randomize delivery within each history stratum. | Does the message's effect depend on recipient knowledge? Histories are separate interventions, not identical starting states. |
| E07 | Full gain model versus a recipient-state-ablated or shuffled-state model, trained on the same labels. | Does recipient state improve actual routing decisions beyond task or message similarity? |
| E08 | Compact claim plus scope versus the same claim with supporting evidence. | Does evidence improve transfer enough to cover reading/verification cost? Treat information volume as part of this package. |
| E09 | Natural successful-approach records versus natural failed-approach/counterexample records. | Can sharing what did not work be useful? Register how records are sampled. |
| E10 | Independently randomized messages from early and later donor checkpoints at the same recipient boundary. | Does more donor work improve transfer? This changes message content, rather than only delivery time. |
| E11 | Low versus high task coupling, using prespecified families or constructed variants. | Is sharing more valuable when partial decisions interact? This is effect heterogeneity; a causal coupling effect requires randomized matched variants. |
| E12 | Same-model versus heterogeneous sender–receiver pairs, crossing retained checkpoints with receiver configurations. | Does learned gain transfer across model pairs? Cross-vendor evidence requires actual cross-vendor tests. |

Add a negative-control condition containing independent subquestions with no shared constraints, and a redundant-message condition containing an already-recorded deduction. These test overhead and behavior, but no positive or zero effect is assumed in advance. Corrupted advice is an optional stress test, separate from naturally valid but irrelevant discoveries.

## 9. Metrics and expected-gain function

For checkpoint i, action a, repetition r, and a fixed standardized continuation allowance B, let Y be the sealed score of the development-selected final artifact. The local label is

\[
D_{ir}(a)=Y_{ir}(a;B)-Y_{ir}(0;B).
\]

Estimate

\[
g(x,a;B)=\mathbb E[Y(a;B)-Y(0;B)\mid X=x].
\]

X contains only decision-time information: task structure, recipient's recorded progress and errors, tried approaches, remaining budget, packet contents and evidence, donor development feedback, overlap with recipient notes, and exact sender/receiver configuration. Evaluator-only correctness of a discovery is not a deployable input.

A useful operational function is:

```text
expected_gain(recipient_state, message, delivery_action,
              remaining_budget, sender_config, receiver_config)
    -> predicted mean improvement
```

Here `delivery_action` might initially be send now, a particular fixed delayed schedule, or no transfer. It does not stand for an unobserved future adaptive conversation. For timing predictions, include the current boundary and intended continuation horizon.

Start with a small regularized regression or shallow tree over interpretable features; add frozen embeddings only if the available sample supports them. A few dozen tasks can discover failures and support a simple pilot analysis. They do not justify a large predictor or a claim of generalization. Keep donor descendants, task variants, checkpoints, repetitions, and related code families together when splitting data. Evaluate held-out **policy decisions**, rather than relying on correlation with noisy labels.

For binary success, the average paired difference is the change in success probability; multiplying by 100 gives percentage points. For two completed worker outputs, a descriptive paired sharing gain is

\[
\widehat{\mathrm{PSG}}
=\frac1N\sum_i\frac1R\sum_r
\left[\frac{Y^{share}_{iAr}+Y^{share}_{iBr}}2
-\frac{Y^{solo}_{iAr}+Y^{solo}_{iBr}}2\right].
\]

Report the corresponding contrast for the **single selected team artifact** separately. Average workers and integrated products are different targets. A negative sampled difference is a realized loss under the replay convention, not proof that the message's conditional mean effect is negative.

For minimization tasks, use a higher-is-better score such as negative feasible makespan, and separately report feasibility and optimality gap. Specify an explicit failure rule; an infeasible schedule must not receive a favorable cost by omitting operations. Keep native outcomes by family; any cross-family aggregate needs fixed weights and development-defined scales.

Use two resource regimes:

- **Mechanism:** common recipient continuation allowance and standardized delivery, with packet construction cost recorded separately.
- **Deployment:** identical total online team allowance, including all policy overhead. Define value directly as the expected final score under the complete policy. A cheaper router leaves more resources for solving, so unequal-overhead policy values cannot simply be read from a common action-value table.

A mean-gain threshold can choose send versus abstain initially. Compare it with always, never, and a simple overlap/novelty rule. Calibrate thresholds on separate tasks and evaluate the complete policy prospectively. Do not call an ensemble spread or an LLM confidence score a validated no-harm bound.

Secondary measurements: validity failures, repeated rejected approaches, uptake of supported deductions, final regressions, message count, tokens by model, dollars, tool compute, latency, and attainment within the fixed horizon. Avoid interpreting textual agreement as successful use. Include nonattainment and terminal failure in timing analyses, rather than averaging only successes.

## 10. A bounded first pilot

**Development screen:** use a separate small set to choose task sizes and round budgets. As a proposed heuristic, seek a mix where solo success is neither almost zero nor almost one; do not filter confirmation tasks using their observed treatment effects. If short repairs all saturate, switch to classes or a more demanding budget before collecting the main pilot.

**Initial pool:** 24 tasks: eight ZebraLogic puzzles, eight QuixBugs programs, and eight screened ClassEval whole classes. Availability of eight suitable classes must be checked. Substitute MBPP+ if the screen shows classes are too demanding, preserving that decision and every attempted task. Do not combine the substituted and original family under one benchmark label.

**Local timing pilot:** use the mechanism regime: a common post-prefix allowance for generated work and tool calls, with packet preparation outside that allowance and all delivery/reading costs recorded. This measures information usefulness; complete-policy trials must later charge those costs against the total online allowance. Use four bounded rounds, freeze after round 1, deliver early immediately then or late after round 3, and finish at the common end of round 4. Round token/tool caps are fixed using the development screen. With two repeats, three restored worlds (never, early, late), and both workers continued:

\[
24\times2\times3\times2=288
\]

bounded post-checkpoint **agent continuations**, representing 144 two-agent world rollouts. They are not 288 independent tasks. Prefix work, packet creation, evaluation, optional reducers, and storage are additional. Reusing a prefix reduces actual offline collection expense; policy-budget accounting still includes the prefix that each deployed policy would need.

A single-agent full-budget comparator adds **48 complete single-agent rollouts** at 24 tasks and two repeats. This is a different execution unit from a post-checkpoint continuation and should have a separate cost line. Always/never/selective complete-policy sessions are a later, separately budgeted stage. Do not silently add them to the 288 count or reuse adaptive pilot tasks as untouched confirmation.

After the pilot, choose at most two primary hypotheses. For example: (1) a fixed exchange improves selected-artifact success over independent attempts; (2) fixed-packet early and late delivery differ. Use paired task comparisons across independent task lineages, conditional on the three selected families; group related variants and shared donor ancestry. Three families do not support reliable family-cluster asymptotics or broad family-generalization claims. Eight tasks per family and two repeats mainly establish feasibility and costs. A serious generalization or small-effect claim requires a separate sample-size calculation and more independent groups.

## 11. Required task manifest before execution

For every admitted task, preserve:

```yaml
task_id: immutable local identifier
family: benchmark and task type
source: primary URL, revision, original task ID, retrieval date
asset_terms: dataset and software terms recorded separately
adaptation: none or exact changes to input, tools, tests, or grading
agent_visible: complete statement, allowed examples, tools, development checks
reference_private: solution witness or reference code and hash
checker: executable validity/outcome rule and version
optimality: not_applicable | feasible_only | certified_optimal
difficulty: structural measures selected before treatment outcomes
split_group: source task, generator/template ancestry, repository or database
communication: eligible boundaries, packet cap, timing treatment
budget: team total and per-worker allocation; inference and tool limits
selection: development-only final submission/integration rule
```

Validate each reference, a deliberately incomplete or wrong answer, and at least one alternative valid solution where applicable. For an optimization optimum, independently audit the model and solver status. For fresh puzzles, archive seeds and generated instances. Never expose complete dataset records if their reference fields are embedded alongside the question.

Run every branch in a new isolated workspace; references, caches, indexes, and shared directories must not leak between arms. Preserve all versions and failed runs. No downloads, paid experiments, or destructive environment resets are authorized by this planning document.

## 12. How this strengthens the paper

The small suite lets us test transfer-gain measurement, replay fidelity, natural negative transfer, and timing before expensive research-island runs. The main conceptual result would be evidence that **the same discovery's usefulness depends on the recipient's state and remaining opportunity to act**, followed by a held-out policy improvement at matched total cost.

Always sharing may win, selective sharing may win, or communication may fail to improve on independent parallel search. Each outcome should remain reportable. The experiment does not become novel merely by using familiar puzzles or naming a difference of scores; its value comes from controlled interventions, informative negative findings, and tested prediction/generalization.

The existing execution islands remain the realistic research setting. The compact suite is a controlled development and external-validity component, not evidence that puzzle improvements automatically transfer to research, infrastructure building, or writing. Tie any broader claim to actual experiments in those domains.

**Suggested order:** ZebraLogic + QuixBugs first; screened ClassEval next; small job-shop scheduling if fresh exact-optimum data are needed; planning/SQL only after the core harness works. Keep graph coloring, Sudoku, and CRUXEval as useful controls. This order is a recommendation, not a recorded project decision.

**Provenance note:** project instructions, the literature review, and proposal version 2 were consulted. The local Brain lookup stopped because its confined launcher did not support the host macOS build; it was not bypassed. All new task recommendations derive from the inspected primary sources and the proposed design above. Temporary drafts and the pre-existing-file hash manifest are preserved at `/private/tmp/icml-small-experiments-20261125-s_lbqqtr/`. Original project artifacts remain at their existing repository paths. This temporary directory is a working archive, not a guaranteed permanent storage location.
