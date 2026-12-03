# Learning When to Share

Research on whether LLM agents can learn which discoveries to share, with which recipients, and at what point in a research workflow. The current plan starts with controlled synthetic prediction problems and then tests complete sharing policies in a realistic research environment.

**Current working version:** 3 December 2026. **Target:** ICML 2027, as stated in the supplied proposal. **Status:** planning and analytic example validation; no agent-transfer experiment results yet.

## Start here

| Document | Purpose |
| --- | --- |
| [Current proposal](research/proposals/2026-12-03/PROPOSAL.md) | Research question, closest work, causal design, gain estimator, baselines, and staged pilot. |
| [Worked examples](research/examples/2026-12-03/EXPERIMENT_EXAMPLES.md) | Twelve synthetic prediction tasks, known reference functions, noise floors, and six message interventions. Evaluator-only material. |
| [Revision notes](research/proposals/2026-12-03/REVISION_NOTES.md) | What changed, design limitations, and focused reference/access checks. |
| [Supplied proposal PDF](research/sources/2026-12-03/Proposal.original.pdf) | Unchanged copy of the three-page source proposal. |
| [Source provenance](research/sources/2026-12-03/PROVENANCE.json) | Original location, SHA-256, authors as supplied, and import record. |

The initial decision is to send one of two discoveries or abstain. Single-message effects, delivery timing, and complete repeated-sharing policies are separate experiments. Jointly optimizing timing, multiple recipients, message bundles, and research-team structure is a later extension.

## Check the worked calculations

```bash
python3 research/examples/2026-12-03/verify_reference_calculations.py
```

This uses only Python's standard library and checks analytic reference values. It runs no agents, calls no model APIs, and writes no files. The [saved check record](research/examples/2026-12-03/REFERENCE_CHECKS.json) is mathematical validation, not empirical evidence of communication gains.

The proposal's development pilot has a planned maximum of **432 recipient continuations**, plus donor prefixes, packet generation, evaluation, and later whole-policy runs. No spending budget or agent execution is authorized by the document itself.

## Existing research record

All earlier documents remain unchanged at their original paths.

| Document | Role |
| --- | --- |
| [Literature review, 11 November](LITERATURE_REVIEW.md) | Broad prior art, company measurements, handoffs, shared state, and evaluation methods. |
| [Research-agent guide](agent.md) and [project instructions](AGENTS.md) | Evidence standards, preservation, and working conventions. |
| [Original approach review](CURRENT_APPROACH_REVIEW_2026-11-11.md) | Critique of the earlier causal-routing concept. |
| [Original full proposal](ICML_RESEARCH_PROPOSAL_2026-11-11.md) | Earlier comprehensive design. |
| [Island-based proposal, version 2](ICML_RESEARCH_PROPOSAL_2026-11-11_v2.md) | Detailed execution-island forks, local/full-policy estimands, and cost controls. |
| [Known-answer task catalog, 25 November](AGENT_SHARING_EXPERIMENT_CATALOG_2026-11-25.md) | Fourteen compact task families and twelve experiment contrasts. |

The December proposal is the current scientific entry point. Earlier versions document the project's broader handoff scope and design history; the execution islands remain a later application rather than a prerequisite for the synthetic sandbox.

## Preservation and experiment access

Keep source PDFs, every generated version, checkpoints, failed runs, and all local data. Revisions use new versioned paths. Organizing this repository does not authorize deletion or overwriting of research artifacts.

The example bank exposes hidden reference functions. Agent sandboxes must receive only exported task data and permitted development feedback, with evaluator files and reference documents excluded. Model experiments require a concrete budget, isolated state, and a recorded scoring protocol.
