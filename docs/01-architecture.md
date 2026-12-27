# 1. Architecture

[Back to the README](../README.md)

## The question

A user logs in once through single sign-on (SSO) and reaches several applications. The login is
valid. **Is what happens afterwards usual for that user?** Login logs alone cannot answer this, so
the project joins them with application logs.

![Architecture: data sources, raw files, pipeline](diagrams/architecture.png)

## Two phases

| Phase | Data source | Goal | State |
|---|---|---|---|
| 1 | Synthetic generator (`src/synth.py`) | Build and test the whole pipeline | In progress |
| 2 | Keycloak lab with two Flask applications | Run the same code on lab logs | Done, see [the lab page](12-phase2-lab.md) |

Only the input files change between the phases, so their format is fixed now.

## Identity concepts

| Term | Meaning |
|---|---|
| IdP (identity provider) | The server that authenticates users, here Keycloak |
| SSO | One login gives access to several applications |
| OAuth 2.0 | Authorization: what may this application access |
| OpenID Connect | Authentication on top of OAuth: who is this user |
| session_key | Pseudonym of the login session; links IdP events to application logs |

## Raw files

| File | Columns | Origin |
|---|---|---|
| `data/raw/idp_events.csv` | run_id, time, type, user, session_key, client_id, error | Identity provider |
| `data/raw/app_events.csv` | run_id, time, app, user, session_key, resource, action, status | Applications |
| `data/raw/schedule.csv` | run_id, user, shift, shift_start, shift_end | Planned working hours |
| `data/labels/labels.csv` | run_id, session_key, scenario, label | Scenario author, kept apart |

A failed login has no session yet, so its `session_key` is empty.

## Modules

| Module | Role | Owner | State |
|---|---|---|---|
| `src/synth.py` | Synthetic company, sessions and stories | Jihad | Done |
| `src/features.py` | Feature names, `off_shift` | Jihad | Done |
| `src/profiles.py` | Raw events to one row per session | Jihad | Done |
| `src/split.py` | Split by run, scaling | Jihad | Done |
| `src/detectors/iforest.py` | Isolation Forest | Omaima | Code merged, results to come |
| `src/detectors/autoencoder.py` | Autoencoder | Fatim Zahra | To do |
| `src/evaluate.py` | Thresholds, metrics, plots | Amin | To do |

## Rules that protect the results

1. Fit scalers on train only; choose settings on validation only; look at the test once.
2. Split by whole runs (one run is one day).
3. Never give the user identifier to a model as a number.
4. Detectors never see labels and never choose thresholds.
5. Unlabeled is not the same as legitimate.

## Privacy

Users and sessions are replaced by HMAC-SHA256 pseudonyms. The key written in the code is the public
test value of the course guide. A real key is read from the `PROJET4_SECRET` environment variable
and is never committed.
