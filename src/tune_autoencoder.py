
import os

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

import gc
import json
import argparse
import itertools
import keras
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    average_precision_score
)

from split import load_splits
from detectors.autoencoder import AutoencoderDetector


parser = argparse.ArgumentParser()
parser.add_argument("--full", action="store_true")
args = parser.parse_args()

output = Path("results/autoencoder")
output.mkdir(parents=True, exist_ok=True)

data = load_splits("enriched")

X_train = data["X_train"]
X_val = data["X_val"]
X_val_legit = data["X_val_legit"]

labels = data["meta_val"]["label"].to_numpy()

legit = np.isin(labels, ["normal", "legit_novelty"])
known = np.isin(
    labels, ["normal", "legit_novelty", "atypical"]
)

y_true = (labels[known] == "atypical").astype(int)

seeds = [0, 1, 2, 3, 4]
budget = 0.05

records = []

config_columns = [
    "hidden", "latent",
    "batch_size", "learning_rate"
]


def evaluate_configuration(hidden, latent, batch, lr):

    for seed in seeds:

        # Skip experiments already completed
        if any(
            r["hidden"] == hidden
            and r["latent"] == latent
            and r["batch_size"] == batch
            and r["learning_rate"] == lr
            and r["seed"] == seed
            for r in records
        ):
            continue

        keras.backend.clear_session()

        detector = AutoencoderDetector(
            hidden=hidden,
            latent=latent,
            batch_size=batch,
            learning_rate=lr,
            epochs=500,
            patience=20,
            seed=seed
        )

        detector.fit(X_train, X_val_legit)

        scores = detector.score(X_val)

        # Threshold determined on validation only
        threshold = np.quantile(
            scores[legit], 1 - budget
        )

        alerts = scores >= threshold
        y_pred = alerts[known].astype(int)

        row = {
            "hidden": hidden,
            "latent": latent,
            "batch_size": batch,
            "learning_rate": lr,
            "seed": seed,
            "epochs": len(
                detector.history.history["loss"]
            ),
            "threshold": float(threshold),
            "val_loss": min(
                detector.history.history["val_loss"]
            ),
            "precision": precision_score(
                y_true, y_pred, zero_division=0
            ),
            "recall": recall_score(
                y_true, y_pred, zero_division=0
            ),
            "f1": f1_score(
                y_true, y_pred, zero_division=0
            ),
            "average_precision": average_precision_score(
                y_true, scores[known]
            ),
            "false_alert_rate": alerts[legit].mean(),
            "novelty_alert_rate": alerts[
                labels == "legit_novelty"
            ].mean()
        }

        records.append(row)

        # Progressive saving
        pd.DataFrame(records).to_csv(
            output / "tuning_results.csv",
            index=False
        )

        print(
            f"Run {len(records)} | "
            f"H={hidden} L={latent} "
            f"Batch={batch} LR={lr} Seed={seed} | "
            f"Recall={row['recall']:.4f} "
            f"F1={row['f1']:.4f}",
            flush=True
        )

        del detector
        gc.collect()


def summarize():

    df = pd.DataFrame(records)

    summary = df.groupby(
        config_columns, as_index=False
    ).agg(
        recall_mean=("recall", "mean"),
        recall_std=("recall", "std"),
        precision_mean=("precision", "mean"),
        f1_mean=("f1", "mean"),
        f1_std=("f1", "std"),
        ap_mean=("average_precision", "mean"),
        false_alert_rate=("false_alert_rate", "mean"),
        novelty_alert_rate=("novelty_alert_rate", "mean"),
        val_loss_mean=("val_loss", "mean")
    )

    return summary.sort_values(
        ["recall_mean", "f1_mean", "recall_std"],
        ascending=[False, False, True]
    ).reset_index(drop=True)


# PHASE A: architecture comparison

print("\n=== ARCHITECTURE COMPARISON ===", flush=True)

for hidden, latent in itertools.product(
    [4, 6], [1, 2, 3]
):
    evaluate_configuration(
        hidden, latent, 32, 0.001
    )


# PHASE B: batch size and learning rate

first_best = summarize().iloc[0]

if args.full:
    architectures = list(itertools.product(
        [4, 6], [1, 2, 3]
    ))
else:
    architectures = [(
        int(first_best["hidden"]),
        int(first_best["latent"])
    )]

print("\n=== PARAMETER OPTIMIZATION ===", flush=True)

for hidden, latent in architectures:
    for batch, lr in itertools.product(
        [16, 32], [0.001, 0.0003]
    ):
        evaluate_configuration(
            hidden, latent, batch, lr
        )


# Final validation summary

summary = summarize()

summary.to_csv(
    output / "tuning_summary.csv",
    index=False
)

print("\n=== FINAL COMPARISON ===")
print(summary.round(4).to_string(index=False))

best = summary.iloc[0]

best_config = {
    "hidden": int(best["hidden"]),
    "latent": int(best["latent"]),
    "batch_size": int(best["batch_size"]),
    "learning_rate": float(best["learning_rate"]),
    "epochs": 500,
    "patience": 20,
    "seeds": seeds,
    "alert_budget": budget
}

with open(
    output / "best_config.json", "w"
) as f:
    json.dump(best_config, f, indent=4)

print("\n=== BEST CONFIGURATION ===")
print(json.dumps(best_config, indent=4))

print(
    f"Mean Recall: {best['recall_mean']:.4f}"
    f" +/- {best['recall_std']:.4f}"
)

print(
    f"Mean F1: {best['f1_mean']:.4f}"
    f" +/- {best['f1_std']:.4f}"
)


# Visualization of configurations and stability

plt.style.use("seaborn-v0_8-whitegrid")

names = [
    f"H{int(r.hidden)}-L{int(r.latent)}\n"
    f"B{int(r.batch_size)} LR{r.learning_rate:g}"
    for r in summary.itertuples()
]

fig, ax = plt.subplots(figsize=(
    max(12, 0.85 * len(names)), 6
))

x = np.arange(len(summary))

ax.bar(
    x - 0.18,
    summary["recall_mean"],
    width=0.36,
    yerr=summary["recall_std"],
    capsize=4,
    label="Recall",
    color="#2563EB"
)

ax.bar(
    x + 0.18,
    summary["f1_mean"],
    width=0.36,
    yerr=summary["f1_std"],
    capsize=4,
    label="F1-score",
    color="#219653"
)

ax.set_xticks(x, names, rotation=35, ha="right")
ax.set_ylim(0, 1.15)
ax.set_ylabel("Score")
ax.set_title(
    "Autoencoder Hyperparameter Comparison - 5 Seeds"
)
ax.legend()

fig.tight_layout()

fig.savefig(
    output / "hyperparameter_comparison.png",
    dpi=300
)

plt.close(fig)

print("\nOK: Optimization and stability study completed")
