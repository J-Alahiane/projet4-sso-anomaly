# SSO Anomaly Detection: spotting unusual access after a valid login

A login through single sign-on can be perfectly valid and still be followed by behaviour that is not
normal for that user. This project turns identity-provider events and application logs into one
behavioural profile per session, to be scored by an Isolation Forest and an autoencoder. It runs on
**synthetic data** from an invented 80-user consulting firm.

![From login to analyst: log in, collect, profile, detect, decide, review](docs/diagrams/session-pipeline.png)

> **Status, 4 December 2026: work in progress.** The synthetic data (company, normal sessions, work
> schedules, legitimate novelty and unusual stories), the nine session features and the data split are
> built and tested. Both detectors, the evaluation and the Keycloak lab are not built yet. There are
> no detection results.

## How it works

The target design, end to end.

1. **Log in.** A user authenticates once on the identity provider (Keycloak in Phase 2) and opens two
   applications, `app_hr` and `app_docs`.
2. **Collect.** Identity events, application requests and the planned work schedule are stored as CSV
   files with pseudonymized users. Labels are kept apart.
3. **Profile.** Each session becomes one row of nine features, such as failed logins, refused
   requests, never-seen resources and off-shift login.
4. **Detect.** An Isolation Forest (login features only, then all features) and an autoencoder learn
   legitimate behaviour and score every session.
5. **Decide.** An alert budget fixes the threshold on validation data, before the test set is used.
6. **Review.** An analyst looks at the alerts and at the features that stand out.

## Progress

| Part | Owner | State |
|---|---|---|
| Company, access rights, habits | Jihad | Done |
| Normal sessions and shift schedule | Jihad | Done |
| `off_shift` feature | Jihad | Done |
| Legitimate novelty and unusual stories | Jihad | Done |
| Session profiles: the other eight features | Jihad | Done |
| Split and scaling | Jihad | Done |
| Data dictionary and dataset sheet | Jihad | Done |
| Isolation Forest | Omaima | To do |
| Autoencoder | Fatim Zahra | To do |
| Evaluation framework | Amin | To do |
| Phase 2: Keycloak lab and two Flask applications | To assign | To do |

## Results at a glance

Generator output over 60 simulated days, from [Tests and results](docs/07-tests-and-results.md):

| Measure | Value |
|---|---|
| Users / resources | 80 / 191 |
| Sessions | 3,352 |
| of which normal / legitimate novelty / unusual | 3,165 / 115 / 72 |
| Application requests | 31,692 |
| Session profiles usable after the 7 warm-up days | 2,967 |
| Train / validation / test sessions | 1,610 / 678 / 679 |
| Unusual share of validation and of test | about 5% |
| Unusual sessions in the training days | 0 |

![Average behaviour per story](docs/images/08_behaviour_by_story.jpg)
*A careful intruder looks like a normal user in everything except, sometimes, the hour.*

## Architecture

![Architecture: data sources, raw files, pipeline and results](docs/diagrams/architecture.png)

Editable SVG sources are in [`docs/diagrams/`](docs/diagrams/).

<details>
<summary>Text version of the diagram (Mermaid)</summary>

```mermaid
flowchart LR
  G["Phase 1: synth.py"]
  K["Phase 2: Keycloak + app_hr + app_docs (planned)"]
  R["Raw files<br/>idp_events · app_events · schedule"]
  L["labels.csv (kept apart)"]
  P["profiles.py · split.py"]
  I["Isolation Forest (planned)"]
  A["Autoencoder 9-4-2-4-9 (planned)"]
  E["evaluate.py (planned)"]
  G --> R
  K -.-> R
  G --> L
  R --> P
  P -.-> I
  P -.-> A
  I -.-> E
  A -.-> E
  L -.-> E
```

</details>

## Key ideas

- Join identity and application logs: the central question is how much application data adds over
  login data alone.
- A realistic firm: 8 departments, 16 roles, a client wall, personal habits, and SOC shifts that
  cover 24 hours.
- A ninth feature, `off_shift`, judged against each user's own schedule, so night work by the SOC is
  not flagged for its hour.
- Reproducible: the same seed gives identical files, and the checks run inside the notebooks.
- Fair comparison by design: split by whole days, a fixed alert budget, detectors that never see
  labels.

## Technology

| Component | Use | State |
|---|---|---|
| Python, NumPy, pandas | Generator and features | In use |
| matplotlib | Plots | In use |
| Google Colab | Execution | In use |
| scikit-learn | Scaling now; Isolation Forest and metrics later | In use |
| TensorFlow and Keras | Autoencoder | Planned |
| Keycloak, Docker, Flask | Phase 2 lab | Planned |

## Run it

Open a notebook from [`notebooks/`](notebooks/) in Google Colab and choose **Run all**. Each notebook
contains the code it needs. Locally:

```
pip install -r requirements.txt
python src/synth.py
python src/features.py
python src/profiles.py
python src/split.py
```

`synth.py` writes the CSV files to `data/`, and `profiles.py` then writes
`data/processed/profiles.csv`, and `split.py` adds `splits.json` and `scaler.joblib`. The `data/` folder
is not committed.

## Screenshots

![Users, rights and habits per role](docs/images/01_company_summary.jpg)
*The company: average clients, allowed resources and habit size for each role.*

![Login hours by group](docs/images/05_login_hours.jpg)
*Login hours. SOC analysts cover the whole day, pentesters sometimes work evenings, others mostly office hours.*

![Requests per session and per application](docs/images/04_statistics.jpg)
*Requests per session and per application over 60 days (run with normal sessions only).*

## Documentation

| # | Page | What it covers |
|---|---|---|
| 1 | [Architecture](docs/01-architecture.md) | The question, two phases, raw files, modules, rules |
| 2 | [The company](docs/02-company.md) | Departments, roles, access rights, habits |
| 3 | [Session simulation](docs/03-sessions.md) | Assumptions, shifts, an example, scenarios |
| 4 | [Features](docs/04-features.md) | The nine features and `off_shift` |
| 5 | [Detectors](docs/05-detectors.md) | Isolation Forest and autoencoder (planned) |
| 6 | [Evaluation](docs/06-evaluation.md) | Alert budget, split, experiments (planned) |
| 7 | [Tests and results](docs/07-tests-and-results.md) | The checks and the generated data |
| 8 | [Decisions and limits](docs/08-decisions-and-limits.md) | Open decisions and what the project cannot show |
| 9 | [Troubleshooting](docs/09-troubleshooting.md) | Problems met, with fixes |
| 10 | [Data dictionary](docs/10-data-dictionary.md) | Every file and variable, with rules and edge cases |
| 11 | [Dataset sheet](docs/11-dataset-sheet.md) | Origin, composition, labels, exclusions, limits, use |

Other folders: [`src/`](src/) (code), [`notebooks/`](notebooks/) (executed notebooks),
[`docs/team/`](docs/team/) (one detailed work guide per member).

## Authors

ALAHIANE Jihad Mohamed, ALMA Omaima, GAAMOUSSI Fatimazohra and EL-BAKKOURI Mohamed Amine,
engineering students at ENSA Kénitra (Ibn Tofail University), Networks and Telecommunications
Systems. Mini-project on unsupervised learning (Pr. A. Chhaybi), academic year 2026-2027.

Built for education. All users, companies and data are invented.
