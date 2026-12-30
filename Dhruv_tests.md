# Dhruv_tests

**Start here for the integrated experiment workflow.** Version 1, 30 December 2026.

The question is whether a discovery helps **this recipient, at this point, given the work it could do alone**. The branch keeps the original paper, team agents, harness and datasets intact. It adds a runner for controlled comparisons, a way to collect the team's open-ended Python submissions, and an offline rehearsal. No paid experiments are part of setup.

[Experiment plan](research/plans/2026-12-30/TEST_PLAN_v1.md) · [Operator guide](experiments/sharing_v1/README.md) · [Rehearsal checks](research/reports/2026-12-30/REHEARSAL_v1.json) · [Paper proposal](research/proposals/2026-12-03/PROPOSAL.md) · [Teammate synopsis](research/reports/2026-12-28/TEAMMATE_SYNOPSIS_v2.md)

## Verify a checkout

Run at the repository root with Python 3.12 and the [tested dependencies](experiments/sharing_v1/requirements.txt). In a fresh environment, install those with `python -m pip install -r experiments/sharing_v1/requirements.txt`. The existing project environment may already have them.

```bash
python -B -m unittest -v experiments.sharing_v1.test_workflow
python -B -m experiments.sharing_v1 plan --learned
python -B -m experiments.sharing_v1 run smoke
```

The smoke command fits small models on an original task, a conditional-regime task and the proposal's mixed polynomial. It prints an ID. Use `python -B -m experiments.sharing_v1 audit RUN_ID` to check the resulting archive. Replace `RUN_ID` with the printed ID. Find outputs under `runs/dhruv_v1/RUN_ID/`.

To check every suite, both grouped fits and both team budgets with **scripted choices only**, run one command. It preserves several hundred MB locally per pass.

```bash
python -B -m experiments.sharing_v1.rehearse
```

## Choose the experiment

| Goal | Start with | Main output |
| --- | --- | --- |
| Check the five teammates' roles on a new task | `python -B -m experiments.sharing_v1 prepare dev_00` | Five independent jobs plus a separate grading kit. No researcher is launched. |
| Establish headroom and replay noise | `run bank`, `run references`, `run screen` | Fixed baselines, role-specific starting errors, two no-message continuations. |
| Estimate a message's gain | `run core`, `run regime` | Matched no-send and send outcomes, selected by validation error. |
| Test when and why sharing helps | `run timing`, `run controls`, `run stress` | Early versus late, evidence, prior trial, misleading advice, shift and other stress cases. |
| Ask whether the team should always share | `fit`, then `run team_equal` and `run team` | Seven policies with a frozen estimator, under two assumptions about communication cost. |
| Recover older pilot pairs | `legacy` | Paired regrading from saved predictions with missing files listed. |

Except where shown in full, prefix commands with `python -B -m experiments.sharing_v1`. See the [operator guide](experiments/sharing_v1/README.md) for complete examples, model restrictions and the return format.

**First real pilot.** Start with one open-ended `dev_00` prefix per persona. Check whether transform and interaction researchers discover different useful components and whether the other three researchers have room to improve. Continue each recipient from identical snapshots with and without a peer finding. Run the same screen on `dev_01` through `dev_03` before scaling. Secure isolation, exact model versions and approved cost limits are prerequisites for live work.

**Evidence boundary.** Scripted checks exercise the mechanics. A local model can choose from a constrained menu. The separate native path accepts arbitrary research submissions through the team's `Model.fit` and `Model.predict` interface. Keep these three sources separate. No LLM sharing result follows from the rehearsal.

**Preservation.** Use the versioned commands above. The original pilot, evaluator and pytest fixtures include in-place rewrites or cleanup. The new workflow creates fresh paths, rejects reused IDs and retains failed attempts. Keep workers away from the checkout, Git history and run roots. Publish only reviewed summaries. All raw archives stay under the ignored `runs/` directory.
