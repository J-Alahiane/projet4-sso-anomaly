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

| Label | Meaning | State |
|---|---|---|
| normal | Habitual resources, few refusals | Done |
| legit_novelty | New but allowed resources (new client, promotion); should not alert | To do |
| atypical | Stolen account probing, curious insider, mass collection | To do |
