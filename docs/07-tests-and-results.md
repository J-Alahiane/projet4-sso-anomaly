# 7. Tests and results

[Back to the README](../README.md)

Executed in Google Colab on 4 December 2026, seed 1. These tests check the **generator**. No detection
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

## Generated data (60 runs)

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
