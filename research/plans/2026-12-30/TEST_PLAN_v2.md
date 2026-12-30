# Study v2 · Conditional value of a peer finding

Locked local development design for `sharing-20261230-b48-v1` on 30 December 2026. This is a prospective internal record, not an externally registered trial. [Original plan](TEST_PLAN_v1.md) · [Open-ended pilot](../../reports/2026-12-30/dev00_v1/README.md) · [Implementation](../../../experiments/sharing_v2/)

## What changed after the pilot

The previous single task gave a gain of 0.00114 against one no-message continuation and −0.04450 against another. Six of eight reports repeated an existing finding. One task provides no estimate of between-task variance. Do not pool it with this new study or train on it. Replace a universal benefit assumption with a conditional signed effect. An unchanged action, harmful advice and an invalid attempt all count.

The controlled experiment asks whether **one additional peer recommendation** changes a receiver’s choice of a regression term, holding the action space, current predictor, evidence available locally, validation rule and horizon fixed. Every receiver is a real language model. Predefined features and a numerical grader replace open-ended program generation in this experiment. The result applies to this task distribution and these prompts. It does not estimate autonomous team performance.

## Sampling, assignments and controls

- Generate 48 independent blocks. Each contains six separate regression tasks, one per fixed template, shuffled. Draw fresh coefficients, covariates and noise for all 288. Use independent splits for screens, fitting, validation and testing, except the deliberate copying of local screen rows in the repeated condition. No task or output from v1 enters the sample.
- Independently randomize two tasks per block to each condition. **Fresh** uses a separate population sample. **Repeated** reuses the exact local sample and numeric evidence. **Subgroup** uses a separate sample restricted to one half of the population. A repeated recommendation may still convey a judgment. The subgroup is labeled, not fabricated. The receiver always sees the same five choices, its screen and the sampling description. It either receives a frozen proposal with a measured score or receives no report. Both branches have the same candidate set. The only branch-specific input is the delivered report.
- One GPT-6 Luna low-effort sender chooses a term for each case using its own training screen. The controller attaches that term’s observed scores. The report is fixed across all receiver conditions. One receiver call covers a block, with all six messages delivered or all withheld. Within-context spillover is possible, so the intervention is delivery of the batch and contextual subgroup differences are secondary.
- Cross receiver model (`gpt-6-luna`, `gpt-6.3-astra`), reasoning effort (low, high) and delivery (off, on) in every block. Run a second independent draw of all eight cells for zero-indexed blocks 5, 11, …, 47. Randomize order within blocks and shuffle blocks. Independent, text-only sessions, no tools or model-supplied code. No paired random seed is available. A repeated draw reuses the exact inputs and has its own trace. Do not rerun completed trials.
- Sender failure means no recommendation and remains in the intended assignment. Receiver failure scores the incumbent for each failed case. Preserve timeouts, malformed returns, extra-tool events and invalid choices. If a model cannot be accessed, the account limit is approached, provenance fails or the environment changes, stop the affected execution and report incomplete blocks. Keep technical startup failures without a completed response separate. No significance-based stopping.
- Maximum 48 sender and 448 receiver turns. Use only the included ChatGPT subscription at Standard speed. No API keys or extra spend. Check allowance and unchanged credit balance before each bounded batch. Suspend dispatch at 10% weekly account usage or an account or balance change. Bound each request to 150 seconds and a 32,768-token context setting. Report wall time, input, cached input, output and reasoning tokens where available. Compare Standard rate-card units separately from actual charges.

## Analysis locked before collection

The incumbent predicts 0.7 times the first covariate. A chosen feature adds a least-squares adjustment with intercept to this fixed base. Keep the new model only if it strictly improves validation MSE. The outcome R is mean squared error to the true conditional mean on 4,096 unseen covariate rows. Positive gain equals R(no message) − R(message). Also record noisy MSE, exact best-option choice including ties and raw term before validation selection. A failed response retains the incumbent and counts as a failed choice.

Average draws inside each block, case, model, effort and arm. Contrast arms within case, average cases and settings within block, then weight blocks equally. Primary test is the two-sided one-sample t test of 48 block gains against zero at 0.05, with a 95% t interval. Report a 10,000-resample paired block percentile interval and a leave-one-block-out range. Use 0.02 absolute risk units as a provisional practical threshold, approximately two percent of the residual signal scale. Statistical detection and practical importance answer different questions. No equivalence claim from a large p-value.

Apply Holm adjustment jointly to these eight two-sided secondary block contrasts.

1. Average receiver risk advantage of Astra over Luna, averaging effort and delivery.
2. Average risk advantage of high over low effort, averaging models and delivery.
3. Model by effort interaction in average risk advantage of high effort, Astra minus Luna.
4. Difference in sharing gain, Astra minus Luna.
5. Difference in sharing gain, high minus low.
6. Model by effort interaction in sharing gain, high-minus-low for Astra minus that for Luna.
7. Fresh minus repeated sharing gain.
8. Fresh minus subgroup sharing gain.

All cell-specific intervals, exact choice rates, no-message replay variation, timing, disagreement, rule comparisons and resource tradeoffs are descriptive. The paired t analysis assumes independent exchangeable blocks and an approximately normal mean. Report ties, extreme block sensitivity, correlated trials and failures. Repetition cannot add independent units. The fixed templates restrict generalization.

## Modelling and sizing

Use the first 32 block IDs to train a ridge model for signed gain. Standardize training features only, leave the intercept unpenalized and fix the penalty at 10. Features may use only evidence known before delivery, model, effort, sampling regime, sender-receiver disagreement and prespecified products. Evaluate once on IDs 32–47. Compare send-all, silence, a simple new-population-evidence rule and the training mean. Score predicted gains, realized gains, coverage and false sends. Keep the fixed test split separate from the full-sample paired test. Offline policies assume no spillover between decisions within a call. Report an additional whole-block policy that respects the actual batch treatment. No tuned threshold or router generalization claim.

Plan using a paired noncentral t distribution over independent block differences. With 48 blocks and 80% target power at two-sided 5%, sensitivity is about 0.41 within-block-difference standard deviations. Vary the assumed standard deviation, practical target and multiplicity. Recompute sample-size scenarios for a new study with the observed block dispersion plus a conservative inflation. Check distribution sensitivity by resampling centered block gains. Never size from the favorable tail or continue collection until significance appears.

Keep v1’s five-agent native screen separate. A native extension should balance both message and no-message draws, freeze real checkpoints and peer claims, and contrast already-documented versus genuinely new claims on fresh tasks. The next development IDs remain dev_01 through dev_03. Keep them and all v2 examples out of any eventual external confirmation set.
