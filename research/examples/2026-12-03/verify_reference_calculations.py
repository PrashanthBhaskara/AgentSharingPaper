"""Exact reference checks for synthetic examples; no agent/model execution or file writes."""
import json
from fractions import Fraction as F
from math import prod


def gaussian_moment(power):
    return 0 if power % 2 else prod(range(1, power, 2))


def polynomial_risk(reference, predictor):
    residual = dict(reference)
    for powers, coefficient in predictor.items():
        residual[powers] = residual.get(powers, 0) - coefficient
    return sum(
        F(left) * F(right) * prod(gaussian_moment(a + b) for a, b in zip(lp, rp))
        for lp, left in residual.items()
        for rp, right in residual.items()
    )


def check_references():
    zero = (0, 0, 0, 0)
    linear = (1, 0, 0, 0)
    square = (0, 2, 0, 0)
    interaction = (0, 0, 1, 1)
    reference = {linear: F(2), square: F(3), interaction: F(3, 2)}
    models = {
        "constant": {zero: F(3)},
        "affine": {zero: F(3), linear: F(2)},
        "square_only": {square: F(3)},
        "linear_and_square": {linear: F(2), square: F(3)},
        "linear_and_interaction": {zero: F(3), linear: F(2), interaction: F(3, 2)},
        "full": reference,
    }
    expected = [F(97, 4), F(81, 4), F(25, 4), F(9, 4), F(18), F(0)]
    risks = {name: polynomial_risk(reference, model) for name, model in models.items()}
    assert list(risks.values()) == expected
    noise = F(1, 4)
    proxy_source = F(17, 4) - F(4) / F(101, 100)
    proxy_target = F(17, 4) + F(4) / F(101, 100)
    assert proxy_source == F(117, 404)
    assert proxy_target == F(3317, 404)
    correlated_proxy = noise + 4 * (1 - F(95, 100) ** 2)
    assert correlated_proxy == F(16, 25)
    missing_floor = noise + F(1, 2) * 9 * (gaussian_moment(4) - gaussian_moment(2) ** 2)
    missing_excess = F(1, 2) * 3 ** 2
    assert missing_floor == F(37, 4)
    assert missing_floor + missing_excess == F(55, 4)
    ols_dense = noise * (1 + F(24, 32 - 24 - 1))
    ols_sparse = noise * (1 + F(1, 32 - 1 - 1))
    assert ols_dense == F(31, 28) and ols_sparse == F(31, 120)
    threshold_linear = 4 - 12 * F(1, 2) + 9 * F(1, 3) + noise
    assert threshold_linear == F(5, 4)
    heteroskedastic_floor = (1 + 3 * F(1, 3)) / 4
    assert heteroskedastic_floor == F(1, 2)
    xor_additive = sum((F(2 * (a != b)) - 1) ** 2 for a in (0, 1) for b in (0, 1)) / 4 + noise
    assert xor_additive == F(5, 4)
    maximum_continuations = 24 * 2 * 3 * 3
    assert maximum_continuations == 432
    return {
        "status": "passed",
        "scope": "Exact analytic reference calculations, not agent or model results",
        "s02_excess_risks": {name: str(value) for name, value in risks.items()},
        "s05_best_linear_mse": str(threshold_linear),
        "s07_noise_floor": str(heteroskedastic_floor),
        "s08_proxy_only_mse": str(correlated_proxy),
        "s09_ols_dense_mse": str(ols_dense),
        "s09_ols_sparse_mse": str(ols_sparse),
        "s10_source_proxy_mse": str(proxy_source),
        "s10_target_proxy_mse": str(proxy_target),
        "s11_additive_mse": str(xor_additive),
        "s12_observed_information_floor": str(missing_floor),
        "s12_zero_imputation_mse": str(missing_floor + missing_excess),
        "planned_maximum_recipient_continuations": maximum_continuations,
    }


if __name__ == "__main__":
    print(json.dumps(check_references(), indent=2))
