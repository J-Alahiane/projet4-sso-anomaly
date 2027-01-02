# 5. Detectors

[Back to the README](../README.md)

The Isolation Forest code is in [`src/detectors/iforest.py`](../src/detectors/iforest.py), the
autoencoder in [`src/detectors/autoencoder.py`](../src/detectors/autoencoder.py). Both detectors learn what legitimate sessions look like and give
every session a score: higher means more unusual. A score is a ranking, not a probability of attack.

| | Isolation Forest | Autoencoder |
|---|---|---|
| Idea | Unusual points are isolated with few random cuts | A network that compresses normal sessions rebuilds unusual ones badly |
| Score | Based on the average path length in random trees | Mean squared reconstruction error |
| Library | scikit-learn | TensorFlow and Keras |
| Shape | 100 trees in Phase 1, chosen among 100, 200 and 500 | 9-4-3-4-9, chosen on validation (the class default is a latent size of 2) |
| Explaining an alert | Look at the extreme scaled features | Look at the badly rebuilt features |

Results: [README](../README.md#first-results-test-set-mean-of-5-seeds-5-alert-budget) and
[final report](../report/rapport.pdf).

Shared interface: `fit(X_train)` and `score(X)`, one score per row.

Detailed guides: [Isolation Forest](team/03_Omaima_WP2_IsolationForest/Omaima_WP2_IsolationForest.md),
[Autoencoder](team/04_FatimZahra_WP3_Autoencoder/FatimZahra_WP3_Autoencoder.md).

Data: `load_splits("baseline")` or `load_splits("enriched")`, see [Evaluation](06-evaluation.md#data-split).
