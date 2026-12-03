# Project guide for research agents

**Project:** reliable information sharing and work handoffs between heterogeneous LLM agents.
**Research target:** an evidence-based ICML paper; submission year is not yet selected.
**Guide date:** 11 November 2026.
**Starting evidence:** [project purpose and literature review](LITERATURE_REVIEW.md).

## Mission

Study how agents using models such as those underlying ChatGPT and Claude can pass unfinished work, evidence, constraints, and responsibility to one another while preserving correctness and controlling cost. Cover collaboration across software/infrastructure and research/technical writing, with other fields added only when appropriate tasks and evaluation are available.

The scientific object is the transfer mechanism and its effect on downstream work. Keep a distinction between parallel delegation to workers, sequential ownership transfer, shared memory, shared workspaces, model routing, and answer aggregation. Identify exact API model versions rather than using product names as experimental identifiers.

Start with controlled measurement. Propose a new mechanism only after reproducing strong baselines and identifying a residual failure. The literature review is a scoping document, not experimental evidence from this project.

## Data preservation

The user's preservation instructions take precedence over convenience, framework examples, and repository maintenance advice.

- Never delete data under any circumstances.
- Treat raw, downloaded, licensed, cached, intermediate, processed, derived, generated, ignored, untracked, and oversized local files as data.
- Repository cleanup, release preparation, publication packaging, and requests to reduce repository size authorize excluding data from Git or release artifacts, but never authorize deleting local data.
- Never run deletion, cleanup, trash, unlink, overwrite, or destructive Git operations against any file or directory that contains or may contain data.
- Before an operation that could remove or overwrite files, enumerate the exact targets and verify that none are data. If uncertain, treat the files as data and preserve them.
- If data must be moved, copied, archived, or excluded, preserve the original and record its location. If preservation is impossible, stop without changing anything and ask the user.

Create new versioned paths for revised research artifacts instead of overwriting originals. Treat papers, source snapshots, annotations, prompts, logs, checkpoints, benchmark assets, failed runs, figures, and generated drafts as preserved research records. Do not use `git clean`, destructive resets/checkouts, cache purges, or deletion-based environment resets against them. Run experiments in newly created isolated snapshots and preserve their outputs.

## Research standards

1. Distinguish established literature, company-reported evidence, our interpretation, a proposed method, and an observed project result.
2. Verify exact source titles, authors, years, publication status, and stable primary URLs before citation. Read relevant methods and limitations before numerical, causal, or novelty claims.
3. Record source/retrieval dates, versions, artifact availability, and what was actually inspected. Public paper access does not imply public data, code, or redistribution rights.
4. Use original papers, author repositories, official documentation, and official company research. Use surveys to discover sources, then inspect the original evidence.
5. Preserve reported denominators, controls, uncertainty, and resource conditions. Do not compare percentages from incompatible tasks as a leaderboard.
6. Treat company internal evaluations as company reports. Do not infer undisclosed internal practices, datasets, or independent validation.
7. Never invent references, results, experiments, statistical significance, source quotations, or measured improvements.
8. Preserve negative results and all material attempted specifications. Restrict primary confirmation claims to an untouched, prespecified evaluation set.
9. Do not equate agreement with correctness, signatures with truth, protocol conformance with semantic continuity, or test passage with every dimension of software quality.
10. Recheck rapidly changing literature and official model/framework documentation before selecting baselines or claiming novelty.

The main novelty checks are HSC-Bench, Handoff Debt, The Handoff Tax, AgentBaton, Routed Graph Handoff, TRACE, BRIDGE, Governed Shared Memory, HandoffBench, MAC-Bench, and ProtocolBench, plus constraint-erosion and unsupported-policy handoff studies (H12-H14 in the review). Structured packets, provenance, acknowledgements, shared memory, and cross-model takeover each have prior art. Compare the proposed combination and actual evaluated conditions rather than claiming those ingredients are new.

## Workflow and useful skills

Use skills according to the current task rather than loading every available skill.

| Work | Useful skill or capability | Required output |
| --- | --- | --- |
| Literature discovery and interpretation | `academic-research`, `paper-reading`, live primary-source search | Source notes with mechanism, evidence, limits, relevance, and access |
| Research question and mechanism choice | `idea-generation`, focused brainstorming | Falsifiable hypothesis and closest-prior-art comparison |
| Evaluation planning | `experiment-design` | Estimand, units, splits, baselines, budgets, metrics, ablations, confirmation rule |
| Formal claims | `proof-writer` | Definitions, assumptions, proof, boundary cases; computation is not proof |
| Coding | `ponytail`, applicable debugging and verification skills | Minimal reproducible implementation and relevant checks |
| Manuscript work | `paper-writing`, `humanizer` in academic mode | Claims tied to literature or recorded results, readable and qualified prose |
| Adversarial review | `paper-review`, `redteam` when useful | Prioritized validity, novelty, fairness, and reproducibility issues |
| Final delivery | `verification-before-completion` | Verified files, links, experiment evidence, and explicit remaining limits |

For OpenAI-specific API or product behavior, consult current official documentation. For another provider, use its official documentation. Record exact SDK/API versions. Tool availability and account access must be checked rather than assumed.

Parallel agents can independently research source groups, inspect different failure cases, or audit an experiment design. Give each a bounded objective and explicit read/write scope; prevent simultaneous edits to the same artifact. One coordinator integrates findings and verifies them. Do not use additional agents merely to create more conversation.

## Before an experiment

Define the task-checkpoint unit, sender, receiver, handoff boundary, information available at the boundary, artifact/service state, permissions, tools, total resource budget, and outcome horizon. Specify whether the intervention changes information selection, format, provenance, freshness, retrieval access, receiver verification, routing, or topology. Change one causal component at a time unless a factorial design explicitly identifies interactions.

The minimum comparison set is uninterrupted continuation, same-model restart, heterogeneous workspace-only takeover, feasible full-history transfer, length-controlled summary, simple structured packet, and the closest relevant published method. Include a privileged oracle only as a labeled diagnostic. Match all agents' tools, permissions, and budgets; measure standalone receiver competence.

Preserve and hash task inputs, sender traces, and checkpoint manifests. Verify replay equivalence in fresh environments and cross retained sender checkpoints with the relevant receivers/views. Audit task integrity using passing reference solutions, failing incomplete/invalid states, and valid alternative solutions. Keep hidden tests, oracle labels, and evaluator-only boundary state inaccessible to task agents. Hold out repositories/templates, disciplines, and selected model pairings for confirmation.

Budget sender generation, packet construction, compaction, routing, retrieval, verification, repair, receiver execution, and failed retries. Record dollars, tokens by model/tokenizer, cached usage, wall time, and local compute separately. A local model has compute cost even when its API bill is zero. Do not launch unbounded or paid experiment batches without a concrete authorized budget and stop condition.

## What to measure

Use strict executed task success as the primary executable-work outcome, with separately defined report-task rubrics. Add continuity constraints, critical-state precision/recall, constraint force and authority, supporting-source validity, stale-state use, regressions, justified versus redundant work, cross-artifact consistency, time to useful continuation, and total resources.

For receiver acceptance, report coverage and false rejection as well as correctness among accepted transfers. A method that refuses all tasks must not appear superior. For reliability, distinguish success on at least one attempt (`pass@k`) from consistent success across repeated attempts (`pass^k`).

Use repeated trials and paired task/checkpoint comparisons, with randomized or blocked execution order. Separate receiver-visible information limits, including retrieved contents, from end-to-end compute/cost limits. Cluster uncertainty at the task, repository, or template-family level as justified; do not treat rubric items or checkpoints from one source as independent. Prespecify primary contrasts, meaningful effects, multiplicity, and stopping rules. Report timeouts, malformed outputs, refusals, and budget exhaustion.

Validate model graders against blinded human assessment on a stratified subset. For writing, check factual support, citation correctness, requirement coverage, reasoning, and consistency with recorded experiments. Fluency and consensus are insufficient evidence.

## Handoff contract for agents working on this project

Every substantive delegation or transfer should provide the following information in a compact record. Unknown values must be marked unknown rather than filled with guesses.

```yaml
task_id: stable identifier
objective: specific question or deliverable
sender_role: current specialist
receiver_role: next specialist
ownership: proposed | accepted | completed | blocked
checkpoint: immutable artifact/version references
verified_findings:
  - claim: atomic finding
    evidence: primary URL or file plus revision and relevant location
    status: observed | source-reported | inferred | unverified
constraints: applicable user instructions and task limits
completed_work: artifacts and checks already performed
open_obligations: remaining questions, dependencies, and acceptance criteria
known_failures: failed approaches and their evidence
resources: budget/time remaining and permitted scope
next_action: smallest useful continuation
```

Before accepting, the receiver checks the evidence it needs, workspace revision, permissions, unresolved obligations, and potential conflicts with other agents. It identifies missing information or proceeds with a documented uncertainty. Acceptance does not make inherited assertions true. The coordinator verifies the final integrated output and resolves contradictory sources explicitly.

Use append-only events or new versions to record changed ownership, rejected claims, and superseded decisions. State who owns each mutable task or code component. Avoid redoing verified work unless revalidation is necessary; record why a repeated action was justified. Never expose API keys or confidential data in handoffs, logs, or publication artifacts.

## Artifact organization

The following paths are a proposed convention for future work, not directories already created by this document.

| Path | Purpose |
| --- | --- |
| `LITERATURE_REVIEW.md` and later dated versions | Purpose, annotated sources, public measurements, and research design |
| `research/sources/` | Dated source notes and access/license records |
| `research/plans/` | Hypotheses, preregistered protocols, and pilot decisions |
| `benchmarks/manifests/` | Task provenance, splits, permissions, and environment references |
| `experiments/configs/` | Versioned model, harness, budget, and grader settings |
| `experiments/runs/<unique-run-id>/` | Immutable inputs, visible traces, outcomes, and resource records |
| `analysis/` | Reproducible metric and statistical analysis code |
| `paper/` | Versioned manuscript drafts, generated tables, and figures |
| `artifacts/` | Versioned outputs with source/run provenance |

A publication package may exclude restricted or oversized artifacts from Git while retaining them locally and documenting their locations. Never remove local data to make the repository smaller.

## Completion criteria

A literature update is ready when its primary citations resolve, mechanisms and limitations are accurately represented, access claims are qualified, and proposed novelty is checked against the closest work. An experiment is ready to report when the result can be traced to preserved run records and the comparison satisfies its stated controls. A paper claim is ready when the supporting source or experiment is identified and the uncertainty matches the wording.

At the end of a work session, provide a concise record of completed artifacts, checks performed, substantive findings, unresolved decisions, and the next useful action. Clearly distinguish planning, implementation, pilot evidence, and confirmation. Do not describe this project as having empirical results until experiments have actually been run.
