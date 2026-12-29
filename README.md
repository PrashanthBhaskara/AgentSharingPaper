# Learning When to Share

Counterfactual knowledge routing for collaborative research agents (see `Proposal.pdf`).

This repo currently contains the **synthetic research-task dataset** for the initial sandbox experiment (Proposal §7). Agents are given a regression problem whose data-generating process (DGP) is hidden; their goal is to discover the structure and minimize held-out error.

## The DGP

$$
y = \sum_{k=1}^{K} c_k \, g_k(x) + \varepsilon, \qquad x_j \overset{iid}{\sim} \mathcal N(0,1), \qquad \varepsilon \sim \mathcal N(0, \sigma^2)
$$

| Term type | $g_k(x)$ (before standardization) |
|---|---|
| `lin`  | $x_i$ |
| `sq`   | $x_i^2$ |
| `prod` | $x_i x_j$ |
| `thr`  | $\mathbb 1[x_i > a]$, with $a \sim U(-0.5, 0.5)$ |

- Each $g_k$ is **standardized** to mean 0 and variance 1.
- **No feature appears in more than one term**, so the terms are uncorrelated. That makes $c_k^2$ exactly term $k$'s share of the signal variance, and keeps "one discovery = one term" easy to grade.
- **Variance shares** $c_k^2$ are drawn from Dirichlet($\alpha$) and resampled until every share is at least `w_min`. Signs are random. Total signal variance is 1.
- **Noise** is set from the target oracle $R^2$: $\sigma^2 = (1 - R^2_{\text{oracle}}) / R^2_{\text{oracle}}$.
- All features not used in any term are **distractors**.

### Default bank (`dataset/main/`, 10 tasks)

| Parameter | Value |
|---|---|
| Features `p` | 100 (12 relevant, 88 distractors) |
| Terms `K` | 10: 5 `lin`, 2 `sq`, 2 `prod`, 1 `thr` |
| Oracle $R^2$ | 0.5 ($\sigma = 1$) |
| Minimum term share `w_min` | 0.03 |
| Dirichlet `alpha` | 2.0 |
| Rows | train 1,000 · val 500 · test 5,000 |

Example (`main_000`, raw form):

```
y = 0.18 - 0.46*x008 - 0.25*x092 - 0.33*x080 + 0.35*x065 + 0.28*x004
         - 0.13*x025^2 + 0.29*x018^2 - 0.24*x029*x058 + 0.29*x047*x002
         - 0.56*1[x076 > -0.268] + eps,     eps ~ N(0, 1)
```

## Layout

```
dataset/
  generate.py
  main/
    main_000/
      public/                 <- the ONLY thing agents may see
        task_card.md
        train.csv             # columns x001..x100, y
        val.csv
      private/                <- scorer / analysis only
        test.csv
        answer_key.json       # terms, coefficients, shares, sigma, equations, seed, generator args
    main_001/ ...
```

**Rule:** agents get read access to `public/` only. `private/` is for scoring and for grading discoveries against the true terms.

## Regenerating / making new banks

Everything is deterministic: task `i` uses seed `(seed, i)`, and regenerating with the same arguments reproduces the files byte for byte.

```bash
pip install numpy scipy
python dataset/generate.py                       # default bank -> dataset/main/

# small bank for debugging pipelines
python dataset/generate.py --name debug --n_tasks 3 --p 10 \
    --n_lin 2 --n_sq 1 --n_prod 0 --n_thr 1 --w_min 0.1

# harder: noisier, fewer rows
python dataset/generate.py --name hard --r2_oracle 0.3 --n_train 500
```

See `python dataset/generate.py --help` for all options.

## Scoring

Use test MSE, normalized so results are comparable across tasks:

$$
\tilde U = \frac{\mathrm{MSE}_{\text{mean}} - \mathrm{MSE}}{\mathrm{MSE}_{\text{mean}} - \sigma^2}
$$

Here $\mathrm{MSE}_{\text{mean}}$ is the test MSE of predicting the mean of train `y`, and $\sigma^2$ is `noise_var` in `answer_key.json`. $\tilde U = 0$ is no better than the mean; $\tilde U = 1$ matches the true function.

## Second bank: `regime_v1` (experimental)

`dataset/main/` saturates after one research iteration (pilot1: test U~ of about 0.95 to 1.0 at t=1). `dataset/generate_regime.py` builds a harder bank with saturating, sine-of-product and gated (regime-switching) terms; the frozen candidate is `dataset/regime_v1/regime_v1_000`. See [`docs/regime_v1.md`](docs/regime_v1.md) for the DGP, how to test the bank, and how to build features for the marginal-gain regression.

## Possible extensions (not implemented)

Correlated proxy features, heavy-tailed noise, test-time covariate shift (extrapolation), non-Gaussian feature marginals, and terms that share features.
