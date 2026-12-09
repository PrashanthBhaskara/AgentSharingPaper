import numpy as np


class Model:
    """Baseline: predict the train mean (U~ should be ~0)."""

    def fit(self, X, y):
        self.mu = float(np.mean(y))

    def predict(self, X):
        return np.full(len(X), self.mu)
