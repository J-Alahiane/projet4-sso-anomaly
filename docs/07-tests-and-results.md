# 7. Tests and results

[Back to the README](../README.md)

Executed in Google Colab on 4 December 2026, seed 1. T1 to T8 date from the normal-sessions step. These tests check the
**data part** (generator, profiles, split). Detection results are in [Evaluation](06-evaluation.md), in
[Results on the lab logs](phase2/04-results.md) and in the [final report](../report/rapport.pdf).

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

## Session profiles (60 runs)

| # | Check | Result |
|---|---|---|
| T13 | Four hand-written sessions give the expected values | Pass |
| T14 | Removing a later session changes no earlier row | Pass |
| T15 | One row per labelled session (3352), no missing value, no label column | Pass |
| T16 | All 402 failed logins attached to a session | Pass |
| T17 | off_shift in the table equals the direct computation | Pass after a fix to the check, see [Troubleshooting](09-troubleshooting.md) |

2967 sessions are usable; 385 belong to the warm-up days.

![Checks on the profile table and first rows](images/09_profile_checks.jpg)

Mean `new_resource_ratio` of normal sessions by week: 0.527, 0.166, 0.102, 0.061, 0.056, 0.046,
0.034, 0.033, 0.031 (weeks 1 to 9).

| Feature (average, after warm-up) | normal | new_client | promotion | stolen | stolen careful | insider | mass |
|---|---|---|---|---|---|---|---|
| fail_ratio | 0.04 | 0.04 | 0.00 | 0.39 | 0.00 | 0.08 | 0.05 |
| n_apps | 1.68 | 1.38 | 1.75 | 2.00 | 1.67 | 1.33 | 2.00 |
| n_resources | 7.09 | 7.77 | 8.90 | 9.00 | 6.83 | 7.96 | 35.83 |
| n_requests | 9.04 | 9.45 | 9.95 | 12.56 | 10.17 | 8.50 | 65.75 |
| deny_ratio | 0.02 | 0.01 | 0.00 | 0.49 | 0.00 | 0.41 | 0.00 |
| new_resource_ratio | 0.07 | 0.24 | 0.35 | 0.49 | 0.00 | 0.44 | 0.05 |
| duration_s | 587.60 | 581.69 | 658.45 | 754.61 | 595.17 | 567.42 | 353.00 |
| off_shift | 0.03 | 0.04 | 0.05 | 0.44 | 0.33 | 0.08 | 0.04 |
| idp_duration_s | 459.48 | 410.40 | 496.30 | 531.44 | 411.83 | 401.71 | 343.75 |

n_logins is 1.00 everywhere. These averages describe our own generator; they are not detection results.

![History cold start and average features per scenario](images/10_cold_start_and_features.jpg)

Notebook: [`01_data_profiles.ipynb`](../notebooks/01_data_profiles.ipynb).

## Split and scaling

| # | Check | Result |
|---|---|---|
| T18 | On invented days: every day in exactly one set | Pass |
| T19 | Train drops unusual and unlabeled sessions | Pass |
| T20 | Changing the test days changes neither train nor validation values | Pass |
| T21 | Scaled train columns have mean 0 and spread 1; off_shift unchanged | Pass |
| T22 | Real data: 385 / 1610 / 678 / 679 sessions, no unusual session in train, saved scaler matches | Pass |

![Set sizes and shapes](images/11_split_sizes.jpg)

Average scaled value per scenario on **validation** (the test set was not looked at):

![Validation values per scenario](images/12_validation_by_scenario.jpg)

`n_logins` is 0 everywhere after scaling because it is constant.

Notebook: [`01_data_split.ipynb`](../notebooks/01_data_split.ipynb).
