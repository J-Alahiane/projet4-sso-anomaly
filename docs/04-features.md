# 4. Session features

[Back to the README](../README.md)

Each session becomes one row. The names and their order are fixed in
[`src/features.py`](../src/features.py).
[`src/profiles.py`](../src/profiles.py) computes the table `data/processed/profiles.csv`.

| Feature | Rule | Source |
|---|---|---|
| n_logins | Number of LOGIN events | IdP |
| fail_ratio | Failed logins / (failed + successful) | IdP |
| n_apps | Distinct applications used | Applications |
| n_resources | Distinct resources visited | Applications |
| n_requests | Number of requests | Applications |
| deny_ratio | Share of requests refused (401 or 403) | Applications |
| new_resource_ratio | Share of resources this user never used in earlier sessions | Applications |
| duration_s | Last event minus first event | Both |
| off_shift | Login more than 15 minutes outside the planned shift | IdP and schedule |

The first eight come from the course guide. `off_shift` is our addition, because the eight ignore the
time of day.

The **baseline** uses login information only: n_logins, fail_ratio and idp_duration_s (duration seen
by the identity provider). The **enriched** set is the nine features above.

## Rules used by profiles.py

| Point | Rule (our choice) |
|---|---|
| Failed logins | A failed login has no session key. It belongs to the same user's next successful login, if that is at most 15 minutes later |
| Never used before | A resource the user had not **successfully** opened before the session started. Later sessions are never used |
| Warm-up | Sessions of days 1 to 7 are flagged `warmup`: they build the history and are left out of the split |
| Duration | `duration_s` ends at the last identity or application event; `idp_duration_s` at the last identity event, so it is 0 without a logout |

Each row also has run_id, session_key, user, start, warmup and idp_duration_s. The user column is
never a model input.

## off_shift in practice

| Login at 3 a.m. | off_shift |
|---|---|
| Accountant | 1 |
| SOC analyst on night shift | 0 |
| SOC analyst on day shift that week | 1 |

An intruder who connects during the victim's own shift is **not** revealed by this feature.

![off_shift checks and share of normal sessions](images/06_off_shift.jpg)
