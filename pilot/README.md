# Pilot: 5 research agents, one-step sharing tests

Five research agents, each with a different research style, work independently on one task for `T` iterations. After every iteration, each new **supported** finding is tested as a discovery: we fork each other agent, give the fork the finding, and run the fork for one iteration. The marginal gain is

    tau(d, s) = U~(fork with discovery d, iteration t+1) - U~(recipient s's main line, iteration t+1)

Main lines never receive discoveries, so every pair starts from an uncontaminated state. A separate Transfer Evaluator scores the five Proposal §7.5 features for each pair without seeing outcomes. One extra fork per agent per checkpoint gets no discovery; comparing it to the main line measures run-to-run noise.

## Agents are markdown files

Agents are Claude Code subagents defined in `.claude/agents/`:

| File | Role |
|---|---|
| `researcher-sparse-linear.md` | Lasso / stepwise linear lens |
| `researcher-transform.md` | Per-feature shapes: splines, squares, thresholds |
| `researcher-interaction.md` | Interaction hunting |
| `researcher-black-box.md` | Boosting / forests, feature importance |
| `researcher-generalist.md` | No prescribed style (control persona) |
| `transfer-evaluator.md` | Scores evidence, novelty, applicability, complementarity, contradiction |

Edit the research instructions there. The five researcher files share the same base text, so apply changes to all five. Claude Code loads agent files when a session starts, so restart the session after adding or renaming one.

## Python side (mechanics only)

| File | Purpose |
|---|---|
| `ws.py` | Commands an agent runs inside its workspace: `brief`, `explore`, `submit`, `notebook` |
| `core.py` | Workspace state, exploration budget, submissions through `harness/evaluate.py`, forking |
| `sandbox.py` | Exploration scripts run under macOS `sandbox-exec`: no network, no access to `dataset/` or the run directory outside the agent's own workspace |
| `orchestrate.py` | `init`, `begin`, `end`, `fork`, `evals`, `analyze` |
| `oracle.py` | Answer-key grading of findings and oracle versions of the features (analysis only) |
| `analyze.py` | Learning curves, terms found and union oracle, run noise, regressions (LLM vs oracle features) |

Agents see `train.csv` only; validation is visible only through `submit`. Test scores and Ũ are written only under `runs/<run>/private/`.

## Running a pilot (from Claude Code)

```bash
python pilot/orchestrate.py init --run pilot1 --iters 10        # 5 agents on dataset/main/main_000
```

Then for `t = 1..T`:

1. `python pilot/orchestrate.py begin --run pilot1 --t <t>` prints the workspaces to run (5 main lines, plus the forks created at `t-1`).
2. Spawn one subagent per workspace, using its `subagent_type`, with the task message `Your workspace: <path>`. They can run in parallel.
3. `python pilot/orchestrate.py end --run pilot1 --t <t>` records results and fills `tau` for the forks that ran.
4. If `t < T`: `python pilot/orchestrate.py fork --run pilot1 --t <t>` creates the forks (already opened at `t+1`) and writes `runs/pilot1/evaluator/inputs_t<t>.json`.
5. Spawn `transfer-evaluator` with that inputs file and the output file `runs/pilot1/evaluator/scores_t<t>.json`, then run `python pilot/orchestrate.py evals --run pilot1 --t <t>`.

Finally: `python pilot/orchestrate.py analyze --run pilot1`.

## Limitations

- **Isolation depends on instructions.** Subagents have shell access. Exploration scripts are sandboxed, but nothing technically stops an agent from reading `private/` directly with its own tools.
- **No full transcripts.** Only submissions, notebooks and scores are logged.
- **One-step tau** measures the gain on the next submission, not on final utility.
