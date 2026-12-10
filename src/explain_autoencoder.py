
import os

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

import keras
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from pathlib import Path
from split import load_splits

# Output directory
output = Path("results/autoencoder")

# Load validation data
data = load_splits("enriched")

X_val = np.asarray(
    data["X_val"], dtype=np.float32
)

features = data["columns"]

metadata = data["meta_val"].copy()

# Load the initial trained model
model = keras.models.load_model(
    output / "initial_model.keras",
    compile=False
)

# Reconstruct validation sessions
X_hat = model.predict(X_val, verbose=0)

# Compute squared error per feature
errors = np.square(X_val - X_hat)

# Global anomaly score
scores = errors.mean(axis=1)

metadata["anomaly_score"] = scores

# Threshold based on legitimate validation sessions
legit = metadata["label"].isin(
    ["normal", "legit_novelty"]
)

threshold = np.quantile(
    scores[legit.to_numpy()], 0.95
)

metadata["alert"] = scores >= threshold

# Select the five highest-scoring alerts
top5 = metadata.loc[
    metadata["alert"]
].nlargest(5, "anomaly_score")

records = []

plt.style.use("seaborn-v0_8-whitegrid")

print("\n=== TOP 5 AUTOENCODER ALERTS ===")
print(f"Validation threshold: {threshold:.6f}")

for rank, (idx, row) in enumerate(
    top5.iterrows(), start=1
):

    feature_error = errors[idx]

    order = np.argsort(feature_error)

    top_features = np.argsort(
        feature_error
    )[::-1][:3]

    print(f"\n--- Alert {rank} ---")
    print("Session:", row["session_key"])
    print("Label:", row["label"])
    print("Scenario:", row["scenario"])
    print("MSE:", round(scores[idx], 6))

    for j in top_features:

        print(
            f"  {features[j]}: "
            f"{feature_error[j]:.6f}"
        )

    record = row.to_dict()
    record["rank"] = rank

    record["main_contributors"] = ", ".join(
        features[j] for j in top_features
    )

    for j, feature in enumerate(features):
        record[f"error_{feature}"] = (
            feature_error[j]
        )

    records.append(record)

    # Individual alert explanation
    fig, ax = plt.subplots(figsize=(10, 6))

    bar_colors = [
        "#D64545" if j in top_features
        else "#5789C4"
        for j in order
    ]

    ax.barh(
        [features[j] for j in order],
        feature_error[order],
        color=bar_colors
    )

    ax.set_xlabel("Squared Reconstruction Error")

    ax.set_title(
        f"Alert {rank} - Feature Contributions\n"
        f"Scenario: {row['scenario']} | "
        f"MSE: {scores[idx]:.4f}"
    )

    fig.tight_layout()

    fig.savefig(
        output / f"alert_{rank}_explanation.png",
        dpi=300
    )

    plt.close(fig)


# Combined heatmap
if len(top5) > 0:

    selected = errors[top5.index.to_numpy()]

    fig, ax = plt.subplots(figsize=(12, 5))

    heatmap = ax.imshow(
        selected,
        aspect="auto",
        cmap="YlOrRd"
    )

    ax.set_xticks(
        range(len(features)),
        features,
        rotation=40,
        ha="right"
    )

    ax.set_yticks(
        range(len(top5)),
        [f"Alert {i+1}" for i in range(len(top5))]
    )

    fig.colorbar(
        heatmap,
        ax=ax,
        label="Squared Reconstruction Error"
    )

    ax.set_title(
        "Top 5 Alerts - Feature Contribution Heatmap"
    )

    fig.tight_layout()

    fig.savefig(
        output / "top5_alerts_heatmap.png",
        dpi=300
    )

    plt.close(fig)

pd.DataFrame(records).to_csv(
    output / "top5_alerts.csv",
    index=False
)

print("\nOK: Alert explanations saved successfully")
