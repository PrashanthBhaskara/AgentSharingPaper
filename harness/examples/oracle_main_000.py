import numpy as np
from sklearn.linear_model import LinearRegression


class Model:
    """OLS on the true basis functions of main_000 (U~ should be close to 1)."""

    def features(self, X):
        return np.column_stack([
            X["x008"], X["x092"], X["x080"], X["x065"], X["x004"],
            X["x025"] ** 2, X["x018"] ** 2,
            X["x029"] * X["x058"], X["x047"] * X["x002"],
            (X["x076"] > -0.268).astype(float),
        ])

    def fit(self, X, y):
        self.m = LinearRegression().fit(self.features(X), y)

    def predict(self, X):
        return self.m.predict(self.features(X))
