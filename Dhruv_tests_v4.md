# Dhruv_tests research index

**31 December 2026 UTC** · [New classification study](research/reports/2026-12-31/transfer_v6/README.md) · [Run the uncertainty-aware router](experiments/sharing_v6/README.md) · [Previous regression studies](Dhruv_tests_v3.md)

## Latest evidence

The router had the lowest observed Brier loss of eight policies on 168 held-out classification tasks. Its advantage over always sharing was 0.000012, with a one-sided p-value of 0.455. The planned first test failed to reject the null, so the observed 0.002148 advantage over the previous statistical rule remains descriptive. The study supports keeping full sharing as a strong baseline.

When the model withheld a report, the full-sharing receiver had already given that report zero weight in 16 of 17 cases. The learned model reduced message count by 5.06% versus always sharing. No claim of equal accuracy, a benefit from the uncertainty penalty, or generalization to open-ended agent teams follows.

## Reproducible handoff

| Artifact | What to check |
| --- | --- |
| [Protocol](research/plans/2026-12-31/transfer_v6/PROTOCOL_v6.md) | One-sided null, comparison order, grouping and source attribution |
| [Bank](research/plans/2026-12-31/transfer_v6/BANK_v6.json) and [registry](research/plans/2026-12-31/transfer_v6/RESERVED_v6.json) | 120 calibration and 168 test tasks on separate UCI datasets |
| [Decision seal](research/reports/2026-12-31/transfer_v6/fit/seal.json) | Frozen model and test decisions before any test receiver ran |
| [Task-level evaluation](research/reports/2026-12-31/transfer_v6/analysis/test_tasks.csv) | Four measured outcomes and all eight actions per task |
| [Changed cases](research/reports/2026-12-31/transfer_v6/analysis/changed.csv) | Where withholding changed coverage and error |
| [Run record](research/reports/2026-12-31/transfer_v6/run_record.json) | Usage checks, source commits and time order |

All 2,304 assignments completed once. Verification regenerated the bank from four pinned UCI archives, reconstructed receiver scores, independently fitted the point estimate and 512 bootstrap replicas, and checked both tests. The raw archives remain under `runs/dhruv_v6/transfer-20261231-v6/`. No additional spend was observed.

These tasks have all been evaluated. Use a new confirmation set for any model that learns from these results. An informative next study would estimate whether the receiver will act on a report before predicting the effect of that action. Include repeated full-sharing controls to separate sensitivity to evidence from ordinary variation in the receiver's answer.

[Research guide](agent.md) · [Literature review](LITERATURE_REVIEW.md) · [Proposal](research/proposals/2026-12-03/PROPOSAL.md)
