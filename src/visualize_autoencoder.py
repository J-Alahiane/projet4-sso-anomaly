
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score
)

output = Path("results/autoencoder")

history = pd.read_csv(
    output / "training_history.csv"
)

results = pd.read_csv(
    output / "validation_scores.csv"
)

plt.style.use("seaborn-v0_8-whitegrid")

colors = {
    "normal": "#219653",
    "legit_novelty": "#E5A123",
    "atypical": "#D64545"
}

categories = [
    "normal",
    "legit_novelty",
    "atypical"
]

# 1. Training and validation loss

fig, ax = plt.subplots(figsize=(10, 5))

epochs = np.arange(1, len(history) + 1)

ax.plot(
    epochs, history["loss"],
    label="Training Loss", color="#2563EB"
)

ax.plot(
    epochs, history["val_loss"],
    label="Validation Loss", color="#E67E22"
)

best_epoch = history["val_loss"].idxmin() + 1

ax.axvline(
    best_epoch, linestyle="--",
    color="gray", label="Best epoch"
)

ax.set_title("Autoencoder Learning Curves")
ax.set_xlabel("Epoch")
ax.set_ylabel("Mean Squared Error")
ax.legend()

fig.tight_layout()
fig.savefig(output / "loss_curves.png", dpi=300)
plt.close(fig)


# 2. Reconstruction error by category

fig, ax = plt.subplots(figsize=(9, 5))

means = [
    results.loc[
        results["label"] == label,
        "anomaly_score"
    ].mean()
    for label in categories
]

bars = ax.bar(
    ["Normal", "Legitimate novelty", "Atypical"],
    means,
    color=[colors[c] for c in categories]
)

ax.bar_label(bars, fmt="%.4f", padding=4)

ax.set_title("Mean Reconstruction Error by Session Type")
ax.set_ylabel("Mean Squared Error")
ax.margins(y=0.15)

fig.tight_layout()
fig.savefig(
    output / "mean_reconstruction_error.png",
    dpi=300
)
plt.close(fig)


# 3. Reconstruction error boxplot

fig, ax = plt.subplots(figsize=(9, 5))

groups = [
    results.loc[
        results["label"] == label,
        "anomaly_score"
    ].to_numpy()
    for label in categories
]

plot = ax.boxplot(
    groups,
    patch_artist=True
)

ax.set_xticks(
    [1, 2, 3],
    ["Normal", "Legitimate novelty", "Atypical"]
)

for patch, label in zip(plot["boxes"], categories):
    patch.set_facecolor(colors[label])
    patch.set_alpha(0.7)

ax.set_title("Reconstruction Error Distribution")
ax.set_ylabel("Anomaly Score (MSE)")

fig.tight_layout()
fig.savefig(output / "error_boxplot.png", dpi=300)
plt.close(fig)


# 4. Preliminary validation threshold
# Alert budget: 5% of legitimate validation sessions

legit = results["label"].isin(
    ["normal", "legit_novelty"]
)

threshold = np.quantile(
    results.loc[legit, "anomaly_score"],
    0.95
)

results["alert"] = (
    results["anomaly_score"] >= threshold
)

fig, ax = plt.subplots(figsize=(10, 5))

for label in categories:
    scores = results.loc[
        results["label"] == label,
        "anomaly_score"
    ]

    ax.hist(
        scores, bins=30, alpha=0.6,
        label=label, color=colors[label]
    )

ax.axvline(
    threshold,
    color="black", linestyle="--",
    label=f"Threshold = {threshold:.4f}"
)

ax.set_title("Validation Anomaly Score Distribution")
ax.set_xlabel("Reconstruction Error (MSE)")
ax.set_ylabel("Number of Sessions")
ax.legend()

fig.tight_layout()
fig.savefig(output / "anomaly_distribution.png", dpi=300)
plt.close(fig)


# Preliminary validation metrics

known = results["label"].isin(categories)

y_true = (
    results.loc[known, "label"] == "atypical"
).astype(int)

y_pred = results.loc[known, "alert"].astype(int)

metrics = {
    "threshold": threshold,
    "precision": precision_score(
        y_true, y_pred, zero_division=0
    ),
    "recall": recall_score(
        y_true, y_pred, zero_division=0
    ),
    "f1_score": f1_score(
        y_true, y_pred, zero_division=0
    ),
    "false_alert_rate": results.loc[
        legit, "alert"
    ].mean(),
    "legit_novelty_alert_rate": results.loc[
        results["label"] == "legit_novelty",
        "alert"
    ].mean()
}

pd.DataFrame([metrics]).to_csv(
    output / "initial_validation_metrics.csv",
    index=False
)

print("\n=== INITIAL VALIDATION METRICS ===")

for name, value in metrics.items():
    print(f"{name}: {value:.4f}")

print("\nOK: All four figures saved successfully")
