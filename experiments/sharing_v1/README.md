# Running sharing experiments

[Branch entry point](../../Dhruv_tests.md) · [Experimental design](../../research/plans/2026-12-30/TEST_PLAN_v1.md) · [Original pilot](../../pilot/README.md)

Run all controller commands from the repository root. Use `python -B` throughout. [requirements.txt](requirements.txt) records the tested scientific stack for Python 3.12. The test command below uses Python's standard unittest runner and preserves its fixtures.

## 1. Verify and inspect

```bash
python -B -m unittest -v experiments.sharing_v1.test_workflow
python -B -m experiments.sharing_v1 plan --learned
python -B -m experiments.sharing_v1 run smoke
```

A successful command prints an ID. Omitting `--id` creates a timestamped ID with a random suffix. The following examples use named IDs so the next command can refer to its input. Use new IDs for each execution. A completed run has a `complete.json` checksum inventory. A failed attempt keeps all partial files. Never resume in place.

## 2. Controlled experiments

The default researcher is a seeded, role-biased decision rule. It exercises delivery, fitting and analysis on real task arrays. Its response to advice is hand programmed. In particular it cannot distinguish persuasive wording from weak wording. The local text option below replaces the decision rule while keeping the menu fixed.

```bash
python -B -m experiments.sharing_v1 run bank
python -B -m experiments.sharing_v1 run references
python -B -m experiments.sharing_v1 run screen
python -B -m experiments.sharing_v1 run core --id core-a
python -B -m experiments.sharing_v1 fit core-a
python -B -m experiments.sharing_v1 run regime --id regime-a
python -B -m experiments.sharing_v1 audit regime-a
python -B -m experiments.sharing_v1 fit regime-a --id router-a
python -B -m experiments.sharing_v1 run timing
python -B -m experiments.sharing_v1 run controls
python -B -m experiments.sharing_v1 run stress
python -B -m experiments.sharing_v1 run team_equal --router router-a
python -B -m experiments.sharing_v1 run team --router router-a
```

`fit` requires at least three eligible source groups from `core` or `regime`. Use the regime fit for the first team comparison. Fitting on the core bank changes the transfer question. Without `--router` the team comparison has six policies. A frozen model from a different source revision, engine, model ID, or overlapping training split is rejected. This protection compares source hashes, including the role files, independently of the Git commit.

### Local model option

Supply a trusted, **local-only**, stateless, tool-free text server. Check that its weights, tokenizer, decoding settings, context limit and model identifier are fixed. No server starts as part of this project. Ensure it cannot forward requests to another provider. The following invocation is an example for a configured server with the exact model identifier stored in `MODEL_ID`.

```bash
python -B -m experiments.sharing_v1 plan smoke
python -B -m experiments.sharing_v1 run smoke --engine local --model "$MODEL_ID" --port 8080 --max-calls 30
```

[driver.py](driver.py) defines the wire contract. The controller sends a stateless JSON POST to `127.0.0.1:<port>/v1/chat/completions` with `model`, two `messages`, `temperature=0.4`, integer `seed`, `max_tokens=64` and `stream=false`. The response must echo the model ID and supply `usage.prompt_tokens`, `usage.completion_tokens`, and `choices[0].message.content`. The last field is a string such as `{"choice":0}`. A model sees the controller's train-only candidate screen, its own visible history and a message when scheduled. It gets no file or shell tools.

The plan lists the maximum calls, including prefixes. The explicit operator cap must cover the plan and the runner stops at the planned ceiling. Each serialized request is capped at 16,384 bytes. The socket timeout is 30 seconds. A timed-out call counts, and unknown usage is recorded. Invalid choices consume a round. A server contract error stops the run. There are no automatic retries. Measure inference compute, cached use and actual money separately before claiming cost efficiency. The local interface was exercised with a fake transport only.

### Where to look

| File under `runs/dhruv_v1/<id>/` | Use |
| --- | --- |
| `manifest.json` | Code and prompt hashes, Git revision, versions, seed, tasks, model and call ceiling. |
| `events.jsonl` | Ordered requests, decisions, state freezes, replay assignments, routes, scores and failures. Keep private. |
| `private/<task>/task.json` and `splits.npz` | Generator metadata, arrays, hidden solution and fingerprint. |
| `private/<task>/outcomes.json` | Checkpoint and trial outcomes, per-worker results, selected model, available oracle diagnostics or fixed baselines. |
| `paired.json` | Matched gains for the individual contrasts. The same control can appear in several contrasts. |
| `summary.json` and `timing.json` | Attempt counts, failures, simulation budget, task-averaged gains, descriptive uncertainty and controller timings. |
| `judge_input.json` | Opaque pair IDs with messages and recipient-visible state. Inspect for self-identifying text before blind rating. |
| `fit.json` in the fit archive | Repetition-averaged labels, held-out predictions, calibration, ranking, local policy estimates and the final frozen model. |

For a rubric diagnostic, give a separate evaluator only the curated items in `judge_input.json` and the [five-feature rubric](../../.claude/agents/transfer-evaluator.md). Keep the order randomized. Collect the ID-indexed scores into a fresh file outside the source archive. Then run `python -B -m experiments.sharing_v1 fit regime-a --scores runs/ratings-a.json`. The original pilot validator checks the five unit-interval ratings. This fit is diagnostic only. The deployed rule uses reproducible proxies available at the boundary.

## 3. Open-ended jobs using the original Model interface

Use this path for the team's Python researchers. It separates the agent, grading and controller environments. It exports requests and imports results. Provider orchestration stays with the experiment operator. It is a one-step feasibility study and has its own output schema.

```bash
python -B -m experiments.sharing_v1 prepare dev_00 --id prefix-a
python -B -m experiments.sharing_v1 audit prefix-a
```

1. Keep `assignments.json` private. Work in its order. Provide each researcher only a fresh copy of its `jobs/<job_id>/` folder containing `brief.md`, `train.csv` and `checkpoint.json`. Never mount the project checkout, another job, the grader, or the parent run folder. Start a fresh session for every job with the same tools and exact model within a matched comparison. The brief applies the original role and model rules through a file exchange. Do not invoke the original mutable workspace commands.
2. Limit the worker to three train-only explorations and one submission, with an externally enforced time, token and spending cap. Collect its `model.py` and `notebook_update.json`. The notebook follows [the pilot schema](../../.claude/agents/researcher-transform.md). Use one mechanism per finding. A new finding at this stage is supported by the worker's own training checks. Validation feedback reaches the next job at the checkpoint.
3. Have a **trusted grading operator** run the exported `grader/` kit in an isolated environment with no network, secrets, repo, hidden labels, other runs or external writable mounts. Provide only the kit, the single submission and a new output path. Keep the inputs read-only and retain all grading outputs. The static checker and Python isolated mode alone cannot confine arbitrary code. The grader sees feature matrices and training targets. Researchers never receive the grader's data or predictions.

```bash
# Only inside the isolated grading environment, with grade/ still absent
python -I -B grader/grade_submission.py model.py grade
```

4. Return one directory per opaque job ID in a **separate** return root such as `runs/returns-a/`. For each successful submission include `model.py`, `notebook_update.json`, `grade/receipt.json`, `grade/predictions.npz`, `usage.json` and `trace.json`. The model, input and prediction hashes are checked. The operator must vouch for execution provenance. Preserve the grading logs in their original location.
5. Record sanitized prompts, visible responses, sampling settings, tool outputs, runtime versions, budget limits and failure details in `trace.json`. Keep secrets and hidden reasoning out. The following `usage.json` is a schema illustration. Substitute the real job ID, immutable model ID and measurements. Zero is only appropriate when observed.

```json
{
  "job_id": "opaque-id-from-assignments",
  "status": "ok",
  "model": "exact-provider-snapshot-or-local-checkpoint",
  "input_tokens": 1200,
  "output_tokens": 150,
  "cached_tokens": 0,
  "explorations": 2,
  "usd": 0.01,
  "seconds": 22.4
}
```

Each failed job still requires its trace and usage with status `refused`, `malformed`, `timeout`, `invalid`, `exhausted` or `error`. Preserve any partial artifacts. Record unresolved billing as a pending reconciliation outside the sealed return before collection. Missing jobs block collection. Invalid successful returns fail the batch for review. Preserve the failed attempt and use a corrected, newly versioned return root and output ID.

```bash
python -B -m experiments.sharing_v1 collect prefix-a runs/returns-a --id forks-a
# Repeat steps 1–5 for the new jobs under forks-a, using the corresponding grader.
python -B -m experiments.sharing_v1 collect forks-a runs/returns-b --id report-a
python -B -m experiments.sharing_v1 audit report-a
```

The first collection produces 10–18 requests from five frozen prefixes. Each recipient gets a no-send control, an independent empty continuation, and at most one supported finding from each of transform and interaction, excluding itself and exact duplicates. The first eligible notebook entry per donor is used. The second collection reports improvement on the next submission and on the best validation-selected artifact including the prefix. `step1_gain` scores the new attempt alone for native jobs. Controlled runs use the incumbent after one more choice. Keep those endpoints distinct.

For a repeat, retain the same frozen fork requests, collect a new set of independent responses in a fresh returns directory and call `collect` with a new report ID. Retained prefixes and repeats share an ancestry group. The collector verifies model identity and reported exploration counts. The operator enforces the external provider and sandbox budgets.

## 4. Existing teammate runs

```bash
python -B -m experiments.sharing_v1 legacy /path/to/pilot-run main_000
```

The reader expects the original `private/run_config.json`, `pairs.json` and `agents/<id>/preds/iter_NNN.npz` and `forks/<id>/preds/iter_NNN.npz` under `private/`. It recomputes both score conventions, checks recorded utility differences when available, and lists missing predictions. Use the original published task ID. Legacy observations have asymmetric controls and stay out of the new training set.

The original files remain in place. New records are exclusive creations under `runs/dhruv_v1`. Retain external return folders, environment records, logs and unsuccessful attempts. The checksum inventory detects changes relative to its completion record and does not authenticate an untrusted operator.
