# Routing three competing reports under a byte limit

[Study results](../../research/reports/2026-12-31/competition_v7/README.md) · [Protocol](../../research/plans/2026-12-31/competition_v7/PROTOCOL_v7.md) · [Assignments](../../research/plans/2026-12-31/competition_v7/RESERVED_v7.json) · [Bank](../../research/plans/2026-12-31/competition_v7/BANK_v7.json)

Each of four scouts recommends a classifier. The first becomes the committed local classifier A. The other three produce reports B, C and D. A fifth agent chooses one visible classifier. The router scores each possible subset of reports before the receiver acts. Each nonempty subset has a recorded receiver decision. Sending nothing leaves A deployed.

## Run the model locally

Use the [published example](../../research/reports/2026-12-31/competition_v7/fit/example.json) as an input template. These commands run from the repository root without any service calls.

```sh
python -B -m experiments.sharing_v7.router research/reports/2026-12-31/competition_v7/fit/example.json
```

```python
from experiments.sharing_v7.router import FIT, route, read
from experiments.sharing_v7.design import payload

case = read(FIT / "example.json")
result = route(case, read(FIT / "model.json"))
action = result["policies"]["two_stage"]
print(action, result["scores"][action])
print(payload(case, action))
```

Keep masks as strings when loading CSV. In B, C, D order, `101` sends B and D. The statistical baseline is `frozen` with its cutoff of one. `retuned` is a separate comparison using the best calibration cutoff. `always` sends `111` under the same budget as the learner. `wide` and `repeat` are diagnostics outside the action set.

## How to read a forecast

For each mask, `p_B`, `p_C` and `p_D` estimate selection of distinct peer records. Missing and duplicate records carry zero probability of a change. Their conditional gain slots are filled with zero and have no interpretation. The remaining probability represents retaining A, including a choice of a known copy. The logit coefficients share a scale across candidates and include competing evidence in the same mask.

The second model estimates the reduction in Brier loss if the receiver adopts a given proposal. It is fitted on actual switches. A proposal can have favorable probe performance and still have little expected effect if adoption is rare. Conversely, a persuasive but weak proposal can have negative expected value. The expected gain relative to A is the sum of the three products of probabilities and conditional gains. To compare a mask with always sharing, subtract the expected gain of `111`. The primary policy maximizes the point estimate over all eight masks. `000` always has zero value. The `uncertain` sensitivity subtracts the bootstrap standard deviation of the paired difference versus `111`. This reflects variation across training samples.

### Inputs

The packet builder and all policies use the same upstream summaries. Every case has exactly four records. At most one peer record can exactly match A. The three peers cannot copy one another in this bank. A dedicated labeled target probe is part of the design. No deployment claim follows for settings lacking those labels.

| Field | Meaning |
| --- | --- |
| model, effort, budget | `gpt-6-luna` or `gpt-6.3-astra`, `low` or `high`, 48 or 96 peer bytes |
| kind | T for target, X for shifted negatives or R for a copy of the local record |
| audit, check, fit | Probe, replication and discovery Brier losses times 1,000, rounded |
| r1, r2 | Discovery and replication correlations times 100, rounded |
| raw_r1, raw_r2 | Original six-decimal correlations for upstream reliability scores |
| agree, positive | Counts of agreements with A and votes for the positive class on the probe |
| wins, losses | Counts of smaller and larger squared errors than A on the probe |
| margin | Mean absolute probability difference from A times 1,000, rounded |

The probe, discovery and replication samples each have eight balanced observations. A classifier uses one attribute, a midpoint threshold and smoothed leaf probabilities. Signs and target shift are visible. [design.py](design.py) defines the exact byte encoding and prompt. The cap applies only to the delivered peer lines. The shared instructions and A appear separately. This measures a communication budget and one deployment slot, with no automatic truncation of the model prompt.

## Reproduce the analysis

Use the versions in the [run record](../../research/reports/2026-12-31/competition_v7/run_record.json). These checks read the published artifacts without launching model jobs.

```sh
python -B -m unittest discover -s experiments/sharing_v7 -t .
python -B -m experiments.sharing_v7.fit verify
python -B -m experiments.sharing_v7.analyze verify
python -B -m experiments.sharing_v7.independent
python -B -m experiments.sharing_v7.mechanism verify
```

- [fit.py](fit.py) regenerates the grouped calibration folds, final model, bootstrap draws, retuning grid and frozen predictions. [router.py](router.py) consumes only pre-delivery evidence.
- [analyze.py](analyze.py) reconstructs eleven policy values, paired tests, bootstrap intervals, subgroup descriptions, repeat checks and calibration diagnostics. Positive gains favor the two-stage router.
- [independent.py](independent.py) checks prompts, assignment uniqueness, timing, loss, the previous rule, both statistical tests and a second numerical fit. It shares the feature definitions and uses exact Newton steps for the logit and scikit-learn SVD for the regression.
- [mechanism.py](mechanism.py) verifies which deployments changed, the contribution of each kind of change, and delivered byte counts. [plot.py](plot.py) recreates the published chart using Pillow with an exclusive output path. For example, run `python -B -m experiments.sharing_v7.plot /path/to/new-figure.png` with a new filename.
- [score.py](score.py) audits private CLI receipts against public assignments. That step requires the preserved local run archive. Every result required to refit and score the public model is in the exported tables.

### Reconstruct the bank from source archives

Use the filenames, source URLs and SHA-256 hashes in [sources.py](sources.py). Point the verifier at a directory holding those five files. It verifies the original bytes, filters duplicate vectors, reconstructs every panel, and checks the precommitted registry against the two exported answer keys. ISOLET requires a `gzip` executable that handles Unix compress streams. See the [protocol](../../research/plans/2026-12-31/competition_v7/PROTOCOL_v7.md) for attribution.

```sh
python -B -m experiments.sharing_v7.bank verify /path/to/source-directory
```

The collection operator is separate from public verification. It expects an isolated archive, a current subscription check for each bounded range, the matching bundled CLI, and a complete calibration seal before test calls. Reusing an assignment is refused. The current bank is evaluated. Create a fresh study identifier, disjoint data and a new protocol for a future confirmation.
