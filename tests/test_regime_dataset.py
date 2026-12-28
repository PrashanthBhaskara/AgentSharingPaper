import numpy as np
import pytest

from dataset.generate_regime import basis, generate, make_task, signal


def test_population_scaling_and_signal():
    terms = make_task([20261223, 0, 0], p=20)
    X = np.random.default_rng(41).standard_normal((100000, 20))
    B = np.column_stack([basis(t, X) for t in terms])
    assert np.all(np.abs(B.mean(axis=0)) < .025)
    assert np.all(np.abs(B.var(axis=0) - 1) < .055)
    assert abs(np.var(signal(terms, X)) - 1) < .04
    assert len({f for t in terms for f in t["features"]}) == 14


def test_generation_reproducibility_and_no_overwrite(tmp_path):
    first = generate(tmp_path / "a", p=20, n_train=20, n_val=10, n_test=30)
    second = generate(tmp_path / "b", p=20, n_train=20, n_val=10, n_test=30)
    for file in first.rglob("*"):
        if file.is_file():
            assert file.read_bytes() == (second / file.relative_to(first)).read_bytes()
    assert not list(first.rglob("public/*answer*"))
    with pytest.raises(FileExistsError):
        generate(tmp_path / "a")
