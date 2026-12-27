# 12. Phase 2: the Keycloak lab

[Back to the README](../README.md)

Phase 1 invented its logs. In Phase 2 the same company logs in to a real Keycloak server and opens pages
in two real web applications. The logs they write go through the same `profiles.py`, `split.py`,
detectors and `evaluate.py`, which were not changed.

## What runs

| Part | What it is | Address |
|---|---|---|
| Keycloak 26.8.4 | Login server, on Java 21, development mode | `http://127.0.0.1:8080` |
| `app_hr`, `app_docs` | Flask applications, OpenID Connect code flow with PKCE | ports 5001 and 5002 |
| `lab/replay.py` | Drives the 80 users: real HTTP logins, pages and logouts | |
| `lab/export_logs.py` | Turns both logs into the raw files of Phase 1 | |

Everything listens on 127.0.0.1 only. Docker is not needed.

## How one session works

1. The user opens an application, which redirects to Keycloak.
2. Keycloak checks the password and records `LOGIN` or `LOGIN_ERROR`.
3. The application receives an ID token. It takes the role, the department, the clients and the session
   ID (`sid`) from that signed token.
4. The second application opens without a password: this is the single sign-on.
5. For each page the application answers 200 or 403 and writes one line. The user and the `sid` are
   pseudonymized with HMAC-SHA256 before they are written.
6. The `sid` is the link between Keycloak's events and the application logs.

## Screenshots

Taken from the running lab. Passwords appear as dots only.

| Step | Screenshot |
|---|---|
| Administrator login | ![Login form of the Keycloak console](images/phase2/01_admin_login.png) |
| The two applications registered | ![Client list](images/phase2/02_clients.png) |
| 16 roles | ![Role list](images/phase2/03_roles.png) |
| Departments and clients as groups | ![Group list](images/phase2/04_groups.png) |
| 80 users | ![User list](images/phase2/05_users.png) |
| Event recording switched on | ![User events settings](images/phase2/06_event_settings.png) |
| Wrong password | ![Invalid username or password](images/phase2/07_failed_login.png) |
| Correct login | ![Login form filled in](images/phase2/08_login_form.png) |
| `app_hr` after login | ![Home page of app_hr](images/phase2/09_app_hr_home.png) |
| Allowed page | ![Payslips page](images/phase2/10_allowed_page.png) |
| Refused page | ![Access refused](images/phase2/11_refused_page.png) |
| `app_docs` opened without a password | ![Home page of app_docs](images/phase2/12_sso_app_docs.png) |
| Logout | ![Logged out](images/phase2/13_logged_out.png) |
| Sessions while the replay runs | ![Live sessions](images/phase2/14_live_sessions.png) |
| Events while the replay runs | ![Live events](images/phase2/15_live_events.png) |
| Events after the replay | ![Events after the run](images/phase2/16_events_after_run.png) |

## The accelerated clock

Keycloak stamps events with the real time, and nobody can wait 30 days. The replay runs 1,440 times
faster: one day lasts one minute. The export multiplies the real delays by the same number to return to
company time. A login takes about 50 ms and a page about 3 ms on the test computer, so they appear as
about 70 s and 5 s in the exported logs. Very short gaps are therefore a little longer than planned.

## Reproduce it

Unpack a Java 21 folder and Keycloak 26.8.4 in `~/keycloak-lab`, then from the repository root:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m unittest discover -s tests -p test_lab.py
python lab/start.py
```

`start.py` stays open. In a second terminal, with the same environment:

```
python lab/replay.py --speed 1440
python lab/export_logs.py
python -m src.evaluate --all --data-root data/lab --output results/phase2 --overwrite
```

The replay starts by deleting and recreating the `atlas` realm. Test passwords and secrets are generated
in `data/lab/secrets.json`, which Git ignores. The screenshots need `pip install playwright` and Edge.

## Results

Full replay on 27 December 2026, seed 2, 30 days. All 1,696 sessions were played without a failure. All
16,641 page requests returned the status (200 or 403) that the plan expected. Keycloak saved 2,907
`LOGIN`, 1,331 `LOGOUT` and 245 `LOGIN_ERROR` events.

Three runs of `evaluate.py`, mean of 5 seeds, 5% alert budget, 36 unusual sessions in each test set:

- **Phase 1:** 60 synthetic days, 29 of them for training.
- **Same plan, synthetic:** the 30 days of the lab, but with the logs written by the generator.
- **Lab:** the same 30 days, with the logs of Keycloak and the applications (11 training days).

The second run separates two effects: less data (first to second) and real logs (second to third).

| Detector | Measure | Phase 1 | Same plan, synthetic | Lab |
|---|---|---|---|---|
| IF, login only | Recall | 0.25 | 0.11 | 0.12 |
| | False alerts per 100 legitimate | 4.8 | 4.2 | 9.4 |
| IF, enriched | Recall | 0.77 ± 0.12 | 0.62 ± 0.14 | 0.48 ± 0.13 |
| | False alerts per 100 legitimate | 4.3 | 4.3 | 4.3 |
| Autoencoder, enriched | Recall | 0.88 ± 0.01 | 0.86 ± 0.01 | 0.86 ± 0.03 |
| | False alerts per 100 legitimate | 4.4 | 4.6 | 2.8 ± 1.3 |

Precision and F1 are in [`metrics_summary.csv`](../results/phase2/metrics_summary.csv). They must not be
compared with Phase 1: unusual sessions are 10% of the lab test set and 5% of the Phase 1 test set, which
raises precision by itself.

![Recall and false alerts on the lab logs](../results/phase2/comparison.png)

Detected in the lab, five seeds together:

| Story | IF, login only | IF, enriched | Autoencoder |
|---|---|---|---|
| stolen_account | 36% | 78% | 89% |
| curious_insider | 8% | 53% | 87% |
| mass_collection | 0% | 32% | 100% |
| stolen_account_careful (3 sessions) | 0% | 0% | 20% |
| *new_client, legitimate* | 23% | 0% | 0% |
| *promotion, legitimate (4 sessions)* | 0% | 25% | 25% |

What this shows:

1. **Application logs still make the difference.** With login events alone, few unusual sessions are found.
2. **The autoencoder keeps its recall on real logs.** The Isolation Forest loses recall with less data,
   and more on the lab logs. Its spread between seeds is large, so the size of the loss is uncertain.
3. **`n_logins` changes meaning.** Keycloak records one `LOGIN` per application opened, even with single
   sign-on. The generator always wrote one. In the lab the feature is mostly the number of applications.
   This may explain the extra false alerts of the login-only model; it was not tested separately.
4. **The login-only model exceeds its alert budget** on the test days (9.4 instead of 5).

The Isolation Forest settings were chosen again on the validation days of each run. The autoencoder kept
the settings chosen in Phase 1.

## What the lab does not prove

- The users are still scripted from our own assumptions (`src/synth.py`, seed 2). The lab shows that the
  pipeline works on real Keycloak and application logs, not that it catches real attackers.
- Users, roles and stories follow the same rules as Phase 1, so the two results are not independent.
- All sessions come from one computer: the IP address carries no information.
- Password hashing is deliberately weak to let 80 scripted users log in quickly. Never reuse this
  configuration outside the local lab.
