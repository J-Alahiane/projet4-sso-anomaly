# Jihad — WP1: data, synthetic sessions and features

What has been built so far is described in Jihad_WP1_Progress.md.

## Your role

You own everything before the models. Everyone depends on your output, so deliver a rough but correctly formatted version by **day 3** and improve it afterwards.

## Deliverables

| File | Content |
|---|---|
| src/synth.py | Seeded, reproducible synthetic generator |
| src/features.py | Feature list and off_shift |
| src/profiles.py | Raw events to one row per session |
| src/split.py | Split by run, scaler fitted on train and saved |
| data/processed/ | profiles.csv, splits.json, scaler.joblib |
| Documentation | Data dictionary, dataset sheet, processing diagram |

## What to learn first

| Topic | What to understand |
|---|---|
| OIDC vs OAuth | OIDC says who the user is (ID token, sub, sid); OAuth says what the client may access |
| Keycloak events | LOGIN, LOGIN_ERROR, LOGOUT, CODE_TO_TOKEN, REFRESH_TOKEN; fields time (ms), type, clientId, userId, sessionId, ipAddress, error, details |
| pandas | groupby().agg(), merge, to_datetime, sort_values, nunique |
| Data leakage | Information from validation, test or the future reaching training |
| Pseudonymization | HMAC-SHA256: stable token, needs the secret key to recompute |
| Standardization | z = (value − mean) / std, fitted on train only |

## How the data is created

```
 roles --> users with habits --> runs (simulated days) --> sessions --> events
                                                              |
                                  scenario and label written only to labels.csv
```

1. **Roles:** 17 roles in 8 departments. Each has allowed resources in app_hr and app_docs.
2. **Users:** 80, each with a role and a personal habit, which is the subset of resources usually visited.
3. **Runs:** one run is one day with many sessions. Use np.random.default_rng(seed) so the same seed gives the same files.
4. **Events:** LOGIN (sometimes preceded by LOGIN_ERROR), application requests inside the session, LOGOUT.
5. **Scenarios:** normal, legit_novelty (new but allowed, few refusals), atypical (many new resources, many 403, outside the role, very long or dense).
6. **Size:** a parameter; 60 runs by default, a few thousand sessions.

## How events become features

```
 app_events --group by (run_id, session_key)--> n_requests, n_resources, n_apps, deny_ratio
 idp_events --group by (run_id, session_key)--> n_logins, idp_duration_s
 LOGIN_ERROR (no session id) --attach by user, e.g. 15 min before start--> fail_ratio
 earlier sessions of the same user --> new_resource_ratio
 both sources --> duration_s
 LOGIN time + schedule.csv --> off_shift
```

**new_resource_ratio, the delicate one:** sort each user's sessions by start time and keep a set of resources already seen. For each session, first compare its resources with the set, then add them. Only the past may be used.

Example: the set contains payslips and policies. A session visits payslips, policies, salaries, admin. Two of four are new, so the ratio is 0.50. Afterwards the set has four entries.

## Splits and scaling

1. Assign whole run_id values to train, validation and test (for example 60 / 20 / 20, in time order) and save splits.json.
2. Train contains only legitimate runs when you can produce them; validation and test contain both kinds.
3. Optionally apply log1p to counts, fit StandardScaler on train only, transform all three, save with joblib.
4. Offer one function, load_splits(feature_set), returning a dictionary with X_train, X_val, X_test, X_val_legit, meta_val, meta_test.

## Definition of done

- The same seed produces identical CSV files.
- No label column appears in data/raw/.
- A hand-written test of 2 or 3 sessions gives exactly the expected values.
- A test proves new_resource_ratio never uses later sessions.
- The scaler is fitted on train only and no run is in two splits.
- load_splits() works for both feature sets.

## Questions you may be asked in the demo

| Question | Short answer |
|---|---|
| Why synthetic data? | The lab does not exist yet; it has the same format, so the code can be tested now |
| Can synthetic results prove detection quality? | No. The generator defines "atypical", so models rediscover our own rules |
| Why split by run? | Rows of the same run are related; splitting them leaks information |
| Why not use the user id as a feature? | It is a name, not a quantity; the model would learn identities |
| Why fit the scaler on train only? | Otherwise validation and test statistics influence training |
