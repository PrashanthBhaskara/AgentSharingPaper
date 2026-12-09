from sklearn.linear_model import LassoCV


class Model:
    """Linear model on all raw features with CV-tuned lasso."""

    def fit(self, X, y):
        self.m = LassoCV(cv=5, random_state=0).fit(X, y)

    def predict(self, X):
        return self.m.predict(X)
