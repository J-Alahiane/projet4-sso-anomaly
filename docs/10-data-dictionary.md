# 10. Data dictionary

[Back to the README](../README.md)

Every file and variable of the pipeline. Defined in [`src/synth.py`](../src/synth.py),
[`src/profiles.py`](../src/profiles.py) and [`src/split.py`](../src/split.py).

Conventions: times are written `YYYY-MM-DD HH:MM:SS`, local time without a time zone. One run is one
day; run 1 is the simulated date 2026-12-07. All files are under `data/`, which is not committed.

## Raw inputs

### raw/idp_events.csv (identity provider)

| Variable | Type | Meaning and values | Edge cases |
|---|---|---|---|
| run_id | integer | Day number, 1 to 60 by default | |
| time | datetime | When the event happened | |
| type | text | `LOGIN`, `LOGIN_ERROR` or `LOGOUT` | About a quarter of sessions have no `LOGOUT` |
| user | text, 16 hex characters | Pseudonym of the user | Read as text, never as a number |
| session_key | text, 16 hex characters | Pseudonym of the login session | Empty for `LOGIN_ERROR` |
| client_id | text | Application the login was made for | In the generator: application of the session's first request |
| error | text | `invalid_user_credentials` on `LOGIN_ERROR` | Empty otherwise |

### raw/app_events.csv (applications)

| Variable | Type | Meaning and values | Edge cases |
|---|---|---|---|
| run_id | integer | Day number | |
| time | datetime | When the request was made | Always after the session's `LOGIN` |
| app | text | `app_hr` or `app_docs` | |
| user | text | User pseudonym, same as in the identity events | |
| session_key | text | Links the request to its login | A request without a `LOGIN` stops `profiles.py` |
| resource | text | Path, for example `/me/payslips` or `/clients/c07/reports/2` | The same path in two applications is two resources |
| action | text | `view` | Only value generated |
| status | integer | `200` allowed, `403` refused | `401` would also count as refused |

### raw/schedule.csv (planned working hours)

| Variable | Type | Meaning and values | Edge cases |
|---|---|---|---|
| run_id | integer | Day number | One row per user and day, even if the user does not connect |
| user | text | User pseudonym | A login without a schedule row stops the computation |
| shift | text | `day`, `evening` or `night` | |
| shift_start | datetime | Start of the planned window | |
| shift_end | datetime | End of the planned window | An evening shift ends on the next date |

### labels/labels.csv (kept apart)

| Variable | Type | Meaning and values | Edge cases |
|---|---|---|---|
| run_id | integer | Day number | |
| session_key | text | The labelled session | A session missing here becomes `unlabeled` in `split.py` |
| scenario | text | `normal`, `new_client`, `promotion`, `stolen_account`, `stolen_account_careful`, `curious_insider`, `mass_collection` | |
| label | text | `normal`, `legit_novelty` or `atypical` | |

## Session profiles: processed/profiles.csv

One row per session, sorted by start time. "IdP" means identity events, "App" application requests.

| Variable | Type | Unit | Source | Rule | Edge cases |
|---|---|---|---|---|---|
| run_id | integer | day | IdP | Day of the `LOGIN` | Identifier, not a model input |
| session_key | text | | IdP | Session pseudonym | Identifier, not a model input |
| user | text | | IdP | User pseudonym | Never a model input |
| start | datetime | | IdP | Time of the first `LOGIN` | |
| warmup | true or false | | IdP | True for days 1 to 7 | Left out of every set |
| n_logins | integer | events | IdP | Number of `LOGIN` events of the session | Always 1 in the synthetic data |
| fail_ratio | number, 0 to 1 | share | IdP | Failed / (failed + n_logins) | A failure has no session key: it goes to the same user's next login if at most 15 minutes later, otherwise it is ignored |
| n_apps | integer | applications | App | Distinct `app` values | 0 if no request |
| n_resources | integer | resources | App | Distinct (app, resource) pairs, refused ones included | 0 if no request |
| n_requests | integer | requests | App | Number of requests | 0 if no request |
| deny_ratio | number, 0 to 1 | share | App | Requests with status 401 or 403 / n_requests | 0 if no request |
| new_resource_ratio | number, 0 to 1 | share | App | Share of the session's resources this user had not opened with status 200 before the session started | Only the past is used. A refused page stays new. 0 if no request |
| duration_s | number | seconds | IdP and App | Last event of the session minus `start` | Failed logins before `start` are not counted |
| off_shift | 0 or 1 | flag | IdP and schedule | 1 if `start` is more than 15 minutes before `shift_start` or after `shift_end` | Our addition to the course features |
| idp_duration_s | number | seconds | IdP | Last identity event of the session minus `start` | 0 without a `LOGOUT`. Used by the baseline only |

## Model inputs

| Feature set | Columns, in order |
|---|---|
| baseline | n_logins, fail_ratio, idp_duration_s |
| enriched | n_logins, fail_ratio, n_apps, n_resources, n_requests, deny_ratio, new_resource_ratio, duration_s, off_shift |

| Step | Columns |
|---|---|
| log(1 + x) | n_resources, n_requests, duration_s, idp_duration_s |
| Standardised with train mean and standard deviation | Every column except off_shift. A constant column (n_logins) becomes 0 |
| Left as 0 or 1 | off_shift |

## Outputs of split.py

| Item | Content |
|---|---|
| processed/splits.json | Lists of run_id for `warmup`, `train`, `val`, `test` |
| processed/scaler.joblib | For `baseline` and `enriched`: the scaled column names and the fitted scaler. Apply log(1 + x) first. Load only a file you produced yourself |
| X_train, X_val, X_test | Arrays, one row per session, columns as above |
| X_val_legit | Validation rows labelled `normal` or `legit_novelty` |
| meta_val, meta_test | session_key, run_id, user, scenario, label, in the same row order as the arrays |
