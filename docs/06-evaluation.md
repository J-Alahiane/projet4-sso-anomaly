# 6. Evaluation protocol

[Back to the README](../README.md)

**Planned, not implemented yet.**

## From score to alert

A security team can review only a limited number of alerts. An **alert budget** (for example 5% of
legitimate validation sessions) fixes the threshold, which is then applied unchanged to the test set.

## Data split

**Built** in [`src/split.py`](../src/split.py). Whole days, in time order.

| Set | Days | Sessions | Normal | Legitimate novelty | Unusual |
|---|---|---|---|---|---|
| Warm-up (not used) | 1 to 7 | 385 | | | |
| Train | 8 to 36 | 1,610 | 1,545 | 65 | 0 |
| Validation | 37 to 48 | 678 | 616 | 26 | 36 |
| Test (used once) | 49 to 60 | 679 | 619 | 24 | 36 |

Long-tailed columns (`n_resources`, `n_requests`, `duration_s`, `idp_duration_s`) go through
log(1 + x). The columns are then standardised with values learned on train only. `off_shift` stays 0 or 1.

```python
from split import load_splits          # with src/ on the Python path, after profiles.py has run

data = load_splits("enriched")         # or "baseline"
data["X_train"], data["X_val"], data["X_test"]   # model inputs
data["X_val_legit"]                    # legitimate validation sessions (autoencoder early stopping)
data["meta_val"], data["meta_test"]    # session_key, run_id, user, scenario, label: evaluation only
```

## Experiments

| Experiment | Question |
|---|---|
| Isolation Forest, login only against enriched | Does application data help |
| Isolation Forest enriched against autoencoder enriched | Does changing the model help |

Metrics: precision, recall, F1 and alerts per 100 legitimate sessions, as mean and standard
deviation over several seeds. Legitimate novelty and unlabeled sessions are reported separately.

Detailed guide: [Evaluation](team/05_Amin_WP4_Evaluation/Amin_WP4_Evaluation.md).
