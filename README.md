# SSO Anomaly Detection: spotting unusual access after a valid login

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Google Colab](https://img.shields.io/badge/Google%20Colab-F9AB00?logo=googlecolab&logoColor=white)
![TensorFlow](https://img.shields.io/badge/TensorFlow-FF6F00?logo=tensorflow&logoColor=white)
![Keras](https://img.shields.io/badge/Keras-D00000?logo=keras&logoColor=white)
![Keycloak](https://img.shields.io/badge/Keycloak-4D4D4D?logo=keycloak&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)

A login through single sign-on can be perfectly valid and still be followed by behaviour that is not
normal for that user. This project turns identity-provider events and application logs into one
behavioural profile per session, to be scored by an Isolation Forest and an autoencoder. It runs on
**synthetic data** from an invented 80-user consulting firm.

![Architecture and technologies: generator and Keycloak lab, raw CSV files, profiles and split, Isolation Forest and autoencoder, evaluation](docs/diagrams/architecture.png)

<sub>Icons from Simple Icons. Logos are trademarks of their owners.</sub>

> **Status, 1 January 2027.** The data part, the Isolation Forest, the autoencoder and the evaluation
> code are all built. A first comparison is in [`results/`](results/): on the test set
> (5 seeds, 5% alert budget) the autoencoder reaches F1 0.66 and the enriched Isolation Forest 0.61,
> against 0.24 for the login-only Isolation Forest. The [Phase 2 lab](docs/phase2/README.md)
> (Keycloak and two Flask applications) runs and its logs went through the same code. The
> [final report](report/rapport.pdf) is written (19 pages, in French). Notebooks `03` and `04` have no saved
> outputs here. All behaviour is scripted; the results
> show the pipeline works, not real-world detection quality.

**Contents:** [Start your part](#start-your-part) · [How it works](#how-it-works) ·
[What has been built](#what-has-been-built-and-how) · [Phase 2](#phase-2-the-keycloak-lab) ·
[Architecture](#architecture) ·
[Problems met](#problems-met-and-how-they-were-solved) · [To confirm](#decisions-to-confirm) ·
[Limits](#limits-to-know-before-using-the-data) · [Documentation](#documentation)

## Start your part

### 1. Get the data

The tested route is Google Colab. Open
[`notebooks/01_data_split.ipynb`](notebooks/01_data_split.ipynb), save your own copy and choose
**Run all**. It contains all the data code, generates the data and leaves `splits["baseline"]` and
`splits["enriched"]` ready. Add your cells below.

From a clone of the repository (tested on Windows 11 with Python 3.12):

```
pip install -r requirements.txt
python src/synth.py --seed 1
python src/profiles.py
python src/split.py
```

```python
import sys; sys.path.insert(0, "src")
from split import load_splits

data = load_splits("enriched")      # 9 columns; "baseline" gives the 3 login columns
```

### 2. What you receive

| Key | Shape (enriched) | Use |
|---|---|---|
| `X_train` | 1610 × 9 | Fit the detectors. Legitimate sessions only |
| `X_val_legit` | 642 × 9 | Early stopping of the autoencoder |
| `X_val` | 678 × 9 | Tune settings, fix the threshold |
| `X_test` | 679 × 9 | Final measurement, once |
| `meta_val`, `meta_test` | one row per session | `session_key`, `run_id`, `user`, `scenario`, `label`. Evaluation only |
| `columns` | 9 names | Column order of the arrays |

Columns: `n_logins`, `fail_ratio`, `n_apps`, `n_resources`, `n_requests`, `deny_ratio`,
`new_resource_ratio`, `duration_s`, `off_shift`. Values are already scaled. The baseline columns are
`n_logins`, `fail_ratio`, `idp_duration_s`.

### 3. The shared detector contract

Both detectors expose the same two methods, defined by the base class in `src/detectors/base.py`.

| Method | Contract |
|---|---|
| `fit(X_train)` | Learns from legitimate sessions and returns the detector. The autoencoder also accepts `X_val_legit` |
| `score(X)` | One number per row. **Higher means more unusual** |

Detectors never see labels and never choose thresholds.

### 4. Your task

| Member | You build | First steps | Done when | Full guide |
|---|---|---|---|---|
| **Omaima** | `src/detectors/iforest.py`, `notebooks/02_iforest.ipynb`, report section | Wrap scikit-learn and return **minus** `score_samples`. Check that a far point scores higher. Run baseline and enriched. Tune on validation only with the same grid for both. Repeat over 5 seeds | Both runs go through the evaluation code and settings are recorded | [Isolation Forest](docs/team/03_Omaima_WP2_IsolationForest/Omaima_WP2_IsolationForest.md) |
| **Fatim Zahra** | `src/detectors/autoencoder.py`, `notebooks/03_autoencoder.ipynb`, report section | Build 9-4-2-4-9 in Keras, taking the input size from the data. Train on `X_train`, stop early on `X_val_legit`. Score = mean squared reconstruction error. Try variants over 5 seeds | Loss curves saved, variants compared, same interface | [Autoencoder](docs/team/04_FatimZahra_WP3_Autoencoder/FatimZahra_WP3_Autoencoder.md) |
| **Amin** | `src/evaluate.py`, metrics file, figures, LaTeX table, protocol section | Set the threshold from the alert budget on legitimate validation sessions. Compute precision, recall, F1, alerts per 100 legitimate. Test the runner with a random detector first | One command produces every figure and table | [Evaluation](docs/team/05_Amin_WP4_Evaluation/Amin_WP4_Evaluation.md) |

The threshold rule, with a 5% budget:

```python
import numpy as np

legit = data["meta_val"].label.isin(["normal", "legit_novelty"]).to_numpy()
threshold = np.quantile(val_scores[legit], 0.95)    # val_scores = detector.score(data["X_val"])
alerts = test_scores >= threshold                   # the threshold is never changed afterwards
```

## How it works

The design, end to end. It runs on synthetic data (Phase 1) and on the Keycloak lab (Phase 2).

![From login to analyst: log in, collect, profile, detect, decide, review](docs/diagrams/session-pipeline.png)

1. **Log in.** A user authenticates once on the identity provider (Keycloak in Phase 2) and opens two
   applications, `app_hr` and `app_docs`.
2. **Collect.** Identity events, application requests and the planned work schedule are stored as CSV
   files with pseudonymized users. Labels are kept apart.
3. **Profile.** Each session becomes one row of nine features.
4. **Detect.** An Isolation Forest (login features only, then all features) and an autoencoder learn
   legitimate behaviour and score every session.
5. **Decide.** An alert budget fixes the threshold on validation data, before the test set is used.
6. **Review.** An analyst looks at the alerts and at the features that stand out.

The central question: **how much do application logs add over login logs alone?**

## What has been built, and how

All of this is the data part (ALAHIANE Jihad Mohamed). Each step was written in `src/`, run in Google
Colab with its checks, and saved as an executed notebook.

### Step 1: the company

We invented Atlas Advisory Group: 80 users, 8 departments, 16 roles, 191 resources in the two
applications. Rights follow roles, client-facing staff see only their assigned clients (20 exist),
and each user has personal habits covering 40% to 70% of what they may open. We chose this instead of
the guide's 8 to 15 users to get realistic differences between people.
Details: [The company](docs/02-company.md).

![Users, rights and habits per role](docs/images/01_company_summary.jpg)

### Step 2: normal days and the work schedule

One run is one day. A user gets a shift, connects with 70% probability, sometimes mistypes the
password, opens about 9 pages (85% habits, 13% other allowed pages, 2% refused) and usually logs out.
SOC analysts rotate over 24 hours and pentesters sometimes work evenings. These probabilities are our
own assumptions. Details: [Session simulation](docs/03-sessions.md).

![Login hours by group](docs/images/05_login_hours.jpg)

### Step 3: a ninth feature, `off_shift`

The guide's eight features ignore the time of day. A plain "night login" flag would alert on the SOC
every night, so `off_shift` compares each login with **that user's planned shift**, with 15 minutes
of grace. It needs a fourth raw file, `schedule.csv`. It cannot reveal an intruder who connects during
the victim's own shift. Details: [Features](docs/04-features.md).

### Step 4: legitimate novelty and unusual stories

A detector must not alert on every change, so the data contains both.

| Story | Label | What happens |
|---|---|---|
| new_client, promotion | legit_novelty | New rights, new pages, very few refusals |
| stolen_account | atypical | Often failed passwords and off shift, sensitive pages |
| stolen_account_careful | atypical | Correct password, only the victim's usual pages |
| curious_insider | atypical | Tries other clients' files, refused |
| mass_collection | atypical | 40 to 100 allowed pages, seconds apart |

Unusual sessions appear only after the training days.

![Sessions per scenario and period](docs/images/07_stories_by_period.jpg)

### Step 5: one row per session

[`src/profiles.py`](src/profiles.py) turns the raw files into the feature table and never reads the
labels. Three rules we had to decide:

- A failed login has no session key: it belongs to the user's next login within 15 minutes.
- A resource is **new** if the user had not successfully opened it before this session. Only the past
  is used, and a test proves it.
- Days 1 to 7 are warm-up, because at the start everything looks new (0.53 in week 1, 0.03 in week 9).

![Cold start by week and average features per scenario](docs/images/10_cold_start_and_features.jpg)

### Step 6: split and scaling

[`src/split.py`](src/split.py) splits by whole days in time order, so no model learns from the future.
Long-tailed columns go through log(1 + x), then the scaler learns from train only. `off_shift` stays
0 or 1, because standardised, a 1 would be about 5.7.

| Set | Days | Sessions | Unusual |
|---|---|---|---|
| Warm-up (not used) | 1 to 7 | 385 | 0 |
| Train | 8 to 36 | 1,610 | 0 |
| Validation | 37 to 48 | 678 | 36 |
| Test | 49 to 60 | 679 | 36 |

Average scaled values on validation, a first idea of what is visible (not a detection result):

![Validation values per scenario](docs/images/12_validation_by_scenario.jpg)

### Step 7: documentation

A [data dictionary](docs/10-data-dictionary.md) (every variable, rule and edge case) and a
[dataset sheet](docs/11-dataset-sheet.md) (origin, composition, labels, exclusions, limits, use).

### How it was checked

Assert-based tests run inside the code and notebooks: same seed gives identical tables, no label in
the raw files, client wall respected, hand-written sessions give the expected feature values, later
sessions never change earlier rows, no day in two sets, scaler fitted on train only.
All pass: [Tests and results](docs/07-tests-and-results.md).

## Phase 2: the Keycloak lab

The same company, with real logins. A script plays the 80 users over HTTP against a Keycloak server and
two Flask applications, and the logs go through the unchanged Phase 1 code. In total 1,696 sessions were
played over 30 company days, without a failure.

![Phase 2 architecture: replay, Keycloak, two Flask applications, log export, Phase 1 code](docs/diagrams/phase2-architecture.png)

| Page | What it covers |
|---|---|
| [Overview](docs/phase2/README.md) | The lab in numbers and the main result |
| [Architecture](docs/phase2/01-architecture.md) | The parts, one login step by step, log formats |
| [Setup and run](docs/phase2/02-setup-and-run.md) | Installation, commands, problems met |
| [Screenshots](docs/phase2/03-screenshots.md) | The running lab in 16 steps |
| [Results](docs/phase2/04-results.md) | Detection on the lab logs, compared with Phase 1 |
| [Limits](docs/phase2/05-limits.md) | What the lab does not prove |

## Architecture

The picture of the whole system, with the tools, is [at the top of this page](#sso-anomaly-detection-spotting-unusual-access-after-a-valid-login).

<details>
<summary>Text version of the diagram (Mermaid)</summary>

```mermaid
flowchart LR
  G["Phase 1: synth.py"]
  K["Phase 2: Keycloak + app_hr + app_docs"]
  R["Raw files<br/>idp_events · app_events · schedule"]
  L["labels.csv (kept apart)"]
  P["profiles.py · split.py"]
  I["Isolation Forest (merged)"]
  A["Autoencoder 9-4-3-4-9 (merged)"]
  E["evaluate.py (merged)"]
  G --> R
  K --> R
  G --> L
  R --> P
  P --> I
  P --> A
  I --> E
  A --> E
  L --> E
```

</details>

| Component | Use | State |
|---|---|---|
| Python, NumPy, pandas | Generator and features | In use |
| scikit-learn | Scaling, Isolation Forest and metrics | In use |
| matplotlib | Plots | In use |
| Google Colab | Execution | In use |
| TensorFlow and Keras | Autoencoder | In use |
| Keycloak, Java 21, Flask | Phase 2 lab | In use |

```
src/          synth.py · features.py · profiles.py · split.py · evaluate.py · detectors/ (base, iforest, autoencoder)
lab/          Phase 2: Keycloak setup, the two applications, replay, log export, screenshots
notebooks/    one notebook per step (01 data, 02 iforest, 03 autoencoder, 04 evaluation)
results/      metrics, figures and scores from the evaluation and the autoencoder
report/       final report, dataset sheet and AI architecture diagram (French PDFs), extra experiments
tests/        test_evaluate.py · test_lab.py
docs/         pages 01 to 11, diagrams, screenshots
docs/phase2/  the Keycloak lab: architecture, setup, screenshots, results, limits
docs/team/    one detailed work guide per member
data/         generated when the code runs, not committed
```

## Progress

| Part | Owner | State |
|---|---|---|
| Company, sessions, schedule, stories | Jihad | Done |
| Features, split and scaling | Jihad | Done |
| Data dictionary and dataset sheet | Jihad | Done |
| Detector base class | Shared | Done (`src/detectors/base.py`) |
| Isolation Forest | Omaima | Done ([PR #1](https://github.com/J-Alahiane/projet4-sso-anomaly/pull/1)); notebook `02` has only part of its outputs saved |
| Autoencoder | Fatim Zahra | Code, tuning and explanations merged on `main`; notebook `03` has no saved outputs |
| Evaluation framework | Amin | Done ([PR #2](https://github.com/J-Alahiane/projet4-sso-anomaly/pull/2)); notebook `04` has no saved outputs |
| Final report | All | Done: [`report/rapport.pdf`](report/rapport.pdf) |
| Phase 2: Keycloak lab and two Flask applications | Jihad | Done, see [Phase 2](docs/phase2/README.md) |

### First results (test set, mean of 5 seeds, 5% alert budget)

Copied from [`results/metrics_summary.csv`](results/metrics_summary.csv), not recomputed here.

| Detector | Precision | Recall | F1 | Alerts on legit novelty |
|---|---|---|---|---|
| Isolation Forest, login features | 0.23 | 0.25 | 0.24 | 4% |
| Isolation Forest, enriched | 0.50 | 0.77 | 0.61 | 6% |
| Autoencoder, enriched | 0.53 | 0.88 | 0.66 | 18% |

Application logs add a lot over login logs alone. The autoencoder finds more unusual sessions but also
alerts more on legitimate novelty (new client, promotion). The test set holds only 36 unusual sessions.

### Results on the Keycloak lab logs

Recall, same method. The middle column is the lab's 30 days with generated logs, for a fair comparison.

| Detector | Phase 1 (60 days) | Same 30 days, synthetic | Keycloak lab (30 days) |
|---|---|---|---|
| Isolation Forest, login features | 0.25 | 0.11 | 0.12 |
| Isolation Forest, enriched | 0.77 | 0.62 | 0.48 |
| Autoencoder, enriched | 0.88 | 0.86 | 0.86 |

Details and false alerts: [Results on the lab logs](docs/phase2/04-results.md).

### Comparison with simpler methods

The [report](report/rapport.pdf) also compares the detectors with PCA, LOF, a one-class SVM and a naive rule
(largest absolute standardised value). With the nine features in Phase 1, PCA and the naive rule both reach a
recall of 0.89, the same level as the autoencoder. Most of the gain comes from the application logs, not from
the neural network. Detailed results are in [`results/report/`](results/report/); to reproduce them, run
`python report/experiments.py`, which needs the lab data in `data/lab/`.

## Problems met, and how they were solved

| Problem | Fix |
|---|---|
| A check on office-hours logins failed on a small sample (5 days) | Measured over more days and seeds; the check now uses 20 days |
| Without off-shift normal sessions, Isolation Forest could never use `off_shift` | 3% of legitimate sessions are off shift |
| A notebook check compared two lists in a different order | Reordered before comparing; the feature code was right |
| Colab refused to run: "Too many sessions" | Terminate finished runtimes |

More in [Troubleshooting](docs/09-troubleshooting.md).

## Decisions to confirm

| Decision | Differs from the guide |
|---|---|
| 80 users, 16 roles | 8 to 15 users, 2 to 3 roles |
| Ninth feature `off_shift`, so detectors take 9 inputs | Eight features |
| Extra raw file `schedule.csv` | Three raw files |
| `load_splits` returns a dictionary | Five returned objects |

Also open: which licence to use.

## Limits to know before using the data

- Synthetic data tests the pipeline. It **cannot prove detection quality**.
- In Phase 1, `n_logins` is always 1 (all zeros after scaling), so the baseline really rests on `fail_ratio` and
  `idp_duration_s`.
- A careful intruder during the victim's shift leaves almost no trace. Only 3 such sessions are in
  validation and 3 in test.
- `new_resource_ratio` drifts: normal validation sessions average 0.44 standard deviations below train.
- Pages an intruder opens successfully later count as already seen for the victim.
- One seed, no weekends or holidays.

## Documentation

| # | Page | What it covers |
|---|---|---|
| 1 | [Architecture](docs/01-architecture.md) | The question, two phases, raw files, modules, rules |
| 2 | [The company](docs/02-company.md) | Reference architecture of the firm: departments, roles, pages, access rights, shifts, logs, Keycloak mapping |
| 3 | [Session simulation](docs/03-sessions.md) | Assumptions, shifts, an example, scenarios |
| 4 | [Features](docs/04-features.md) | The nine features and `off_shift` |
| 5 | [Detectors](docs/05-detectors.md) | Isolation Forest and autoencoder |
| 6 | [Evaluation](docs/06-evaluation.md) | Alert budget, split, experiments |
| 7 | [Tests and results](docs/07-tests-and-results.md) | The checks and the generated data |
| 8 | [Decisions and limits](docs/08-decisions-and-limits.md) | Open decisions and what the project cannot show |
| 9 | [Troubleshooting](docs/09-troubleshooting.md) | Problems met, with fixes |
| 10 | [Data dictionary](docs/10-data-dictionary.md) | Every file and variable, with rules and edge cases |
| 11 | [Dataset sheet](docs/11-dataset-sheet.md) | Origin, composition, labels, exclusions, limits, use |
| Report | [Final report](report/rapport.pdf) | Method, results, comparison, limits (French) |
| | [Dataset sheet and data dictionary](report/livrables/fiche_dataset.pdf) | Both datasets, every variable (French) |
| | [AI architecture diagram](report/livrables/architecture_ia.pdf) | Autoencoder and Isolation Forests (French) |
| Phase 2 | [The Keycloak lab](docs/phase2/README.md) | Architecture, setup, screenshots, results, limits |

## Authors

ALAHIANE Jihad Mohamed, ALMA Omaima, GAAMOUSSI Fatimazohra and EL-BAKKOURI Mohamed Amine,
engineering students at ENSA Kénitra (Ibn Tofail University), Networks and Telecommunications
Systems. Mini-project on unsupervised learning (Pr. A. Chhaybi), academic year 2026-2027.

### Contributors

| Member | Part | In the repository |
|---|---|---|
| [ALAHIANE Jihad Mohamed](https://github.com/J-Alahiane) | WP1 data | Generator `src/synth.py`, `features.py`, `profiles.py`, `split.py`; data notebooks `01_data*`; documentation, diagrams, data dictionary and dataset sheet |
| [ALMA Omaima](https://github.com/yozng) | WP2 Isolation Forest | `src/detectors/iforest.py` and `notebooks/02_iforest.ipynb`, merged through [PR #1](https://github.com/J-Alahiane/projet4-sso-anomaly/pull/1) |
| [GAAMOUSSI Fatimazohra](https://github.com/gaamoussifatimazohra) | WP3 Autoencoder | `src/detectors/autoencoder.py`, tuning, explanation and visualisation scripts, `notebooks/03_autoencoder.ipynb`, `results/autoencoder/`; merged from branch `wp3-autoencoder` |
| [EL-BAKKOURI Mohamed Amine](https://github.com/medAmineElbakk) | WP4 Evaluation | Evaluation pipeline, performance metrics, Isolation Forest comparison, random baseline, error analysis and visualizations; branch `wp4-evaluation`, PR #2. |

Updated on 1 January 2027.

Built for education. All users, companies and data are invented.
