"""Détecteur Isolation Forest pour les profils de session SSO."""

from sklearn.ensemble import IsolationForest


class IForestDetector:
    def __init__(self, n_estimators=200, max_samples="auto",
                 max_features=1.0, random_state=0):
        self.model = IsolationForest(
            n_estimators=n_estimators,
            max_samples=max_samples,
            max_features=max_features,
            random_state=random_state,
        )

    def fit(self, X_train):
        self.model.fit(X_train)
        return self

    def score(self, X):
        return -self.model.score_samples(X)
