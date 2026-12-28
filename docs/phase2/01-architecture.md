# Phase 2 architecture

[Back to Phase 2](README.md) · [Back to the project README](../../README.md)

![Phase 2 architecture](../diagrams/phase2-architecture.png)

## The parts

| Part | Role | Code | Address |
|---|---|---|---|
| Keycloak 26.8.4 | Login server, on Java 21, development mode | `lab/keycloak_admin.py` creates the realm | `http://127.0.0.1:8080` |
| `app_hr` | HR pages, for example payslips and salaries | `lab/apps.py` | `http://127.0.0.1:5001` |
| `app_docs` | Client documents | `lab/apps.py` | `http://127.0.0.1:5002` |
| Replay | Plays the 80 users over HTTP | `lab/replay.py` | |
| Export | Writes the raw files in the Phase 1 format | `lab/export_logs.py` | |
| Pipeline | Features, split, detectors, evaluation | `src/`, unchanged | |

Everything listens on 127.0.0.1, so nothing is reachable from the network. Docker is not used.

## The company in Keycloak

| Company | Keycloak |
|---|---|
| The firm | Realm `atlas` |
| `app_hr`, `app_docs` | Two confidential OpenID Connect clients |
| 16 roles | Realm roles |
| 8 departments | Groups under `/departments` |
| 20 clients of the firm | Groups under `/clients` |
| New client or promotion | The replay changes the user's groups or role through the administration API |

Event recording is off by default in Keycloak. The realm definition switches it on for `LOGIN`,
`LOGIN_ERROR` and `LOGOUT`, kept 30 days.

## One login, step by step

The applications use the OpenID Connect authorization code flow with PKCE.

```mermaid
sequenceDiagram
  actor U as User
  participant H as app_hr
  participant K as Keycloak
  participant D as app_docs
  U->>H: open a page
  H-->>U: redirect to Keycloak
  U->>K: username and password
  Note over K: saves LOGIN or LOGIN_ERROR
  K-->>U: redirect with a code
  U->>H: code
  H->>K: exchange the code
  K-->>H: signed ID token (role, groups, sid)
  U->>H: request a page
  H-->>U: 200 or 403
  Note over H: writes one log line
  U->>D: open app_docs
  D-->>U: redirect to Keycloak
  Note over K: session already open, no password
  K-->>U: redirect with a code
  U->>D: code
  D->>K: exchange the code
  K-->>D: ID token with the same sid
```

## Access control

Each application reads the role, department and clients from the signed ID token, then applies the
same rules as the Phase 1 generator. An allowed page answers 200, a refused one 403. Both are logged.

## From two logs to one profile

The `sid` identifies the login session. Keycloak stores it with its events and puts it in the ID token,
so both applications know it too. The export replaces it with `session_key`, which joins the logs.

| File in `data/lab/raw/` | Source |
|---|---|
| `idp_events.csv` | Keycloak events, read through its administration API |
| `app_events.csv` | One JSON line per page request, written by the applications |
| `schedule.csv` | Planned shifts of the 30 days, from the replay plan |

Labels go to `data/lab/labels/labels.csv`, apart from the logs. Users and session IDs are replaced by
HMAC-SHA256 pseudonyms: by the applications before writing a line, and by the export for Keycloak events.
The columns are described in the [data dictionary](../10-data-dictionary.md).

## The accelerated clock

Keycloak stamps events with the real time, and nobody can wait 30 days. The replay runs 1,440 times
faster: one day lasts one minute. The export multiplies the real delays by the same number to return to
company time. A login takes about 50 ms and a page about 3 ms on the test computer, so they appear as
about 70 s and 5 s in the exported logs. Very short gaps are therefore a little longer than planned.
