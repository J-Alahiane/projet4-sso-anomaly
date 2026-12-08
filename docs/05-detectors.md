# 5. Detectors

[Back to the README](../README.md)

The Isolation Forest code is in [`src/detectors/iforest.py`](../src/detectors/iforest.py), with no
saved results yet. The autoencoder is not implemented. Both detectors learn what legitimate sessions look like and give
every session a score: higher means more unusual. A score is a ranking, not a probability of attack.

| | Isolation Forest | Autoencoder |
|---|---|---|
| Idea | Unusual points are isolated with few random cuts | A network that compresses normal sessions rebuilds unusual ones badly |
| Score | Based on the average path length in random trees | Mean squared reconstruction error |
| Library | scikit-learn | TensorFlow and Keras |
| Shape | 100 to 500 trees (to be tuned) | 9-4-2-4-9 |
| Explaining an alert | Look at the extreme scaled features | Look at the badly rebuilt features |

Shared interface: `fit(X_train)` and `score(X)`, one score per row.

Detailed guides: [Isolation Forest](team/03_Omaima_WP2_IsolationForest/Omaima_WP2_IsolationForest.md),
[Autoencoder](team/04_FatimZahra_WP3_Autoencoder/FatimZahra_WP3_Autoencoder.md).

Data: `load_splits("baseline")` or `load_splits("enriched")`, see [Evaluation](06-evaluation.md#data-split).
