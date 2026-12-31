# Dhruv_tests research index

**31 December 2026 UTC** · [Expected gain from one report](research/reports/2026-12-31/gain_v5/README.md) · [Model and reproduction guide](experiments/sharing_v5/README.md) · [Earlier studies](Dhruv_tests_v2.md)

We finished the 256-task bank. The [previous 64 tasks](research/plans/2026-12-30/RESERVED_v4.json) tested novelty. The [remaining 192](research/plans/2026-12-31/RESERVED_v5.json) supplied 96 calibration tasks and 96 independent test tasks. No unused seeds remain. Keep all outputs and use a new bank for any fresh confirmation.

## Finding

A ridge model forecast the gain from delivering each report. It sent 192 of 384 offers and lowered held-out error by 1.85% versus silence. The primary comparison with exact duplicate suppression was inconclusive. A simpler rule that checks for duplicate evidence and requires a replicated signal sent 155 offers and had the lowest observed error. The data do not establish which of those two selective policies is better.

Use the learned estimate for studying the value of evidence. Keep the simpler rule as a benchmark. For the standardized input described in the [guide](experiments/sharing_v5/README.md), both decisions are available locally without model calls.

```python
import json
from experiments.sharing_v5.router import FIT, route

case = json.loads((FIT / "example.json").read_text())
model = json.loads((FIT / "model.json").read_text())
result = route(case, model)
print(result["expected_gain"], result["send"], result["policies"]["filtered"])
```

## Handoff

| Record | Use |
| --- | --- |
| [Design](research/plans/2026-12-31/GAIN_PLAN_v5.md) | Inspect the split, hypotheses, controls, stopping rules and costs |
| [Frozen decision record](research/reports/2026-12-31/gain_v5/fit/seal.json) | Check all 384 predictions were fixed before the held-out receivers started |
| [Measurements](research/reports/2026-12-31/gain_v5/analysis/test_offers.csv) | Trace each offer to its two outcomes and seven policy actions |
| [Results](research/reports/2026-12-31/gain_v5/analysis/test_summary.json) | Inspect task-level uncertainty, receiver settings and cost sensitivity |
| [Execution record](research/reports/2026-12-31/gain_v5/run_record.json) | Check time order, versions, duplicate audit and included usage |

All 1,728 jobs have unique IDs and one completed turn each. One invalid calibration program retained its starting predictor. All 480 test programs were valid. Public verification reconstructs prompts, validation choices, model coefficients and statistics. The separate local audit verified original predictions in `runs/dhruv_v5/gain-20261231-v5/`. That archive stays local. No extra spend was observed.

The remaining question for the paper is whether novelty and replication predict value beyond this generator. On a new bank, compare an exact repeat, the same claim remeasured on independent samples and a distinct finding. Randomize which evidence is already known, cross settings within task and include a different domain. Freeze a replication-aware baseline and evaluate any revised routing model on fresh tasks.

[Research guide](agent.md) · [Original proposal](research/proposals/2026-12-03/PROPOSAL.md) · [Literature review](LITERATURE_REVIEW.md)
