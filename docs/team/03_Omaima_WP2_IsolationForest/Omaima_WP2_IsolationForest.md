# Omaima — WP2: Isolation Forest (baseline and enriched)

## Your role

Build the reference detector and run it twice: on login features only (baseline) and on all 9 features (enriched). The difference between these two runs measures what application logs add, which is the project's central result.

## Deliverables

- src/detectors/iforest.py with the class IForestDetector
- notebooks/02_iforest.ipynb: sanity checks, tuning on validation, seed stability
- A report section explaining how Isolation Forest works

## How Isolation Forest works

**Intuition.** Pick a random feature, pick a random value between its minimum and maximum, and cut the data in two. Repeat inside each part until each point is alone. A point far from the others is separated after very few cuts. A point in a dense group needs many.

```
 all sessions
   |-- deny_ratio > 0.61 ?  yes --> 1 session   (isolated after 1 cut: suspicious)
   |                        no  --> 255 sessions
   |                                  |-- n_requests > 14 ? ...
   |                                       ... many more cuts for ordinary sessions
```

**Forest.** Each tree uses a random sample of the data (max_samples) and there are many trees (n_estimators). The **path length** h(x) is the number of cuts needed to reach point x. The forest averages it over all trees.

**Score.**

```
 s(x, n) = 2 ^ ( - E[h(x)] / c(n) )
 c(n) = 2 H(n-1) - 2 (n-1) / n        H(i) is about ln(i) + 0.5772
```

E[h(x)] is the average path length and c(n) the typical path length for a sample of n points, used to normalize.

**Worked example** with n = 256, so c(n) is about 10.24:

| Average path length | Score | Reading |
|---|---|---|
| 4 | about 0.76 | Isolated quickly: unusual |
| 10.24 | 0.50 | Average |
| 12 | about 0.44 | Hard to isolate: ordinary |

The score is a ranking, **not** a probability of attack.

## The scikit-learn interface

| Method or parameter | Meaning |
|---|---|
| fit(X) | Builds the random trees |
| score_samples(X) | Lower means more abnormal (the opposite sign of the paper's score) |
| decision_function(X) | score_samples minus offset_; negative means outlier |
| contamination | Only moves the offset and predict; the ranking does not change |
| n_estimators | Number of trees; more is steadier and slower |
| max_samples | Points per tree |
| max_features | Share of features given to each tree |
| random_state | Seed |

Our wrapper returns **minus score_samples**, so that higher always means more anomalous. No threshold is set inside the class.

## Work steps

1. **Wrapper** following the Detector interface (fit, score).
2. **Sanity checks:** fit on a Gaussian cloud and check that a far point scores clearly higher; one score per row; same seed gives identical scores.
3. **Two runs:** call load_splits for the login features, then for the enriched ones.
4. **Tuning on validation only**, with the same grid and budget for both: n_estimators in 100, 200, 500; max_samples in 64, 128, 256, auto; max_features in 0.5, 1.0.
5. **Stability:** 5 seeds, mean ± standard deviation.
6. **Explaining alerts:** the model gives no reason, so show the scaled values of the top alerts; an absolute z above 2 stands out.

## Common pitfalls

- Forgetting the minus sign, which reverses every plot.
- Setting contamination to the true attack rate, which uses label information.
- Choosing settings by looking at test results.

## Definition of done

- Sanity checks pass and stay in the notebook.
- IForestDetector follows the interface exactly.
- Baseline and enriched both run through Amin's evaluation code.
- Chosen settings and seed results are saved and documented.

## Questions you may be asked

| Question | Short answer |
|---|---|
| Why does a short path mean anomaly? | Rare, distant points are separated by few random cuts |
| Does it need labels? | No, it is unsupervised |
| Strengths and limits? | Fast, little tuning; no built-in explanation and weak on subtle combined anomalies |
