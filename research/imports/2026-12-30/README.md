# Branch coverage for Dhruv_tests

**30 December 2026 · Audited commit [52d0b16](https://github.com/PrashanthBhaskara/AgentSharingPaper/commit/52d0b16829fb61c1cd4ecf044a4352a10ff74fee)**

Every branch and pull request head advertised by the configured remotes was an ancestor of the audited commit. All 134 tracked files matched the working copy. The check also compared Git object IDs, paths and file modes because the earlier integration used a manually assembled tree. There were no unexplained differences.

## Which versions are active

| Shared repository branch | Tip at audit | Integration decision |
| --- | --- | --- |
| `main` | `30f14c8` | Both dataset banks, the regime generator, diagnostics, documentation and tests match exactly. |
| `evaluation-harness` | `5f2ae2b` | Use the newer evaluator and runner, including the ability to retain private predictions. |
| `pilot-agents` | `0b035d5` | All five research roles, the evaluator prompt, orchestration and pilot tests match exactly. The tip has the same tree as `evaluation-harness`. |
| `regime-v1-dataset` | `e6bb0b9` | The conditional task and tooling are active. Keep the historical compiled cache archived. |
| `dhruv/proposal-and-examples` | `24b42c3` | All 16 original research files are present at their original paths. |
| `dhruv/import-teammate-work-2026-12-28` | `17d875a` | All 114 imported and original files are present. |
| `Dhruv_tests` | `52d0b16` | The [test workflow](../../../Dhruv_tests.md) combines these sources. |

The additional configured remote had a single branch at the same proposal commit. GitHub listed no forks or open pull requests. [PR 1](https://github.com/PrashanthBhaskara/AgentSharingPaper/pull/1) and [PR 2](https://github.com/PrashanthBhaskara/AgentSharingPaper/pull/2) merged into `main`. [PR 3](https://github.com/PrashanthBhaskara/AgentSharingPaper/pull/3) merged into `evaluation-harness` after the first harness merge. Checking `main` alone would miss the pilot.

The only alternate locations are the [upstream README versions](../2026-12-28/upstream-readmes/), the [older evaluator](../2026-12-28/upstream-variants/evaluation-harness/harness/evaluate.py) and the [inactive bytecode archive](../2026-12-28/upstream-variants/main/). The [original manifest](../2026-12-28/IMPORT_MANIFEST.json) records the provenance. The active evaluator supports the pilot's `keep_preds` argument. The [integrated grading code](../../../experiments/sharing_v1/grading.py) handles the regime terms that the original pilot grader does not support.

## Repeat the audit

From the repository root on the integration branch, run

```bash
python -B research/imports/2026-12-30/verify_branch_coverage.py --live
python -B -m unittest -v experiments.sharing_v1.test_workflow
```

The [checker](verify_branch_coverage.py) compares the committed tree to every local branch, every advertised remote branch and GitHub pull request head. Omit `--live` for an offline check of local and cached branch tips only. The script changes no Git refs or working files. If an object is unavailable, fetch the named source separately and repeat. A nonzero exit calls for review. A deliberate edit to an upstream file can trigger review even if the edit is correct. Never use an ancestry-only merge to silence a difference.

The 17 workflow tests passed. The [import verifier](../2026-12-28/verify_import_readonly.py) checked 91 imported and 16 original file hashes, 77,250 rows and seven CPU reference fits. The [existing rehearsal](../../reports/2026-12-30/REHEARSAL_v1.md) passed checksum and outcome checks for all 11 suites. This audit found no additional committed pilot outcomes. Unpublished runs on collaborators' machines are outside the scope of Git inspection.
