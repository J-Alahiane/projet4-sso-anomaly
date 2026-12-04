# 7. Tests and results

[Back to the README](../README.md)

Executed in Google Colab on 4 December 2026, seed 1. T1 to T8 date from the normal-sessions step. These tests check the **generator**. No detection
result exists yet.

## Checks

| # | Check | Result |
|---|---|---|
| T1 | 80 users, same seed gives the same users | Pass |
| T2 | Habits are allowed resources; salaries and client wall respected | Pass |
| T3 | Same seed gives identical tables | Pass |
| T4 | No label column in the raw files | Pass |
| T5 | Session keys consistent; no request before login; failed logins have no session | Pass |
| T6 | Refused share between 1% and 3%, habit share between 83% and 87% | Pass |
| T7 | SOC analysts work nights; office staff mostly in office hours | Pass after a fix, see [Troubleshooting](09-troubleshooting.md) |
| T8 | off_shift: six hand-written cases, including grace period and midnight | Pass |

| T9 | No unusual session in the training days; planned number of each story per period | Pass |
| T10 | Mass collection: at least 40 requests and no refusal; careful intruder: no refusal | Pass |
| T11 | Refused share of loud intruders and curious insiders in the intended ranges | Pass |
| T12 | Every legitimate-novelty session opens at least one newly granted page | Pass |

## Full dataset with stories (60 runs)

![Sessions per scenario and period](images/07_stories_by_period.jpg)

| Story | Requests | Distinct pages | Refused share | Minutes | Off shift |
|---|---|---|---|---|---|
| normal | 9.01 | 7.07 | 0.02 | 8.00 | 0.03 |
| new_client | 9.45 | 7.77 | 0.01 | 8.14 | 0.04 |
| promotion | 9.95 | 8.90 | 0.00 | 9.18 | 0.05 |
| stolen_account | 12.56 | 9.00 | 0.49 | 10.81 | 0.44 |
| stolen_account_careful | 10.17 | 6.83 | 0.00 | 8.55 | 0.33 |
| curious_insider | 8.50 | 7.96 | 0.41 | 7.79 | 0.08 |
| mass_collection | 65.75 | 35.83 | 0.00 | 4.74 | 0.04 |

Averages per session. The careful intruder is based on only 6 sessions.

![Average behaviour per scenario](images/08_behaviour_by_story.jpg)

Notebook: [`01_data_scenarios.ipynb`](../notebooks/01_data_scenarios.ipynb).

## Earlier run: normal sessions only (60 runs)

| Measure | Value |
|---|---|
| Sessions (all normal) | 3328 |
| Identity provider events | 6241 |
| Application requests | 30178 |
| Requests per session (min, median, max) | 3, 9, 21 |
| Refused requests | 579 (1.92%) |
| Failed logins | 379 |
| Sessions without logout | 794 |
| Off-shift sessions | 93 (2.79%) |

![Requests per session and per application](images/04_statistics.jpg)

Notebook with all outputs: [`01_data_sessions.ipynb`](../notebooks/01_data_sessions.ipynb).
