# Offline verification of Dhruv_tests

**30 December 2026.** Workflow commit [ec4934e](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/ec4934e56283284642f44fe81ad584df0b216348). [Machine-readable rehearsal record](REHEARSAL_v1.json) · [Run instructions](../../../Dhruv_tests.md) · [Test design](../../plans/2026-12-30/TEST_PLAN_v1.md)

**What passed.** The 17 new unittest cases passed. The full offline rehearsal ran all 11 suites, checked the archives, fit two grouped estimators and exercised both team accounting rules. The researcher was a seeded Python rule selecting actual fitted predictors. No language model, paid endpoint or external worker participated. The counts demonstrate that the controller executes its design. They provide no estimate of the usefulness of LLM communication.

| Check | Observation |
| --- | --- |
| Task inputs | 57 distinct development IDs across the original bank, conditional bank, new regime instances and proposal cards. Some suites deliberately reuse tasks. |
| Fixed fits | All 11 published tasks and 30 card variants completed. Every training-mean baseline had normalized utility zero. Each known reference had zero risk against itself. Independent equation and shift checks are in the test suite. |
| Replay | 1,386 scripted recipient continuations across the smoke, screen, core, regime, timing, controls and stress suites. This is a count of executions, not an independent sample size. |
| Core | 408 of 432 possible continuations. Four source problems had one distinct eligible packet. Twenty had two. No extra donor search was added. |
| Regime | 312 continuations from eight tasks and five personas. A sender could receive the other donor's message but could never receive its own. |
| Timing | 60 matched early versus late comparisons across ten tasks. Packet hashes matched. Before late delivery the first selected artifact matched its paired no-send control. |
| Controls | 240 continuations. The scripted donor prefixes produced no eligible refuted packet here. A separate scheduler check used an unsuccessful training fit to exercise the seventh arm. |
| Estimation | 88 averaged core labels grouped by six mechanisms and 64 regime labels grouped by eight tasks. No team task appeared in either fit. |
| Team | 84 complete sessions per budget convention, 168 total. All seven policies ran per task and repeat. Every session accounted for 12 slots. The charged design used 792 research decisions and the equal-work design used 1,008. |
| Workload | 5,954 scripted decisions including prefixes. The offline rehearsal snapshot occupied about 404 MiB on this machine. |
| Open-ended exchange | A trusted training-mean fixture passed through five initial jobs, 18 follow-up jobs and 13 zero-gain comparisons. The test used the team's original runner and a fresh output directory. A separate five-job package for `dev_00` is ready locally. |

## Scope and remaining work

The local text transport was exercised with deterministic mock responses and a timeout. No serving engine was contacted. The native fixture verifies the file exchange, hashes, original submission format, separate features and labels, and paired scoring. Real operator isolation, fidelity of notebook claims, provider cost limits, and model behavior remain untested. The current estimates cannot support an always-share or selective-sharing recommendation.

The original pytest suite and mutable pilot were preserved. They contain cleanup or replacement operations incompatible with this project's retention rules. The new tests include the safe portions needed for this workflow, including an original-model grading pass and a legacy-prediction fixture. No missing teammate run was reconstructed from prose.

## Reproduction and storage

```bash
python -B -m unittest -v experiments.sharing_v1.test_workflow
python -B -m experiments.sharing_v1.rehearse
```

The [pinned packages](../../../experiments/sharing_v1/requirements.txt) correspond to Python 3.12.4. The new rehearsal gets a fresh ID. Compare its `checks.json` with the published JSON. Source hashes, environment and seed explain differences across versions. The original run's local ID is `dhruv-20261230-v1`. The public JSON is an exact copy of `runs/dhruv_v1/dhruv-20261230-v1/checks.json`. Child archives have the suite name appended to the ID. The initial native job export is `runs/dhruv_v1/dhruv-prefix-20261230-v1/`. Recreate it on another machine with `python -B -m experiments.sharing_v1 prepare dev_00`. IDs of individual jobs are fresh on each export.

Local drafts, earlier trials, test fixtures, raw snapshots, grading data and output traces remain under ignored `runs/dhruv_v1/`. The versioned source drafts are in `build01` through `build06`. The formatted module sources came from `build05` and the rehearsal entry point from `build06`. No archived project or teammate file was replaced. Upstream merge heads `30f14c8` and `5f2ae2b` were integrated after verifying every source blob was already represented in the [earlier import](../../imports/2026-12-28/IMPORT_MANIFEST.json).
