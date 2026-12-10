
import os

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path
from detectors.autoencoder import AutoencoderDetector

# Reproducible synthetic data

rng = np.random.default_rng(42)

X_train = rng.normal(size=(500, 9))
X_val = rng.normal(size=(100, 9))

# Independent normal samples

X_normal = rng.normal(size=(100, 9))

# Extreme atypical observation

X_anomaly = np.full((1, 9), 8.0)

# Train a small model

detector = AutoencoderDetector(
    hidden=4,
    latent=2,
    epochs=100,
    batch_size=32,
    patience=10,
    seed=42
)

print("=== GAUSSIAN BLOB TEST ===")
print("Training started...", flush=True)

detector.fit(X_train, X_val)

# Compute reconstruction errors

normal_scores = detector.score(X_normal)
anomaly_score = detector.score(X_anomaly)[0]

normal_mean = normal_scores.mean()
normal_max = normal_scores.max()

print(f"Normal mean MSE: {normal_mean:.6f}")
print(f"Normal max MSE: {normal_max:.6f}")
print(f"Anomaly MSE: {anomaly_score:.6f}")

print(
    f"Anomaly / Normal ratio: "
    f"{anomaly_score / normal_mean:.2f}"
)

assert np.isfinite(normal_scores).all()
assert np.isfinite(anomaly_score)
assert anomaly_score > normal_max

print("[PASS] Extreme anomaly correctly distinguished")

# Save results

output = Path("results/autoencoder")
output.mkdir(parents=True, exist_ok=True)

pd.DataFrame([{
    "normal_mean_mse": normal_mean,
    "normal_max_mse": normal_max,
    "anomaly_mse": anomaly_score,
    "anomaly_normal_ratio": anomaly_score / normal_mean
}]).to_csv(
    output / "gaussian_test_results.csv",
    index=False
)

# Visualization

plt.style.use("seaborn-v0_8-whitegrid")

fig, ax = plt.subplots(figsize=(8, 5))

bars = ax.bar(
    ["Normal mean", "Normal maximum", "Anomaly"],
    [normal_mean, normal_max, anomaly_score],
    color=["#219653", "#E5A123", "#D64545"]
)

ax.bar_label(bars, fmt="%.4f", padding=4)
ax.set_ylabel("Reconstruction Error (MSE)")
ax.set_title("Autoencoder Gaussian Blob Sanity Test")
ax.margins(y=0.15)

fig.tight_layout()

fig.savefig(
    output / "gaussian_blob_test.png",
    dpi=300
)

plt.close(fig)

print("OK: Gaussian sanity test passed")
