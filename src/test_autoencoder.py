
import os

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

import keras
import numpy as np
import pandas as pd

from pathlib import Path
from split import load_splits
from detectors.autoencoder import (
    AutoencoderDetector,
    build_autoencoder
)

output = Path("results/autoencoder")

data = load_splits("enriched")
X_val = data["X_val"]

detector = AutoencoderDetector()

detector.model = keras.models.load_model(
    output / "initial_model.keras",
    compile=False
)

print("=== AUTOENCODER FUNCTIONAL TESTS ===")

# Test 1: Architecture

assert detector.model.count_params() == 107

print("[PASS] Model architecture: 107 parameters")

# Test 2: Reconstruction dimensions

X_hat = detector.reconstruct(X_val)

assert X_hat.shape == X_val.shape

print("[PASS] Reconstruction shape:", X_hat.shape)

# Test 3: Anomaly score dimensions

scores = detector.score(X_val)

assert scores.shape == (len(X_val),)

print("[PASS] Anomaly score dimensions:", scores.shape)

# Test 4: Numerical stability

assert np.isfinite(scores).all()
assert (scores >= 0).all()

print("[PASS] All scores are finite and non-negative")

# Test 5: Feature-level reconstruction errors

errors = detector.feature_errors(X_val)

assert errors.shape == X_val.shape

np.testing.assert_allclose(
    scores,
    errors.mean(axis=1),
    rtol=1e-5,
    atol=1e-6
)

print("[PASS] Feature contributions match anomaly scores")

# Test 6: Model persistence

saved = pd.read_csv(
    output / "validation_scores.csv"
)["anomaly_score"].to_numpy()

np.testing.assert_allclose(
    scores,
    saved,
    rtol=1e-4,
    atol=1e-6
)

print("[PASS] Saved model reproduces previous scores")

# Test 7: Dynamic input dimensions

for d in [3, 8, 9]:

    model = build_autoencoder(d)

    assert model.input_shape[-1] == d
    assert model.output_shape[-1] == d

print("[PASS] Dynamic input dimensions")

# Test 8: Behavioral separation

labels = data["meta_val"]["label"].to_numpy()

normal_mean = scores[labels == "normal"].mean()
atypical_mean = scores[labels == "atypical"].mean()

assert atypical_mean > normal_mean

print("[PASS] Atypical sessions have higher mean MSE")

print("\n===================================")
print("SUCCESS: 8/8 functional tests passed")
print("===================================")
