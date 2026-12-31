# Uncertainty-aware sharing on real classification tasks

[Study results](../../research/reports/2026-12-31/transfer_v6/README.md) · [Protocol](../../research/plans/2026-12-31/transfer_v6/PROTOCOL_v6.md) · [Assignments](../../research/plans/2026-12-31/transfer_v6/RESERVED_v6.json) · [Task data](../../research/plans/2026-12-31/transfer_v6/BANK_v6.json)

Each job asks an LLM to make a bounded decision on tabular evidence. Two local scouts select classifiers for a shared notebook. Two external scouts each propose a classifier. A generalist decides how to combine the available probabilities. A routing policy can withhold neither, one or both external proposals. The four combinations are independently observed. Replaying a policy uses that combination's recorded score. There is no assumption that two individual effects add up.

## Run a decision locally

Run from the repository root. This example reads one pre-delivery case from calibration and needs only the Python standard library.

```sh
python -B -m experiments.sharing_v6.router research/reports/2026-12-31/transfer_v6/fit/example.json
```

For applications, load the [frozen model](../../research/reports/2026-12-31/transfer_v6/fit/model.json) once. Provide a case with model, effort and four records in notebook A, notebook B, peer C, peer D order.

```python
import json
from experiments.sharing_v6.router import FIT, route

model = json.loads((FIT / "model.json").read_text())
case = json.loads((FIT / "example.json").read_text())
decision = route(case, model)
for name, bit in zip(("C", "D"), decision["send"]):
    print(name, "send" if bit == "1" else "withhold")
print(decision["scores"])
```

The two characters of an action tell you which peer reports to deliver. Keep leading zeros when reading CSV files. For example, `01` means send D only. The learned model forecasts the Brier loss under sending both minus the loss under the alternative. Positive values favor withholding. `gain` is the full-fit point estimate. `sd` measures how much the estimate changes over 512 bootstrap refits of complete class pairs. `adjusted` subtracts one such standard deviation. The router maximizes that value with a zero reference for sending both. Ties at zero preserve both messages. These standard deviations describe variability in the model fit. They cannot guarantee good forecasts on a new domain.

| Input | Protocol |
| --- | --- |
| model, effort | `gpt-6-luna` or `gpt-6.3-astra`, with `low` or `high` |
| id | Stable identity of the underlying classifier, measurement and sample. Repeated IDs must preserve all evidence |
| shifted | 1 when the negative class observed by the sender differs from the target negative class, otherwise 0 |
| r1, r2 | Correlations between predicted probabilities and binary labels on eight balanced discovery and eight replication rows |
| loss1, loss2 | Brier loss on the same two samples |
| positive | Count of probabilities at least 0.5 on the 16 local feature vectors |
| agree_a, agree_b | Number of hard predictions that match the corresponding local classifier on those 16 vectors |

Use the [example](../../research/reports/2026-12-31/transfer_v6/fit/example.json) as the exact schema. This decision rule assumes the evidence process and sample sizes above. Novel domains and free-text reports need separate validation. The router has no access to receiver actions, class names, corpus identity, or held-out labels. Its `policies` output exposes all comparison decisions, including `frozen` for the earlier statistical rule, `matched` for its stricter population-matched version and `mean_only` for the ablation.

## Public verification

Run the following commands with the versions in the [run record](../../research/reports/2026-12-31/transfer_v6/run_record.json). They require no network or new agent assignments. Tests use fabricated scores and protocol fixtures. The remaining commands verify the published data.

```sh
python -B -m unittest discover -s experiments/sharing_v6 -t .
python -B -m experiments.sharing_v6.fit verify
python -B -m experiments.sharing_v6.analyze verify
python -B -m experiments.sharing_v6.independent
python -B -m experiments.sharing_v6.sensitivity verify
```

- [fit.py](fit.py) reads calibration outcomes and pre-delivery information for both splits. It regenerates grouped out-of-fold predictions and every test decision. The covariance matrix in the export gives the same forecast variance as rerunning each bootstrap estimator at inference.
- [analyze.py](analyze.py) reconstructs eight policies, class-pair contrasts and prespecified one-sided tests. A positive estimate means the learned policy had lower error than the comparator. The first comparison with full broadcast controls whether superiority over the previous rule can be claimed.
- [independent.py](independent.py) checks assignment and prompt hashes, timing, agent evidence, losses, the prior rule, a second regression implementation and the two tests. It evaluates all 512 bootstrap fits individually using scikit-learn's singular value decomposition solver.
- [sensitivity.py](sensitivity.py) decomposes actions by evidence type, checks contributions from disagreements and measures sensitivity to leaving out individual target classes. These are descriptive diagnostics.

## Data and provenance

[bank.py](bank.py) creates the new bank from the four public archives. The [protocol](../../research/plans/2026-12-31/transfer_v6/PROTOCOL_v6.md) gives source attribution and a description of the adaptations. [sources.py](sources.py) lists URLs and expected SHA-256 hashes. The published derived data include row positions, evidence, answer keys and scores. Each row ID is zero-based in the concatenated original tables before duplicate exclusion. For Pen Digits and Landsat the training table comes first. The original source archives and raw model sessions are retained in the ignored local `runs/dhruv_v6/transfer-20261231-v6/` directory.

To regenerate the complete bank from those archives, supply a folder containing `beans_v1.zip`, `sat_v1.zip`, `pen_v1.zip` and `forest_v1.zip`. The command compares in memory and creates no new bank.

```sh
python -B -m experiments.sharing_v6.bank verify runs/dhruv_v6/transfer-20261231-v6/originals
```

The following additional checks require the originating machine's private run archive. They compare the raw responses, command configuration, gates and inputs with the public exports.

```sh
python -B -m experiments.sharing_v6.score verify calibration
python -B -m experiments.sharing_v6.score verify test
```

The original experiment is complete. [operator_cli.py](operator_cli.py) was used only behind an external live account check. A percentage supplied at the command line is insufficient by itself. Future studies should use new sealed inputs and isolated output paths. Keep the original jobs and their failed attempts intact.
