import numpy as np


class Detector:
    name = "base"

    def fit(self, X_train: np.ndarray):
        raise NotImplementedError

    def score(self, X: np.ndarray) -> np.ndarray:
        raise NotImplementedError