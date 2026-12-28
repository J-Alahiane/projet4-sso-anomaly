# Phase 2: the Keycloak lab

[Back to the project README](../../README.md)

In Phase 1 a script wrote the logs. In Phase 2 the same company logs in to a real Keycloak server and
opens pages in two real web applications. The logs then go through the same `profiles.py`, `split.py`,
detectors and `evaluate.py`, which were not changed.

![Phase 2 architecture: replay, Keycloak, two Flask applications, log export, Phase 1 code](../diagrams/phase2-architecture.png)

<sub>Icons from Simple Icons. Logos are trademarks of their owners.</sub>

| # | Page | What it covers |
|---|---|---|
| 1 | [Architecture](01-architecture.md) | The parts, one login step by step, access control, log formats |
| 2 | [Setup and run](02-setup-and-run.md) | Installation and commands, problems met |
| 3 | [Screenshots](03-screenshots.md) | The running lab in 16 steps |
| 4 | [Results](04-results.md) | Detection on the lab logs, compared with Phase 1 |
| 5 | [Limits](05-limits.md) | What the lab does not prove |

## In numbers

| | |
|---|---|
| Company | 80 users, 16 roles, 8 departments, 20 clients |
| Duration | 30 company days, played in 30 minutes |
| Sessions | 1,696 played, 0 failed |
| Page requests | 16,641, all with the expected answer (200 or 403) |
| Keycloak events | 2,907 `LOGIN`, 1,331 `LOGOUT`, 245 `LOGIN_ERROR` |
| Unusual sessions | 36 in validation, 36 in test |

## Main result

Share of unusual sessions detected (recall, mean of 5 seeds):

| Detector | Phase 1 (60 days) | Same 30 days, synthetic | Keycloak lab |
|---|---|---|---|
| Isolation Forest, login features | 0.25 | 0.11 | 0.12 |
| Isolation Forest, enriched | 0.77 | 0.62 | 0.48 |
| Autoencoder, enriched | 0.88 | 0.86 | 0.86 |

The autoencoder keeps its recall on the lab logs. Login logs alone find few unusual sessions.
