# regime_v1: a harder regression bank for the transfer experiment

`regime_v1` is a second synthetic bank. It does **not** replace `dataset/main/`. It was built because the original bank saturates after one iteration: in pilot1, every agent reached test U~ ≈ 0.95–1.0 at t=1, so no discovery could have a measurable marginal gain.

- Generator: `dataset/generate_regime.py`
- Frozen candidate: `dataset/regime_v1/regime_v1_000` (seed 20261223, task index 0)
- Tests: `tests/test_regime_dataset.py`
- Answer-key diagnostics: `dataset/diagnose_regime.py`

## 1. The DGP

All inputs are independent standard Gaussians; 14 of 100 features are relevant. There are ten terms. Each basis function has population mean 0 and variance 1, and the terms are mutually uncorrelated, so a term's `share` is exactly its fraction of the signal variance (total signal variance 1).

| Type | Basis (before standardization) | Count | Share each |
|---|---|---|---|
| `lin` | x_a | 2 | 0.075 |
| `tanh` | tanh(s·x_a), s ~ U(1, 2) | 2 | 0.075 |
| `sin_product` | sin(s·x_a·x_b), s ~ U(0.8, 1.4) | 2 | 0.100 |
| `gated_linear` | x_a · 1[x_g > c] | 2 | 0.125 |
| `gated_square` | (x_b² − 1) · 1[x_g ≤ c] | 2 | 0.125 |

- Each gate feature x_g is shared by one `gated_linear` and one `gated_square` term in **opposite** regimes. Their payloads are independent and centered, so the two terms remain uncorrelated.
- Thresholds c ~ U(−0.5, 0.5), so neither regime is rare.
- Noise: σ² = 3/7, oracle R² = 0.7.
- Rows: train 1,500, validation 750, test 10,000. There is no distribution shift.
- Feature identities, signs, scales and thresholds are random. The public task card has the same text as the original bank's and reveals no mechanisms.
- `answer_key.json` stores every term with its `type`, `features`, `feature_names`, `share`, `coef` and the type-specific fields (`scale`, `std`, `threshold`, `above`, `gate_probability`). Use `basis(term, X)` from the generator to evaluate any term exactly.

## 2. Testing the bank

### 2.1 Unit tests

```bash
python -m pytest tests/test_regime_dataset.py -q
```

These check population mean 0 and variance 1 for every basis, total signal variance 1, 14 distinct relevant features, byte-identical regeneration, no answer key in `public/`, and that the generator refuses to overwrite an existing bank.

### 2.2 Regeneration and more tasks

The generator refuses to overwrite a bank, so always write to a fresh directory:

```bash
python dataset/generate_regime.py --out /tmp/regime_check                 # reproduces regime_v1_000 byte for byte
diff -r /tmp/regime_check/regime_v1 dataset/regime_v1 && echo identical
python dataset/generate_regime.py --out /tmp/regime_bank --n_tasks 10     # task 000 is identical; 001..009 are new
```

Task i uses seeds `[seed, i, ·]`, so adding tasks never changes existing ones. Only task 000 is committed. The feature regression must be evaluated on **held-out tasks**, so generate more tasks before running it.

### 2.3 Answer-key diagnostics

```bash
python dataset/diagnose_regime.py dataset/regime_v1/regime_v1_000
```

This prints the oracle-basis U~, the drop in U~ when each term is removed (i.e. what discovering that term is worth), and the strongest raw pairwise-product correlations with y. On macOS, numpy may print spurious `RuntimeWarning`s from Accelerate's matmul; the outputs are finite. Results for `regime_v1_000`:

| Term | ΔU~ if dropped |
|---|---|
| lin(x079), lin(x075) | 0.076, 0.071 |
| tanh(x090), tanh(x098) | 0.073, 0.073 |
| sin_product(x081,x008), sin_product(x012,x057) | 0.103, 0.102 |
| gated_linear(x069,x080), gated_square(x061,x080) | 0.118, 0.126 |
| gated_linear(x048,x083), gated_square(x084,x083) | 0.123, 0.110 |

A linear fit captures 85–89% of each tanh term's variance, so replacing tanh with a linear term costs only about 0.01 U~ per term.

In a raw pairwise-product screen (all 4,950 products, train set), the four true pairs rank #1–#4. That includes both `sin_product` pairs at #1 and #3, plus the gate×payload pairs of two gated terms. The first non-term, x016·x044 (|r| = 0.118), ranks #5 and is a natural decoy.

### 2.4 Fixed baselines

These were computed with the evaluation harness (`harness/evaluate.py`, open PR #1) on the official splits:

| Model | Val MSE | Test MSE | Test U~ |
|---|---:|---:|---:|
| Train mean | 1.4689 | 1.4748 | 0.000 |
| Raw-feature lasso | 1.0059 | 1.0460 | 0.410 |
| Gradient boosting (250 depth-3 trees) | 0.8954 | 0.9090 | 0.541 |
| Oracle-basis OLS | 0.4128 | 0.4361 | 0.993 |

U~ = (MSE_mean − MSE) / (MSE_mean − σ²), computed on test, as in the harness.

### 2.5 Researcher probe (one agent, one seed)

One blind researcher using `.claude/agents/researcher-transform.md` (run with a **Codex** engine, so not directly comparable with pilot1's Claude agents) ran one iteration: 3 explorations and 1 submission.

- Result: val MSE 0.668, test MSE 0.676, **test U~ 0.764**. The gap to oracle is about 0.23, compared with about 0.004 for the best pilot1 agent.
- It found both gates (x080, x083) and modeled all four gated terms. It approximated the tanh terms as linear, and it missed both `sin_product` terms.
- The two sine products account for about 0.205 of the 0.229 gap.

**What this does and does not show:** the bank does not saturate immediately for a transform-lens agent. But almost all remaining headroom sits in two terms that a cheap product screen finds. An interaction-lens agent may well close the gap in one iteration. The next check is a blind interaction-persona run on the same task. If the two agents find complementary pieces, a small matched transfer experiment becomes informative. If either one saturates alone, revise the family (e.g. weaker sine products, a larger scale s so that a product approximation fails, or correlated decoys).

### 2.6 What a good task must show before a full pilot

1. U~ after iteration 1 is well below the oracle for at least most personas.
2. Different personas recover different terms, i.e. complementary partial knowledge.
3. The gain from the remaining terms is clearly above run-to-run noise, measured by the empty forks.
4. This holds on several task seeds, not only `regime_v1_000`.

## 3. Building features for the marginal-gain regression

The target for each (discovery d, recipient s, checkpoint t) is

    tau(d, s) = U~(fork of s given d, iteration t+1) − U~(s's main line, iteration t+1)

Empty forks (forks given no discovery) estimate the noise in tau. The regression is

    tau_hat(d, s) = b0 + sum_k b_k x_k(d, s)

It is fit on some tasks and evaluated on **held-out tasks** with out-of-sample R², RMSE, sign accuracy and rank correlation (Proposal §7.5).

### 3.1 LLM features (the predictors, x1–x5)

These come from the Transfer Evaluator, which sees only the discovery and the recipient's notebook and `model.py`; it never sees outcomes or the answer key. Each feature is in [0, 1]:

| Feature | 0 | 1 |
|---|---|---|
| x1 evidence | bare assertion | large, specific, robustly checked effect |
| x2 novelty | recipient already knows or uses exactly this | nothing like it in the recipient's notes or model |
| x3 applicability | cannot be used in the recipient's current work | plugs directly into the recipient's model |
| x4 complementarity | covers ground the recipient already covered | fills a gap the recipient is clearly missing |
| x5 contradiction | no conflict | directly contradicts a supported recipient finding |

Nothing about these is specific to the bank, so they need no changes for regime_v1.

### 3.2 Oracle features (analysis only; never inputs to the predictor)

These answer-key analogues show whether the LLM features measure what they claim to. The original grader (`pilot/oracle.py`, not yet merged) only knows `lin/sq/prod/thr` and requires an exact feature-set match. **It must not be used on this bank.** For regime_v1, grade at the level of terms, as follows.

A finding has a `form` (`linear | square | interaction | threshold | other_nonlinear | irrelevant | method`) and a feature set F.

**Form credit c(form, t) for a true term t:**

| True term t | 1.0 (correct) | 0.5 (useful approximation) | 0 |
|---|---|---|---|
| `lin(a)` | linear | — | anything else |
| `tanh(a)` | other_nonlinear | linear | anything else |
| `sin_product(a,b)` | interaction, other_nonlinear (both features in F) | — | anything else |
| `gated_linear(a,g)` | threshold with {a, g} ⊆ F | linear on a without g; interaction with {a, g} ⊆ F | anything else |
| `gated_square(b,g)` | threshold with {b, g} ⊆ F | square on b without g; interaction with {b, g} ⊆ F | anything else |

**Grading a finding:**
- `method` → no grade (o_true = NaN).
- `irrelevant` → `correct_negative` (o_true = 1) if F contains no relevant feature, else `false_negative` (o_true = 0).
- Otherwise, let T be the true terms that share at least one feature with F, and S = F \ relevant_features (spurious features). Then

      o_true = sum_{t in T} c(form, t) / (|T| + |S|)

  This handles findings that bundle several terms: o_true is 1 only if every term the finding touches is described correctly and no spurious feature is included. If T is empty, the grade is `spurious` (o_true = 0).

Worked examples from the probe:
- *"x080 modifies the x061² and x069 contributions"* (threshold, {x080, x061, x069}) touches gated_square(x061, x080) and gated_linear(x069, x080). Both are correct, so o_true = 1.
- *"x061 and x084 are quadratic"* (square) touches two gated_square terms, each without its gate: o_true = (0.5 + 0.5) / 2 = 0.5.
- *"x069, x075, x079, x090, x098, x048 are mostly monotone"* (linear) scores 1 + 1 (lin) + 0.5 + 0.5 (tanh) + 0.5 + 0.5 (gated_linear payloads without gates), divided by 6: o_true = 0.67.

**Recipient-relative oracle features:**
- **o_known**: the mean over t ∈ T of the best credit any of the recipient's *supported* findings gets on t. 0 means the recipient has nothing on these terms; 1 means it already describes all of them correctly.
- **o_gap_U**: the part of the recipient's validation residual explained by the touched terms, in U~ units. Let r = y_val − (recipient's validation predictions) and B = the basis columns `basis(t, X_val)` for t ∈ T, centered. Then o_gap_U = ‖P_B r‖² / n_val / (MSE_mean,val − σ²), where P_B is the projection onto B. This is the most the recipient could gain from fully exploiting the discovery. It is 0 if T is empty or the recipient has no model.
- **o_conflict**: 1 if the discovery's form is `irrelevant` while the recipient has a supported non-`irrelevant` finding touching one of the same terms (or the reverse), or if the recipient has *refuted* a finding that gets credit ≥ 0.5 on a term in T. Otherwise 0.

**Per-agent coverage** (for learning curves): count a term as *found* when some supported finding gets credit 1.0 on it. The union-oracle utility of a set of found terms is the test U~ of an OLS fit on train using exactly those basis columns plus an intercept, the same as in `dataset/diagnose_regime.py`.

### 3.3 Recommended change to the researcher instructions (separate PR)

The probe agent, like the pilot1 agents, bundled several mechanisms into single findings. The grading above tolerates that, but features and tau are much easier to interpret with **one mechanism per finding**. Add that requirement to the five researcher files before the next pilot.
