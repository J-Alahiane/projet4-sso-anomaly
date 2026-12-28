# Results on the lab logs

[Back to Phase 2](README.md) · [Back to the project README](../../README.md)

Full replay on 27 December 2026, seed 2, 30 days. All 1,696 sessions were played without a failure. All
16,641 page requests returned the status (200 or 403) that the plan expected. Keycloak saved 2,907
`LOGIN`, 1,331 `LOGOUT` and 245 `LOGIN_ERROR` events.

Three runs of `evaluate.py`, mean of 5 seeds, 5% alert budget, 36 unusual sessions in each test set:

- **Phase 1:** 60 synthetic days, 29 of them for training.
- **Same plan, synthetic:** the 30 days of the lab, but with the logs written by the generator.
- **Lab:** the same 30 days, with the logs of Keycloak and the applications (11 training days).

The second run separates two effects: less data (first to second) and real logs (second to third).

| Detector | Measure | Phase 1 | Same plan, synthetic | Lab |
|---|---|---|---|---|
| IF, login only | Recall | 0.25 | 0.11 | 0.12 |
| | False alerts per 100 legitimate | 4.8 | 4.2 | 9.4 |
| IF, enriched | Recall | 0.77 ± 0.12 | 0.62 ± 0.14 | 0.48 ± 0.13 |
| | False alerts per 100 legitimate | 4.3 | 4.3 | 4.3 |
| Autoencoder, enriched | Recall | 0.88 ± 0.01 | 0.86 ± 0.01 | 0.86 ± 0.03 |
| | False alerts per 100 legitimate | 4.4 | 4.6 | 2.8 ± 1.3 |

Precision and F1 are in [`metrics_summary.csv`](../../results/phase2/metrics_summary.csv). They must not be
compared with Phase 1: unusual sessions are 10% of the lab test set and 5% of the Phase 1 test set, which
raises precision by itself.

![Recall and false alerts on the lab logs](../../results/phase2/comparison.png)

Detected in the lab, five seeds together:

| Story | IF, login only | IF, enriched | Autoencoder |
|---|---|---|---|
| stolen_account | 36% | 78% | 89% |
| curious_insider | 8% | 53% | 87% |
| mass_collection | 0% | 32% | 100% |
| stolen_account_careful (3 sessions) | 0% | 0% | 20% |
| *new_client, legitimate* | 23% | 0% | 0% |
| *promotion, legitimate (4 sessions)* | 0% | 25% | 25% |

What this shows:

1. **Application logs still make the difference.** With login events alone, few unusual sessions are found.
2. **The autoencoder keeps its recall on real logs.** The Isolation Forest loses recall with less data,
   and more on the lab logs. Its spread between seeds is large, so the size of the loss is uncertain.
3. **`n_logins` changes meaning.** Keycloak records one `LOGIN` per application opened, even with single
   sign-on. The generator always wrote one. In the lab the feature is mostly the number of applications.
   This may explain the extra false alerts of the login-only model; it was not tested separately.
4. **The login-only model exceeds its alert budget** on the test days (9.4 instead of 5).

The Isolation Forest settings were chosen again on the validation days of each run. The autoencoder kept
the settings chosen in Phase 1.

## Files

| File | Content |
|---|---|
| [`metrics_summary.csv`](../../results/phase2/metrics_summary.csv) | Mean and spread of every metric |
| [`scenario_metrics.csv`](../../results/phase2/scenario_metrics.csv) | Alerts per story and seed |
| [`same_plan_synthetic/`](../../results/phase2/same_plan_synthetic/) | The same 30 days with generated logs |
| [`results/`](../../results/) | Phase 1 results |
