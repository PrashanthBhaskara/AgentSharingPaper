# Dhruv_tests research index

**31 December 2026 UTC** · [Two-stage routing study](research/reports/2026-12-31/competition_v7/README.md) · [Model and replay instructions](experiments/sharing_v7/README.md) · [Earlier studies](Dhruv_tests_v4.md)

## What the new test shows

Predicting whether the receiver would adopt a suggestion helped forecast the value of a message. The two-stage router sent 176 of 504 reports on 168 held-out tasks. It used 56.4% fewer peer bytes than always sharing. The receiver's deployed classifier changed on 24 tasks.

| Policy | Mean Brier loss ↓ | Accuracy | Reports | Peer bytes |
| --- | ---: | ---: | ---: | ---: |
| Two-stage router | 0.152214 | 80.86% | 176 | 4,837 |
| Always share | 0.153856 | 80.42% | 504 | 11,088 |
| Previous statistical rule | 0.154863 | 80.15% | 300 | 8,661 |
| Best peer on target probe | 0.151816 | 81.07% | 89 | 3,369 |
| Never share | 0.181480 | 74.52% | 0 | 0 |

The gain over always sharing was +0.001642 with a 95% interval of [−0.002465, +0.005749] and one-sided p = 0.2143. The planned superiority sequence stopped there. The observed gain over the prior statistical rule was +0.002650. Replacing the original all-report decision by a prescheduled repeat for both policies changed the first gain to −0.000412. The experiment establishes a reduction in message traffic. It leaves both superiority and equivalence in task performance unresolved.

## Evidence and handoff

| Artifact | Contents |
| --- | --- |
| [Protocol](research/plans/2026-12-31/competition_v7/PROTOCOL_v7.md) | Class-pair inference, sample size, fixed testing order and source attribution |
| [Task bank](research/plans/2026-12-31/competition_v7/BANK_v7.json) and [reservation](research/plans/2026-12-31/competition_v7/RESERVED_v7.json) | 96 calibration and 168 test tasks on distinct datasets |
| [Estimator](experiments/sharing_v7/router.py) and [fit](research/reports/2026-12-31/competition_v7/fit/model.json) | Probability of switching, gain conditional on the selected peer and expected gain by subset |
| [Test seal](research/reports/2026-12-31/competition_v7/fit/seal.json) and [decisions](research/reports/2026-12-31/competition_v7/fit/decisions.csv) | Commitments published before the first held-out receiver ran |
| [Figure](research/reports/2026-12-31/competition_v7/held_out_v7.png) and [results](research/reports/2026-12-31/competition_v7/analysis/test_summary.json) | Eleven policies, paired inference, model settings, budget splits and repeats |
| [Task scores](research/reports/2026-12-31/competition_v7/analysis/test_tasks.csv) and [decision changes](research/reports/2026-12-31/competition_v7/analysis/changes.csv) | Per-task controls and observed differences |
| [Run record](research/reports/2026-12-31/competition_v7/run_record.json) | 3,336 completed assignments, 70 bounded batches, receipt checks and unchanged credit balance |

The peer channel was limited to 48 or 96 bytes. All policies had access to a common eight-example target probe. The local classifier was committed before messages arrived. These constraints define the scope of the result. All test outcomes are now public. Use fresh cases for future confirmation, keep the probe filter as a benchmark and repeat both policies on matched inputs.

Original downloads, receipts and checkpoints remain at `runs/dhruv_v7/competition-20261231-v7/`. Verified public replay requires no agent calls. There was no observed additional spend.

[Research guide](agent.md) · [Literature review](LITERATURE_REVIEW.md) · [Proposal](research/proposals/2026-12-03/PROPOSAL.md)
