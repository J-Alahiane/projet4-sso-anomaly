# 3. Session simulation

[Back to the README](../README.md)

One run is one day. Each run follows these steps for every user.

1. A shift is planned.
2. The user may or may not connect.
3. The login may be preceded by failed passwords.
4. The user opens pages, then logs out or closes the browser.

## Assumptions

These are our own choices, not measurements. They are constants at the top of
[`src/synth.py`](../src/synth.py).

| Assumption | Value |
|---|---|
| A user connects on a given day | 70% |
| The session starts with 1 or 2 failed logins | 8% |
| Pages per session | 3 plus a Poisson(6) number, about 9 on average |
| A requested page is a habit | 85% |
| Allowed but outside the habits | 13% |
| Refused (403) | 2% |
| Time between two pages | about 1 minute on average |
| The user logs out | 75% |
| A pentester is planned for the evening | 20% |
| A legitimate session outside the planned shift | 3% |

## Working hours

| Shift | Login window | Who |
|---|---|---|
| day | 08:00 to 18:00 | Everyone by default |
| evening | 18:00 to 02:00 | SOC analysts in weekly rotation, pentesters sometimes |
| night | 02:00 to 08:00 | SOC analysts in weekly rotation |

![Login hours: SOC analysts, pentesters, everyone else](images/05_login_hours.jpg)

## One real session from the generated data

Two wrong passwords, then a successful login and nine document requests.

![Checks and an example session](images/03_checks_and_example.jpg)

## Scenarios

### Legitimate but new (`legit_novelty`): should ideally not alert

| Story | What happens | How many |
|---|---|---|
| new_client | A user is assigned one more client and starts opening its files | 20 users |
| promotion | A staff member becomes a manager: team pages and more clients | 4 users |

The first 5 sessions after the change carry this label. In them, 40% of requests go to newly granted
pages; about 60% of those pages then become habits.

### Unusual (`atypical`): should alert

| Story | Login | Behaviour | Per period |
|---|---|---|---|
| stolen_account | 60% have 2 to 5 failed passwords; 50% off shift | 8 to 20 pages, half of them sensitive | 9 |
| stolen_account_careful | Correct password; 50% off shift | Only the victim's habit pages | 3 |
| curious_insider | Normal, own hours | 30% to 50% of requests try other clients' files, refused | 12 |
| mass_collection | Normal | 40 to 100 allowed pages, a few seconds apart | 12 |

A stolen account is an additional session next to the victim's own. The other two replace the user's
session of that day. Unusual sessions happen only in validation (days 37 to 48) and test (days 49 to
60), never in the training days.
