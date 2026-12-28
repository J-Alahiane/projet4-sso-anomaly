# 11. Dataset sheet

[Back to the README](../README.md)

## Summary

| Point | Answer |
|---|---|
| Name | Atlas Advisory Group sessions (the firm is invented) |
| Origin | **Synthetic**, from [`src/synth.py`](../src/synth.py), seed 1, 60 days. The logs of the [Keycloak lab](phase2/README.md) are a separate dataset, seed 2, 30 days |
| Authors | ALAHIANE Jihad Mohamed (data), for the group project listed in the [README](../README.md) |
| Purpose | Build and compare unsupervised detectors of unusual access after a valid single sign-on login |
| Real people | None. All users, clients and events are invented |
| Licence | Not chosen yet. Until one is added, no reuse right is granted |
| Distribution | The data files are not committed. Anyone with the code can generate them |

## Processing

![Architecture: data sources, raw files, pipeline](diagrams/architecture.png)

```
synth.py     ->  raw/idp_events.csv, raw/app_events.csv, raw/schedule.csv, labels/labels.csv
profiles.py  ->  processed/profiles.csv          (does not read the labels)
split.py     ->  processed/splits.json, processed/scaler.joblib, load_splits()
```

To reproduce, from the repository folder:

```
pip install -r requirements.txt
python src/synth.py --seed 1
python src/profiles.py
python src/split.py
```

The same seed gives identical tables with the same library versions. Versions are not pinned. The
recorded results were produced in Google Colab.

## Composition

| Item | Number |
|---|---|
| Users / departments / roles | 80 / 8 / 16 |
| Applications / resources | 2 / 191 |
| Days | 60 |
| Identity events | 6,298 |
| of which failed logins | 402 |
| Application requests | 31,692 |
| Sessions | 3,352 |

| Scenario | Label | Days 1 to 36 | Days 37 to 48 | Days 49 to 60 | Total |
|---|---|---|---|---|---|
| normal | normal | 1930 | 616 | 619 | 3165 |
| new_client | legit_novelty | 55 | 25 | 15 | 95 |
| promotion | legit_novelty | 10 | 1 | 9 | 20 |
| stolen_account | atypical | 0 | 9 | 9 | 18 |
| stolen_account_careful | atypical | 0 | 3 | 3 | 6 |
| curious_insider | atypical | 0 | 12 | 12 | 24 |
| mass_collection | atypical | 0 | 12 | 12 | 24 |

| Set | Days | Sessions | Unusual |
|---|---|---|---|
| Warm-up | 1 to 7 | 385 | 0 |
| Train | 8 to 36 | 1,610 | 0 |
| Validation | 37 to 48 | 678 | 36 |
| Test | 49 to 60 | 679 | 36 |

Variables are described in the [data dictionary](10-data-dictionary.md).

## How the data was made

- Each user has a role, allowed resources and a personal habit (40% to 70% of what is allowed).
- Audit, tax, advisory, cyber and leadership staff see only their assigned clients.
- Behaviour follows fixed probabilities that **we chose**; they were not measured anywhere. The full
  list is in [Session simulation](03-sessions.md).

## How labels were produced

Labels are not annotations by an analyst: the generator writes the scenario it decided to simulate.

| Label | Meaning |
|---|---|
| normal | Ordinary use. It includes occasional refusals, mistyped passwords and off-shift logins |
| legit_novelty | One of the first 5 sessions after a user gets a new client or a promotion. Later sessions on the new pages are labelled normal |
| atypical | One of the unusual stories, only in days 37 to 60 |

About 5% of validation and test sessions are unusual. This is far above a realistic rate and was
chosen to give enough examples to measure.

## What is excluded

| Excluded | Why or effect |
|---|---|
| Warm-up sessions (days 1 to 7) | They only build each user's history |
| Unusual and unlabeled sessions in train | Train must be legitimate |
| IP address, device, location | Not simulated, so no detector can use them |
| Token events (`CODE_TO_TOKEN`, `REFRESH_TOKEN`) | Not generated |
| Request content, downloads, writes | Every action is `view` |
| The user identifier as a model input | It would let a model memorise people |

## Known limits

- Synthetic data tests the pipeline. It **cannot prove detection quality**: we defined both what is
  normal and what is unusual.
- n_logins is always 1, so the baseline rests on fail_ratio and idp_duration_s, and idp_duration_s is
  0 without a logout.
- A careful intruder with the right password, using the victim's habit pages during the victim's
  shift, leaves almost no trace. There are only 3 careful sessions in validation and 3 in test.
- new_resource_ratio drifts: histories keep growing, so normal validation sessions average 0.44
  standard deviations below train.
- The history behind new_resource_ratio includes every earlier successful request, also those of
  unusual sessions: pages opened by an intruder later count as already seen by the victim.
- There are no weekends, holidays or seasons: every day follows the same rules.
- Results come from one seed (1). Conclusions should be checked on several seeds.
- HR, finance and IT users have very small habits and may cause more false alarms (not measured).

## Privacy

Users and sessions are HMAC-SHA256 pseudonyms. The key in the code is the **public** test value of the
course guide, so these pseudonyms protect nothing; this is acceptable only because the data is
invented. Real logs need a private key in `PROJET4_SECRET`, never committed. A real schedule file and
real access logs are personal data.

## Appropriate use

Suitable for learning, for building the pipeline and for comparing detectors on the same simulated
conditions. Not suitable for claiming performance on a real organisation or for judging real people.

## Differences from the course guide

| Guide | Here |
|---|---|
| 2 to 3 roles, 8 to 15 users | 16 roles, 80 users |
| Eight features | Nine, with off_shift |
| Three raw CSV files | Four, with schedule.csv |
| load_splits returns five objects | It returns a dictionary, which also holds X_val_legit |
