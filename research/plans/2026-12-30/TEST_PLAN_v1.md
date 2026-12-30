# When should a research agent share a discovery?

**Development protocol v1 · 30 December 2026 · Dhruv_tests**

[Operator guide](../../../experiments/sharing_v1/README.md) · [Registered suites](../../../experiments/sharing_v1/protocol.py) · [Proposal](../../proposals/2026-12-03/PROPOSAL.md) · [Worked examples](../../examples/2026-12-03/EXPERIMENT_EXAMPLES.md) · [Earlier task catalog](../../../AGENT_SHARING_EXPERIMENT_CATALOG_2026-11-25.md)

## Decision and study sequence

An agent has a candidate discovery and another agent could continue alone. Should the first agent send it now, defer it, or keep working independently? We separate three questions.

1. **Causal comparison.** Does delivering a frozen finding change a recipient's predictive risk, holding the checkpoint and further work fixed?
2. **Prediction.** Do features available before delivery improve the choice of recipient or discovery on different tasks?
3. **Team decision.** Does a frozen rule beat both independent work and unconditional sharing once communication displaces research?

The [import review](../../reports/2026-12-28/TEAMMATE_SYNOPSIS_v2.md) describes reported saturation on the original bank and one partial result on the harder bank. No original paired prediction archives accompanied those observations. Repeat a blind headroom check with the same model version across researchers before interpreting differences between roles or generators.

The next open-ended test uses the team's actual model interface on `dev_00`. Each of the five researchers works independently. Transform and interaction are the prespecified senders because their search strategies address different conditional structures. All five can receive another worker's finding. Inspect failures, empty-replay variation, headroom, and whether discoveries cover different terms across `dev_00`–`dev_03`. This is the cheapest way to learn whether the proposed larger test is informative.

## What we will run

A research decision in the controlled protocol means selecting one predictor modification. A continuation starts at a frozen checkpoint and includes one or three decisions. A team session contains the entire team. Counts below are ceilings for the controlled runner. Native Python research jobs are budgeted separately.

| Suite | Population and intervention | Design | Maximum research decisions |
| --- | --- | --- | ---: |
| `smoke` | Original, conditional and mixed-polynomial cases | 12 initial decisions and up to 18 one-step continuations | 30 |
| `bank` | Ten original tasks plus the committed conditional task | Mean, raw LassoCV, 40-tree depth-three boosting, privileged basis OLS and exact mean | 0 |
| `references` | 24 core and six stress tasks | Mean, LassoCV, same tree baseline and exact mean | 0 |
| `screen` | Original 000, regime 000, four new regime tasks | Five roles, two repeats of two no-message replays per role | 150 |
| `core` | Six mechanisms with four parameterizations each | Two donors, two recipients, up to three arms, three repeats, three decisions per continuation | 1,392 |
| `regime` | Eight new regime tasks | All five roles, up to two peer packets, no self-delivery, three repeats, three decisions | 976 |
| `timing` | Six reference cases and four screening tasks | Two recipients, never, early or late, three repeats and a common terminal time | 580 |
| `controls` | Same ten diagnostic cases | One generalist in up to two histories, up to seven arms, two repeats | 870 |
| `stress` | Six diagnostic laws | Same fork design as core, reported by case | 348 |
| `team_equal` | Four separate development regime tasks | Seven policies, three sessions per task and policy, 12 research decisions each | 1,008 |
| `team` | Same four policy tasks and seeds | Same 84 sessions, budget of 12 slots with routing charges | 1,008 |

The decision counts exclude fixed statistical fits, controlled history construction, optional feature judges, offline training and scoring. The [plan command](../../../Dhruv_tests.md) lists exact task IDs and assumes six team policies unless `--learned` is specified. The core ceiling is **432 continuations** plus 96 prefix decisions. The five-role regime ceiling is **312 continuations** plus 40 prefix decisions. It includes three recipients with three arms and two senders with two arms per task and repeat. Counts fall when no supported distinct discovery is available.

### Data and known solutions

[The generator adapter](../../../experiments/sharing_v1/tasks.py) reads the 11 published tasks through the team's harness. It evaluates their stored equations on the released covariates, which are rounded in the CSV files. It uses the original standardized bases for `main` and the conditional bases for `regime_v1`. The 16 new development tasks use the team's regime generator with seeds `[20261230, i, k]`, k=0 for mechanisms and 1–3 for train, validation and test. They retain 100 features and 1,500 / 750 / 10,000 rows at full precision.

| Group | Role | Leakage rule |
| --- | --- | --- |
| `main_000`–`main_009`, `regime_v1_000` | Public reference and reproduction only | Assume possible contamination. |
| `dev_00`–`dev_03` | Difficulty, replay, timing and mechanism checks | Exclude from the gain fit. |
| `dev_04`–`dev_11` | Eight grouped training and diagnostic tasks | Hold out the entire task, including every sender, recipient and repeat. |
| `dev_12`–`dev_15` | Frozen team comparison rehearsal | Keep outside training. Both budget comparisons use these same four tasks. |
| `S01`–`S06` | Linear, mixed polynomial, centered square, product, threshold, periodic | Leave out one whole mechanism including all four variants in the diagnostic fit. |
| `S07`–`S12` | Variable noise, redundant proxy, nuisance fit, correlation shift, XOR, missing covariate | Inspect individually. These mechanisms address different failure modes. |

For the core cards, variants 0–3 use signal multipliers 1, −0.75, 1.25 and −1.5 with noise standard deviations 0.5, 0.35, 0.75 and 1.0. Variant zero follows the reference. Later variants shuffle feature positions. Card samples derive from `[20261230, card, variant, split]`. The standard sizes are 256 / 128 / 4,096. S09 has 32 training rows. S10 changes only the test correlation. S12 evaluates the conditional mean given observed inputs and integrates out the missing latent variable. See the [solution cards](../../examples/2026-12-03/EXPERIMENT_EXAMPLES.md) for the analytic checks.

All 57 tasks are development material. The public code discloses the generators. A later confirmation bank needs new, inaccessible source lineages and locked settings. More seeds from a generator support a within-family test. They do not establish transfer to new mechanisms or domains.

## Intervention and measurement

The controlled model receives one common training-residual screen, its validation history and visible state. It chooses an additive term or a fixed tree predictor. Menus cover linear, squared, threshold, sine, tanh, product, sine-product and gated terms. The pair search first screens raw products. A delivered packet can also put its suggested term on the menu. Thus this measures the joint effect of the report and the option to try its specific feature. The open-ended jobs let the recipient write its own model.

Freeze after one independent decision per role. A controlled candidate is eligible only if its measured validation MSE decreased relative to the previous incumbent or training mean. This is an operational evidence rule. A native candidate is the first supported entry in a donor's submitted notebook and requires separate fidelity review. Deduplicate identical packets, exclude the sender, and never search for replacements after the cutoff. Empty pools remain in the denominator. The slot labels `d1` and `d2` describe eligible order. Join on packet hashes for same-discovery comparisons across recipients.

Both arms restore the serialized state with the same training data, choice rules and remaining horizon. The runner randomizes arm order within task, role, history and repeat. It uses paired seeds for ordinary comparisons and a different stream for the independent empty replay. Seeds are requests to a model server, so quantify actual variation. The only memory is the supplied state. A stateless model cannot recover an unobserved internal session state from this record.

**Primary local quantity.** Let R be the average squared difference between a selected predictor and the known conditional mean on sealed covariates. The gain of sending d is `R(no send) − R(send d)`. Higher values are better. Keep a submission only through the lowest validation MSE, breaking exact ties in favor of the incumbent. Use the training mean only when no valid artifact is available. Persist the failed attempt even when the incumbent survives. Secondary quantities are noisy test MSE, its reduction, and the change in the team's normalized utility `(MSE_mean − MSE_model)/(MSE_mean − noise variance)`. An invalid denominator yields a missing normalized score. Finite-sample utility can exceed one.

On each problem, average repeats and dependent contrasts within the relevant analysis cell. Then average over tasks. Inspect per-family risks and normalized changes because raw risk units differ substantially across cards. The reported 2,000-draw task bootstrap describes development variability conditional on this mix. Repeats, copies, candidates that share controls and role outputs are dependent. The four policy tasks and six core families cannot support a broad generalization claim.

### Prespecified diagnostic contrasts

| Question | Comparison and interpretation |
| --- | --- |
| Does delivery matter? | Compare each `d` to `none`. Record first-step and horizon effects. Require a separate negative or null record if the effect vanishes by the last decision. |
| Does prior knowledge matter? | Compare send gains across recipients of the same hashed packet. In `controls`, repeat within a constructed generalist state that already tested the term. Report whether the term survived validation. The construction adds evidence and an extra pre-boundary attempt. |
| When should we share? | Freeze the first eligible packet before assignment. Deliver after round 1, after round 3, or never, with every branch ending after round 4. The direct early-minus-late contrast holds message content fixed. |
| Does evidence help? | Compare full with stripped evidence, full with a neutral notice and an overgeneralized version with its faithful original. Text-sensitive conclusions require actual language readers. |
| Can failures help? | Send the first naturally refuted attempt when available. Record zero exposure explicitly. Do not manufacture a failed finding or pool this with corrupted advice. |
| How much is random variation? | Compare two freshly restored no-message copies. Report RMS paired noise and fallback frequency alongside apparent gains. |
| Do roles discover different structure? | Use graded coverage and held-out risk separately. The [regime grader](../../../experiments/sharing_v1/grading.py) gives partial credit and handles shared gates following the [team rubric](../../../docs/regime_v1.md). Truth, overlap with true terms, residual projections and oracle conflicts remain evaluator-only. |
| Does more communication help the team? | Compare always with never, once, random, novelty and the frozen positive-gain gate. Compare one generalist using all slots with the independent pair. Report both worker scores, validation-selected team score, delivery counts and prediction disagreement. |

These implement the core of E01–E09 in the [earlier catalog](../../../AGENT_SHARING_EXPERIMENT_CATALOG_2026-11-25.md). E10, different donor ages at the same recipient boundary, requires distinct saved donor prefixes. E11 needs matched low- and high-coupling variants. E12 needs separately pinned model pairs. The native screen can record different models across roles. Role effects and provider differences remain confounded unless crossed. We defer those three contrasts, full-solution exchange, external puzzle and coding tasks, and the execution islands until the paired design works on unseen cases.

## Learning and testing a sharing rule

The target is the mean paired reduction in risk conditional on the visible state, candidate, remaining budget and horizon. The first estimator is standardized ridge with a training-only scale, unpenalized intercept, fixed penalty 1 and zero send threshold. [Feature extraction](../../../experiments/sharing_v1/protocol.py) uses relative visible validation improvement, whether the term is new, compatibility with the current basis, fraction of new feature names, a prior trial absent from the best basis, packet length, recipient validation MSE and feature overlap. These are proxies. The [team evaluator](../../../.claude/agents/transfer-evaluator.md) can independently rate five categories for a diagnostic fit.

Average the paired labels over repeats. Fit each held-out group's predictions using only other groups. Compare RMSE, out-of-sample R², four calibration bins and the ordering of untied two-candidate outcomes. Compare local policy gains with zero, training-mean and sender-only predictions, uniform sending, novelty and overlap. Report how many checkpoints had no choice. In this diagnostic the full estimator can pick the highest positive prediction among two candidates or abstain. The independent evaluator cannot access outcomes or answer keys.

Freeze the estimator before the team comparison. Each transform and interaction worker completes its round before either receives the other's report. At each of the first two boundaries the worker can send one newly supported report. `once` uses the first boundary, `always` all eligible boundaries, `random` a fair coin, `novel` an untried and unseen term, and `learned` a strictly positive prediction. Each policy runs fresh end to end. A model trained at the first boundary is extrapolating at the second. One final submission is chosen using validation alone.

The two team suites separate exposure from opportunity cost. In `team_equal` all policies have 12 research actions. In `team` every eligible routing decision costs its recipient one slot even if it declines. Each worker begins with six slots, and a solo worker gets twelve. The charge is a sensitivity assumption. Real deployment needs measured end-to-end dollars, model-specific tokens, cached use, computation, queueing, reading, verification, failed calls and final selection. A router cannot claim a cost advantage from this accounting alone.

## Stop, expand or narrow

1. Stop the affected run for a split mismatch, missing checkpoint, leakage, incompatible model or environmental drift. Preserve its evidence and start a new version after diagnosis. Count ordinary refusals, failures and budget exhaustion as attempts.
2. For the four-task native screen, proceed to larger label collection only if at least three tasks yield a supported peer finding and a recipient with room to improve above empty-replay noise. Compare the recipient's excess risk with RMS empty-replay variation on that same task. Audit whether the report supplies a genuinely missing component. If results saturate or candidate yield is poor, revise the development tasks before spending more.
3. Treat no improvement over the sender-only and simple rules on disjoint groups as evidence against useful recipient conditioning. If gains disappear under a realistic cost allowance, report that boundary. A negative result still answers the original question.
4. Before confirmation, freeze one primary contrast, the minimum worthwhile difference in declared units, allocation, model identities, extraction rule, communication cost and stopping rule. Size independent task groups from paired development variance. Use a separate calibration split for any tuned threshold and untouched evaluation tasks for the final decision. Treat all other contrasts as exploratory unless multiplicity is addressed in advance.

This version is an implementation and development plan. The [rehearsal record](../../reports/2026-12-30/REHEARSAL_v1.md) documents software behavior. No live LLM evidence, funded batch, preregistration or claim of ICML-level empirical validation is implied.
