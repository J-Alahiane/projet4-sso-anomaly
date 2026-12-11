# 6. Evaluation protocol (WP4)

[Back to the README](../README.md)

Responsible: Mohamed Amine EL-BAKKOURI. Implementation: `src/evaluate.py`.

## Research questions and experimental design

- **Ablation 1:** compare IF login-only (3 login features) with IF enriched (9 features). The added context includes application activity and the `off_shift` schedule flag; this is not an isolated application-only effect. Both IF variants use the same validation grid (or WP2's frozen configurations).
- **Ablation 2:** compare IF enriched with AE enriched on exactly the same nine inputs. A gain is attributable to the model and its training/tuning procedure, not additional features.
- All comparisons use the same sessions, run splits, five model seeds (0–4) and nominal 5% legitimate validation alert budget. The scores are rankings, not attack probabilities.

## Data and leakage prevention

WP1's `load_splits("baseline" / "enriched")` returns a dictionary, not the tuple in the initial guide. Whole days are split chronologically; days 1–7 warm up the resource history, days 8–36 train, 37–48 validate, 49–60 test for the default 60-run dataset. Only legitimate sessions enter training. Preprocessing (log1p, StandardScaler on train, binary off_shift unchanged) is owned by WP1. Evaluation verifies aligned validation/test metadata, disjoint runs, finite matrices and unique session keys. AE early stopping receives `X_val_legit` only. Labels are not detector features. Do not change settings after inspecting test outcomes.

## Threshold and alert budget

For each experiment and seed, after training, compute the empirical 95th percentile of **legitimate validation** scores (`normal` plus `legit_novelty`), not the attack scores. Flag any test score greater than or equal to that threshold. The threshold is never recalibrated on test. This is a *nominal* 5% budget: finite samples and tied scores may yield slightly more alerts; actual validation and test rates are logged. A hard cap would require a different tie policy agreed with the team before test.

## Metrics

Positive class = `atypical`; negative = `normal` or `legit_novelty`. Unlabeled sessions are excluded from confusion matrix and PR, and reported separately. TP/FP/FN/TN are exported. Precision = TP/(TP+FP); recall = TP/(TP+FN); F1 = harmonic mean of precision and recall; false alerts per 100 legitimate = 100 FP/(FP+TN). AP (average precision) summarizes the precision-recall curve. Report legitimate novelty separately to quantify the risk of flagging lawful changes in behavior; scenario metrics distinguish missed attacks by type. A missing class yields N/A for its rate; no accuracy is reported because of imbalance.

Report mean and sample standard deviation across model seeds; this is seed stability, not a confidence interval over independent datasets. Score distributions and PR curves use seed 0 (preselected, not chosen by test performance); comparison bars use all seeds. A random-score control should catch approximately the nominal budget on average; finite test samples can vary.

## Reproduction (repository root)

```bash
python -m pip install -r requirements.txt
python src/synth.py --seed 1 --runs 60
python src/profiles.py
python src/split.py
python -m unittest discover -s tests -p test_evaluate.py
python -m src.evaluate --random
python -m src.evaluate --all
```

The archive does not include `data/`, so the first three scripts generate it. `--all` reads WP2's `results/wp2_iforest/iforest_config.json` when available; otherwise reproduces the notebook's validation-only 24-configuration grid for each feature set (selection: recall, false-alert rate, then complexity tie-breakers). WP3's `results/autoencoder/best_config.json` is loaded (hidden=4, latent=3, batch=16, LR=0.001, up to 500 epochs, patience 20). These are frozen choices before final test scoring. If the dataset changes, confirm or redo tuning on validation; do not reuse a config as if it were validated on new data. The default backend is TensorFlow as in WP3. `--smoke` checks wiring with one seed, 20 trees and 2 AE epochs; never use smoke results as final evidence. `--iforest-only` isolates WP2. Existing metrics files are protected unless `--overwrite` is passed explicitly.

## Outputs

`results/metrics.csv` (per model/seed; includes threshold and actual validation alert rate), `metrics_summary.csv` (mean/SD), `metrics.tex`, `experiment_config.json`, `test_scores.csv`, `scenario_metrics.csv`, `error_analysis.csv` (top 10 FP and lowest-score 10 FN per model/seed, with nine raw features), `score_distributions.png`, `precision_recall.png`, `comparison.png`. The fallback IF validation grid is also saved. Random and smoke outputs go to separate directories. `notebooks/04_evaluation.ipynb` reads the final output without rerunning test.

## Phase 2 and limitations

`--data-root` supports another data directory respecting the existing WP1 schema. `--holdout-app` or `--holdout-scenario` checks that a pre-reserved application/scenario appears only in test runs, including exclusion from warm-up. WP1 must prepare the independent scenario and past-only history before evaluation; the hook rejects invalid splits rather than moving sessions after scaling. The present generator does not provide an independent unseen application. Synthetic data tests implementation; its scenarios define the anomaly patterns, so no conclusion about real SOC detection quality is justified before lab evaluation. The alert budget covers legitimate-session false alerts, not total analyst workload. Real lab deployment requires pseudonymized exports and access control.

## Recorded Phase 1 run (synthetic, seed 1, 60 days)

The supplied WP4 results were generated with Python, scikit-learn and **Keras/JAX (CPU)** because TensorFlow was not installed in the execution environment. The model architecture and frozen WP3 hyperparameters were unchanged. Reproduce with TensorFlow for the team's canonical backend; exact AE values may differ. The test set had 679 sessions: 643 legitimate (619 normal, 24 novelty), 36 atypical, zero unlabeled. All six unit tests passed; random-control recall averaged 4.44% over five seeds.

| Detector | Precision (%) | Recall (%) | F1 (%) | False alerts / 100 legitimate |
|---|---:|---:|---:|---:|
| IF login-only | 22.83 ± 1.75 | 25.00 ± 0.00 | 23.84 ± 0.93 | 4.76 ± 0.45 |
| IF enriched | 50.17 ± 2.64 | 77.22 ± 11.52 | 60.69 ± 5.63 | 4.26 ± 0.30 |
| AE enriched | 52.08 ± 1.51 | 85.00 ± 2.48 | 64.56 ± 1.19 | 4.39 ± 0.32 |

On this synthetic dataset, enriched IF gains 52.22 percentage points of recall over the baseline. AE gains 7.78 points over enriched IF, with lower seed variability but flags 11.67% of legitimate novelty sessions versus 5.83% for enriched IF. Actual validation false-alert rates were about 5.14–5.17 per 100 legitimate (quantile discretization/ties); this is a nominal rather than strict 5% cap. The results support the pipeline's expected behavior, not a claim of real-world superiority. The holdout hook was implemented but no independent Phase 2 dataset was supplied.
