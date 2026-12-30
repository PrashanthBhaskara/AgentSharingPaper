# Did sharing help on `dev_00`?

**No reliable improvement emerged.** In this five-agent pilot, eight single-message continuations split evenly between better and worse results. The planned comparison showed **0.65% lower error** with sharing. Changing which independent no-message run served as the control reversed the conclusion. Only **one of eight** message continuations beat both no-message attempts.

[Comparison table](comparisons.csv) · [All 23 jobs](dispatch.csv) · [Message audit](packet_audit.csv) · [Metrics](metrics.json) · [Run record](run_record.json)

**Development evidence** · 30 December 2026 · `Dhruv_tests` · one synthetic regression task · five role prompts on a single Codex model · $0 additional spend observed

## What changed

Each row below compares the same eight message results to a different reference. Error is test mean squared error against the simulator’s true signal, after choosing the model by validation performance. Lower error is better. Positive gain favors the message.

| No-message reference | No-message error | With message | Mean gain | Change in error |
| --- | ---: | ---: | ---: | ---: |
| Prespecified control | 0.17421 | 0.17307 | **+0.00114** | 0.65% lower |
| Independent replay | 0.12857 | 0.17307 | **−0.04450** | 34.61% higher |
| Average of both control errors | 0.15139 | 0.17307 | **−0.02168** | 14.32% higher |

The last row averages errors. It does not ensemble predictions or choose the better control after seeing the result. The planned control remains the primary comparison.

![Per-message gains against the original no-message run and its replay. Only Transform to Black-box is positive against both.](paired_gains.png)

| Recipient | First model | No message | No-message replay | Transform message | Interaction message |
| --- | ---: | ---: | ---: | ---: | ---: |
| Black-box | 0.29712 | 0.29712 | 0.11743 | **0.11555** | 0.18093 |
| Generalist | 0.29907 | **0.01165** | 0.03541 | 0.07658 | 0.16653 |
| Interaction | 0.29720 | 0.15387 | **0.04127** | 0.09172 | — |
| Sparse linear | 0.30141 | 0.29867 | **0.29727** | 0.29933 | 0.29767 |
| Transform | 0.29757 | **0.02492** | 0.08708 | — | 0.15624 |

Bold marks the lowest observed error per recipient for orientation only. A dash indicates excluded self-delivery. Test results were never used to choose a production model. In just one arm, Black-box with the primary no-message prompt, validation favored keeping the first model.

**The largest apparent benefit nearly vanished on replay.** Transform’s message to Black-box improved error by 0.18157 relative to its assigned control, but by just 0.00188 relative to the second no-message attempt. Generalist did better without either message on both draws. Across all eight comparisons, one beat both controls, four lost to both and three changed direction.

### Robustness checks

| Check | Result |
| --- | --- |
| Reweight the five recipients equally | Mean gain −0.00600 |
| Remove one recipient at a time | Mean gain ranges from −0.04811 without Black-box to +0.03815 without Generalist |
| Choose either no-message run once for each recipient | 10 of 32 choices favor messages, 22 favor silence. Mean gains range from −0.05821 to +0.01485 |
| Compare the two no-message continuations | Root mean squared difference 0.09940 across five checkpoints |
| Score the next submitted model before validation selection | Mean gain +0.00116 against the assigned control |
| Evaluate against the actual noisy test labels | MSE 0.60518 without sharing versus 0.60098 with sharing. Mean normalized utility rose by 0.00423 |
| Split by donor | Transform +0.04453 and Interaction −0.04225 against primary controls. Each helped two of four. Both averages turn negative against replay |

The 32 control choices are correlated sensitivity checks. Their counts do not estimate the probability that a message helps. Normalized utility divides the MSE reduction from a training-mean predictor by its test MSE less the known noise variance.

## Why the messages were a weak test of new information

The two reports described related parts of one hidden rule. Their training evidence checked out against the original printed output, but each omitted a condition.

| Donor | What it sent | What the simulator actually does |
| --- | --- | --- |
| Transform | Negative curvature in `x025`. The square correlation was −0.254 versus +0.014 for the linear term. | The negative quadratic component is active only when `x027 ≤ 0.49645`. |
| Interaction | A positive interaction between `x027` and `x094`. Their product correlated 0.189 with the target. | A positive linear contribution from `x094` switches on when `x027 > 0.49645`. A raw product approximates part of that association. |

**Six messages repeated a supported claim that the recipient had already written down.** I matched the reported form and unordered feature set, then checked the direction and wording in the original notebooks. New evidence or framing could still be useful. The other two messages both went to Sparse linear, whose initial analysis failed. Absence from that notebook is weak evidence of novelty.

The [post-run notebook audit](packet_audit.csv) found that among the six deliveries with matching prior claims, four had just one alternative supported feature claim absent under this rule and two had none. Across the four, only two distinct alternatives were available. Neither identified the shared threshold. This audit used frozen notebooks only and did not trigger replacement experiments.

## Decision for the paper

Keep this as a pipeline and variability check. It establishes room for improvement after the first round, but the direction of the measured effect depends on the control draw. It supplies no basis for an always-share rule or a fitted gain estimator.

1. **Preserve the original comparison on fresh tasks.** The next planned case is `dev_01`, followed by `dev_02` and `dev_03`, subject to a fresh team overlap and spending check. Keep these development tasks out of model fitting. None was launched here.
2. **Measure what the recipient already knows.** Before measuring outcomes, record whether each packet repeats a supported mechanism, adds a missing condition or supplies stronger evidence. Keep empty candidate pools in the denominator. A separate experiment can compare a new condition, an already documented claim and silence at the same checkpoint. Freeze that selection rule before running it.
3. **Estimate run-to-run variation in both arms.** Use balanced independent draws for message and no-message continuations on new tasks. Keep the independent task as the unit for uncertainty. Apply the [existing development gate](../../../plans/2026-12-30/TEST_PLAN_v1.md) across all four tasks before expanding. Avoid tuning a rule on this one example.

## What the pilot measured

Five Codex researchers worked on the same synthetic regression problem through the repository’s [native interface](../../../../experiments/sharing_v1/native.py). Each wrote its own training analysis, Python predictor and evidence notebook. The sparse linear, transform, interaction and black-box roles had distinct starting strategies. The generalist had no prescribed strategy. All used `gpt-6.3-astra` at medium reasoning effort in the ChatGPT app’s bundled Codex CLI, version `0.180.0-alpha.5.1`. This compares five research strategies on one model family. No Claude or API-key run is included.

Each researcher saw 1,500 training examples with 100 features through a Python analysis that ran in a local sandbox. The grader used 750 separate examples to select models and 10,000 examples to evaluate them. The isolated grader received validation and test features. The scoring process held their targets. No test outcomes, generator details, team results or other workers’ files were in the recorded model prompts.

The [development plan](../../../plans/2026-12-30/TEST_PLAN_v1.md) allows up to three explorations. I fixed the allowance at **one training exploration and one submission** per job before running the pilot. Each job used two fresh, text-only Codex calls. The second received its own script and bounded output. The same source and time limits applied across arms. Calls had a 175-second timeout, training checks 25 seconds and grading 30 seconds for fit and prediction. No model accessed tools directly. Generated Python ran with a restricted macOS filesystem and networking disabled. A synthetic test confirmed blocked reads, writes and socket binding, and a second fixture checked grading.

After the first submission, I froze each researcher’s code, notebook, validation MSE and status. A continuation reconstructed that state from the saved files. This tests an explicit handoff at a checkpoint. It does not copy a model’s internal state or random stream.

- **No message** gives the recipient one more independent attempt.
- **Replay** gives a second independent attempt with exactly the same starting prompt as no message. The difference estimates run-to-run variation at that checkpoint.
- **One message** adds the first supported notebook entry from one of the two designated senders. The packet includes the claim, form, features, evidence, conditions and limitations. The recipient can verify, ignore or use it. There is no self-delivery, combined packet or replacement after outcomes.

The [frozen design](run_record.json) uses five controls, five replays and eight directed message comparisons. Transform and interaction each send to the other four roles. Three recipients therefore contribute two comparisons each, reusing their control. Continuations were dispatched in the repository’s seeded shuffle. Each run used an independent session. Model sampling seeds were unavailable.

### Scoring and uncertainty

The lower validation MSE wins between the new attempt and the saved model, with ties going to the saved model. With that choice locked, compute **risk** as the mean squared difference between its test predictions and the simulator’s known conditional mean. Removing test-label noise makes small differences easier to see.

**Gain = no-message risk − message risk.** Positive values favor sharing. The primary result averages eight directed comparisons with equal weight per comparison. Percentage improvement divides that average by the corresponding mean no-message risk. The next-submission score ignores validation selection. Secondary checks use the observed noisy labels, give each recipient equal weight, and change the choice of no-message draw.

The five pairs of no-message runs measure variability. Their root mean squared difference is a descriptive scale for an individual checkpoint. It is not the standard error of the mean gain. The 32 possible ways to pick one control per recipient reuse the same recorded predictions. They are a sensitivity check and involve no additional inference. We count absolute changes at or below `1e-10` as ties.

All eight comparisons share one development task, the same test rows and two donor reports. They cannot supply eight independent replications. No task-level confidence interval or population-level hypothesis test is justified. The experiment does not identify the value of broadcasting every discovery, repeated sharing, other models, or when to send a message.

## Duplicate check and provenance

The run started from [Dhruv_tests at 6aa86df](https://github.com/PrashanthBhaskara/AgentSharingPaper/tree/6aa86dfd7fc126e4240293c7bc05808c2b19bba0). The task fingerprint is `f6163339610a3a457ced5d63475997c08e5e50df2397e114aecb962e361382f4`. The [run record](run_record.json) includes the training CSV hash and operator checksums.

- I checked seven team branch tips, one personal remote branch, three PR heads, the reachable local Git history, issues, PR discussions, reviews, commit comments, tags, forks, releases, Actions runs and artifacts. The [earlier five-role pilot](https://github.com/PrashanthBhaskara/AgentSharingPaper/pull/3) used `main_000`. The [conditional-task result](https://github.com/PrashanthBhaskara/AgentSharingPaper/pull/2) concerned `regime_v1_000` and a single transform researcher. None of the 11 committed training datasets matched this task numerically.
- Before dispatch the local run tree contained 47 manifests. All 276 pre-existing usage records were fixtures. The six completed native fixture reports concerned `S02_0`. Prior `dev_00` screen, timing and control results used scripted researchers. The existing five-job native bundle contained no returned submissions. I reused that verified bundle.
- Local startup logs preserve two unsuccessful attempts to start the first job. One failed configuration validation and the older CLI rejected the model on the other. Neither produced a completed turn, exploration or model artifact. The bundled client accepted the pinned model. No completed model turn or graded experiment was rerun.
- The only duplicated initial prompts in the completed jobs were the five planned no-message pairs. Each one had a distinct continuation and usage record. The [dispatch ledger](dispatch.csv) gives the checkpoint, packet, prompt, source, prediction and trace hashes. Use the task fingerprint, model and design together to detect future overlap.

The checks cover the visible repositories and local records. They cannot rule out unpublished or in-progress teammate work. This local report has not been sent to teammates or pushed to GitHub.

## Usage and failures

**No additional charge or credit drawdown was observed.** The CLI required ChatGPT sign-in. Its clean environment supplied no API keys. User configuration was excluded, including the usual priority setting. Only the subscription-authenticated Codex client and local CPU computation were used. [OpenAI’s Pro usage guide](https://help.openai.com/en/articles/9793128-about-chatgpt-pro-tiers) describes the shared weekly allowance and how credits can be used after it is exhausted.

The same account’s displayed weekly usage went from 1% to 2% during the work. The displayed credit balance was identical across all 18 checks logged through export. One intermediate budget check returned a transient hold while the reported balance remained unchanged. I verified the account, remaining allowance and balance before dispatching another batch. The percentage is rounded and account-wide. Billing evidence comes from the account meter. I did not inspect an itemized invoice.

| Resource | Observed |
| --- | ---: |
| Initial jobs / continuation jobs | 5 / 18 |
| Completed Codex turns | 46 |
| Input tokens including cached tokens | 746,958 |
| Cached input tokens | 21,760 |
| Output tokens | 99,691 |
| First valid dispatch to last grade | 621.0 seconds |
| Sum of job durations, including concurrency | 2,220.9 seconds |
| Local grading fit and prediction time, summed | 6.86 seconds |
| Successful training checks | 22 / 23 |
| Valid graded submissions | 23 / 23 |

Sparse linear’s initial analysis imported `threadpoolctl`, outside the agreed list. It received the checker error, submitted a valid model and continued from that exact state. All 18 continuation analyses succeeded. Every completed client turn carried the same notice about omission of optional skill descriptions. The role instructions were included directly in each job. There were no external tool events in the recorded researcher turns.

## Verification and local artifacts

[verify_tables.py](verify_tables.py) reconstructs each gain from the small [dispatch ledger](dispatch.csv), verifies unique job IDs, checks for unplanned identical opening prompts and recomputes the 32 control selections. It uses only the Python standard library.

[verify.py](verify.py) additionally requires the local archives. It verifies their inventories, regenerates the data splits using the frozen task generator, evaluates the known signal separately, checks all prediction receipts and recomputes validation selection, test scores and paired gains. It never executes a submitted model. All 23 submitted sources and all 23 prediction-vector pairs were distinct.

From the repository root, run either check without inference.

```sh
python -B research/reports/2026-12-30/dev00_v1/verify_tables.py
python -B research/reports/2026-12-30/dev00_v1/verify.py
```

The original data and jobs remain in the locally ignored `runs/dhruv_v1/` tree.

| Directory | Contents |
| --- | --- |
| `dhruv-prefix-20261230-v1/` | Original five public inputs and isolated grading kit |
| `dev00-codex-20261230-v1/` | Frozen design, dispatchers, sandbox checks, startup records, prompts, public response traces, training outputs, grades, usage checks and audit code |
| `dev00-codex-20261230-v1-forks/` | Frozen checkpoints, sender mapping, eight packet deliveries and ten no-message jobs |
| `dev00-codex-20261230-v1-report/` | Final native responses, prediction arrays, paired outcomes and summary |

The native summary groups messages by slot. The tables here join the sender through the private assignment ledger, because the same slot can refer to different senders. Keep the small report and raw archives separate when sharing results.
