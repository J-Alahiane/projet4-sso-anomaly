# WP1 progress log — what has been built so far

Author: Jihad (WP1: data, synthetic sessions, features, splits). Last update: 4 December 2026.

## Status at a glance

| Step | State |
|---|---|
| Fictional company: users, roles, access rights, habits | Done, run in Google Colab |
| Normal sessions: IdP events, application events, labels | Done, run in Google Colab |
| Shift schedule and ninth feature off_shift | Done, run in Google Colab |
| Unusual stories (legit_novelty, atypical) | Done, run in Google Colab (see docs/03-sessions.md and docs/07-tests-and-results.md) |
| profiles.py (the other eight features) | Done, run in Google Colab |
| split.py (split by run, scaling) | Done, run in Google Colab |
| Data dictionary and dataset sheet | Done (docs/10-data-dictionary.md, docs/11-dataset-sheet.md) |
| Keycloak lab and the two Flask applications (Phase 2) | Postponed |

## Decisions to confirm with the team

| Decision | Why | Who is affected |
|---|---|---|
| 80 users instead of the guide's example of 8 to 15 | A more realistic company with real departments | Everyone; also 80 Keycloak accounts in Phase 2 |
| Ninth feature off_shift | The eight features of the guide ignore the time of day | Omaima and Fatim Zahra (input size 9), Amin, professor |
| A schedule file is a new raw input | off_shift needs to know the planned hours | Whoever builds the Phase 2 lab |
| Keycloak lab owner | The Phase 1 guide assigns it to nobody | Everyone |

## The company: Atlas Advisory Group (fictional)

All names and data are invented. No real person or company is described.

| Department | Roles (number of users) | Total |
|---|---|---|
| Audit | auditor (15), audit_manager (3) | 18 |
| Tax | tax_consultant (8), tax_manager (2) | 10 |
| Advisory | consultant (15), engagement_manager (3) | 18 |
| Cyber | soc_analyst (7), pentester (6), cyber_manager (3) | 16 |
| HR | hr_officer (5), hr_manager (1) | 6 |
| Finance | accountant (4), finance_manager (1) | 5 |
| IT | helpdesk (2), sysadmin (2) | 4 |
| Leadership | partner (3) | 3 |
| **Total** | | **80** |

There are two applications, app_hr and app_docs, with 191 resources in total.

## Access rights

- **Everyone:** own profile, payslips, leave, timesheets, policies, training, and the templates of their department.
- **Role extras:** for example HR pages for HR, payroll for finance, SOC playbooks for SOC analysts, pentest reports for pentesters.
- **Managers and partners:** team approvals and team reports.
- **Client wall:** audit, tax, advisory, cyber and leadership staff see only their assigned clients, out of 20. Staff have 2 to 4 clients, managers 4 to 6. Each client folder holds 5 workpapers and 3 reports.
- **Salaries:** only the HR manager and the finance manager.
- **Habits:** each user regularly uses 40% to 70% of what they are allowed to open.

## Results of the first Colab run (notebook 01_data)

![Users, rights and habits per role](../../images/01_company_summary.jpg)

| Group | Clients (average) | Allowed resources | Habit size |
|---|---|---|---|
| Client-facing staff | about 3 | 30 to 35 | 17 to 19 |
| Managers and partners | about 5 | 46 to 53 | 23 to 30 |
| HR, finance, IT | none | 8 to 12 | 3 to 8 |

HR, finance and IT users have small habits, so they may produce more false alarms. This has to be checked in the evaluation.

## How a session is simulated

One run is one day, and 60 runs are generated with a fixed seed.

1. Each user gets a planned shift for the day.
2. The user connects with the probability below.
3. The login may be preceded by failed passwords.
4. The user opens about 9 pages, then logs out or closes the browser.

| Assumption (our choice, not from the guide) | Value |
|---|---|
| A user connects on a given day | 70% |
| The session starts with 1 or 2 failed logins | 8% |
| Pages per session | 3 plus a random number, about 9 on average |
| A requested page is a habit | 85% |
| Allowed but outside the habits | 13% |
| Refused (403) | 2% |
| Time between two pages | about 1 minute on average |
| The user logs out (otherwise closes the browser) | 75% |
| A pentester is planned for the evening | 20% |
| A legitimate session outside the planned shift | 3% |

All values are constants at the top of src/synth.py.

## Working hours

| Shift | Login window | Who |
|---|---|---|
| day | 08:00 to 18:00 | Everyone by default |
| evening | 18:00 to 02:00 | SOC analysts in rotation, pentesters sometimes |
| night | 02:00 to 08:00 | SOC analysts in rotation |

SOC analysts change shift every week, so the SOC is covered around the clock.

## The ninth feature: off_shift

off_shift is 1 when the first LOGIN of a session is more than 15 minutes outside the user's planned shift for that run, and 0 otherwise.

| Login at 3 a.m. | off_shift |
|---|---|
| Accountant | 1 |
| SOC analyst on night shift | 0 |
| SOC analyst on day shift that week | 1 |

- 3% of normal sessions are off shift. If the value were always 0 in training, Isolation Forest could never split on it and would ignore the feature.
- Limit: an intruder who connects during the victim's own shift is not revealed by this feature.

## Results of the sessions run (notebook 01_data_sessions)

Seed 1, 60 runs, executed in Google Colab on 4 December 2026. All checks passed.

| Measure | Value |
|---|---|
| Sessions (all labelled normal) | 3328 |
| IdP events | 6241 |
| Application requests | 30178 |
| Requests per session (min, median, max) | 3, 9, 21 |
| Refused requests | 579 (1.92%) |
| Failed logins | 379 |
| Sessions without logout | 794 |
| Off-shift sessions | 93 (2.79%) |

Most requests go to app_docs, because client documents live there.

![Checks and one real session after two failed logins](../../images/03_checks_and_example.jpg)

![Requests per session and per application](../../images/04_statistics.jpg)

![Login hours by group](../../images/05_login_hours.jpg)

![off_shift check](../../images/06_off_shift.jpg)

## A problem met and fixed

The first run stopped on a check requiring at least 94% of office-staff logins between 08:00 and 18:00. The check used only 5 runs, and in that sample 16 of 222 logins (7.2%) were outside. Over 60 runs with 3 different seeds the share was 2.0% to 3.0%, in line with the 3% setting. The check now uses 20 runs. The generator itself was not changed.

## Session profiles (notebook 01_data_profiles)

profiles.py turns the raw files into one row per session. Our choices:

- A failed login belongs to the user's next successful login within 15 minutes (402 of 402 attached).
- A resource is new if the user had not successfully opened it before the session started.
- Days 1 to 7 are warm-up: 385 sessions build the history, 2967 are usable.

n_logins is 1 in every synthetic session. We keep it for the guide's feature list and report that the login-only baseline is therefore weak.

![Checks on the profile table](../../images/09_profile_checks.jpg)

![Cold start by week and average features per scenario](../../images/10_cold_start_and_features.jpg)

## Split and scaling (notebook 01_data_split)

| Set | Days | Sessions |
|---|---|---|
| Warm-up | 1 to 7 | 385 |
| Train (legitimate only) | 8 to 36 | 1610 |
| Validation | 37 to 48 | 678 |
| Test | 49 to 60 | 679 |

log(1 + x) on four long-tailed columns, scaling learned on train only, off_shift left as 0 or 1. The team calls load_splits("baseline") or load_splits("enriched").

![Set sizes and shapes](../../images/11_split_sizes.jpg)

![Validation values per scenario](../../images/12_validation_by_scenario.jpg)

## Files produced

| File | Columns |
|---|---|
| data/raw/idp_events.csv | run_id, time, type, user, session_key, client_id, error |
| data/raw/app_events.csv | run_id, time, app, user, session_key, resource, action, status |
| data/raw/schedule.csv | run_id, user, shift, shift_start, shift_end |
| data/labels/labels.csv | run_id, session_key, scenario, label |
| data/processed/profiles.csv | run_id, session_key, user, start, warmup, the 9 features, idp_duration_s |

Labels are kept apart from the raw data. Labels are normal, legit_novelty or atypical.

## Privacy

Users and sessions are replaced by HMAC-SHA256 tokens. The value written in the code, lab-secret-change-me, is the public test value of the guide. A real secret must be given through the PROJET4_SECRET environment variable and never committed to Git.

## Code

| File | Content |
|---|---|
| src/synth.py | Company, users, schedule, sessions, self-checks |
| src/features.py | The list of 9 features and the off_shift computation, with a test |
| src/split.py | Split by day, scaling, load_splits |
| notebooks/01_data_split.ipynb | Split, executed in Colab |
| src/profiles.py | Raw events to one row per session, with tests |
| notebooks/01_data_profiles.ipynb | Profiles, executed in Colab |
| notebooks/01_data.ipynb | The company, executed |
| notebooks/01_data_sessions.ipynb | Sessions and off_shift, executed in Colab |

To run: open a notebook in Google Colab and choose Run all. The notebooks contain the source code and need no other file. The stories run is in notebooks/01_data_scenarios.ipynb.

## Limits

Synthetic data proves that the pipeline works. It cannot prove detection quality, because our own generator decides what is normal and what is atypical.
