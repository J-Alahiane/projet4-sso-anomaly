# Amin — WP4: evaluation and comparison framework

## Your role

You turn scores into decisions and numbers, and guarantee that every comparison is fair: same sessions, same alert budget, threshold fixed before the test.

## Deliverables

- src/evaluate.py: threshold selection, metrics, experiment runner, plots
- One command producing results/metrics.csv, the figures and a LaTeX table
- The evaluation-protocol section of the report

## From score to alert

```
 validation scores of LEGITIMATE sessions --> take the 95th percentile (budget 5%) --> threshold
 test scores >= threshold --> alert           (the threshold is not changed afterwards)
```

Legitimate means normal plus legit_novelty.

## Metrics (atypical is the positive class)

| | Alert | No alert |
|---|---|---|
| Atypical | True positive (TP) | False negative (FN) |
| Legitimate | False positive (FP) | True negative (TN) |

| Metric | Formula | Question |
|---|---|---|
| Precision | TP / (TP + FP) | How many alerts are real? |
| Recall | TP / (TP + FN) | How many atypical sessions are caught? |
| F1 | 2·P·R / (P + R) | Balance of both |
| Alerts per 100 legitimate | 100 × FP / number of legitimate | Workload for the analyst |

**Illustration:** TP = 30, FN = 10, FP = 20, 400 legitimate sessions. Precision 0.60, recall 0.75, F1 about 0.67, 5 alerts per 100 legitimate sessions.

**Why not accuracy?** With few attacks, a detector that never alerts already scores very high.

**Why precision-recall curves rather than ROC?** With few attacks, ROC can look excellent while most alerts are false.

Always report separately: atypical, legitimate novelty and unlabeled sessions.

## Experiments

| Name | Model | Features |
|---|---|---|
| IF login only | Isolation Forest | Login features |
| IF enriched | Isolation Forest | 9 features |
| AE enriched | Autoencoder | 9 features |

For each experiment and seed: load the splits, fit on train, score validation, set the threshold, score test, compute metrics, add a row. Report mean ± standard deviation.

- Ablation 1, does application data help: IF login only vs IF enriched.
- Ablation 2, does the model help: IF enriched vs AE enriched.

## Work steps

1. Threshold from the alert budget.
2. Metrics on one split.
3. Experiment runner; test it with a random detector, whose recall should be close to the budget.
4. Figures: score distributions per label with the threshold, precision-recall curves, bar chart of recall and alerts.
5. Phase 2 hooks: hold out one application or navigation variant for test only; export false positives and missed attacks with their feature values.

## Common pitfalls

- Computing or re-tuning the threshold on the test set.
- Counting unlabeled sessions as legitimate.
- Comparing detectors at different budgets.
- Reporting accuracy.

## Definition of done

- The runner works with the random detector, then both real ones.
- One command produces the metrics file, all figures and the table.
- Thresholds are logged per experiment and seed, from validation only.
- Novelty, atypical and unlabeled results appear separately.

## Questions you may be asked

| Question | Short answer |
|---|---|
| Why choose the threshold on validation? | Using the test would make the result optimistic |
| What is an alert budget? | The share of legitimate sessions we accept to flag |
| Why several seeds? | One run may be lucky; the spread shows how stable the result is |
