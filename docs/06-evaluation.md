# 6. Evaluation protocol

[Back to the README](../README.md)

**Planned, not implemented yet.**

## From score to alert

A security team can review only a limited number of alerts. An **alert budget** (for example 5% of
legitimate validation sessions) fixes the threshold, which is then applied unchanged to the test set.

## Data split

| Set | Share of runs (example) | Content |
|---|---|---|
| Train | 60% | Legitimate activity only, when possible |
| Validation | 20% | Legitimate and atypical |
| Test | 20% | Legitimate and atypical, used once |

## Experiments

| Experiment | Question |
|---|---|
| Isolation Forest, login only against enriched | Does application data help |
| Isolation Forest enriched against autoencoder enriched | Does changing the model help |

Metrics: precision, recall, F1 and alerts per 100 legitimate sessions, as mean and standard
deviation over several seeds. Legitimate novelty and unlabeled sessions are reported separately.

Detailed guide: [Evaluation](team/05_Amin_WP4_Evaluation/Amin_WP4_Evaluation.md).
