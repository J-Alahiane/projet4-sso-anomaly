# 2. The fictional company: reference architecture

[Back to the README](../README.md)

**Atlas Advisory Group** is an invented consulting firm. No real person or company is described. Every
member uses this page as the reference for who works there, what they may open and how a normal day looks.
The generator [`src/synth.py`](../src/synth.py) is the source of truth: if this page and the code
disagree, the code wins and this page must be fixed.

| Point | Value |
|---|---|
| Staff | 80 users in 8 departments, 16 roles |
| Applications | 2 behind one single sign-on: `app_hr` (9 pages) and `app_docs` (182 pages) |
| Clients | 20 (`c01` to `c20`), each with 5 workpapers and 3 reports |
| Working hours | Day shift for most staff; the SOC covers 24 hours in three shifts |
| Simulated period | 60 days from 7 December 2026, one run per day, seed 1 |
| Status | Simulated in Phase 1. The Keycloak lab (Phase 2) is planned and not built |

## Overview

```mermaid
flowchart LR
  subgraph Staff["80 staff, 8 departments"]
    CF["Client-facing:<br/>Audit, Tax, Advisory,<br/>Cyber, Leadership"]
    IN["Internal:<br/>HR, Finance, IT"]
  end
  IdP["Identity provider<br/>(Keycloak in Phase 2)<br/>LOGIN, LOGIN_ERROR, LOGOUT"]
  HR["app_hr<br/>profile, payslips, leave,<br/>HR files, payroll, approvals"]
  DOCS["app_docs<br/>policies, templates, team reports,<br/>cyber, IT, partner strategy,<br/>client folders c01 to c20"]
  LOGS[("Logs<br/>idp_events.csv<br/>app_events.csv")]
  CF --> IdP
  IN --> IdP
  IdP -->|"single sign-on"| HR
  IdP -->|"single sign-on"| DOCS
  IdP --> LOGS
  HR -->|"every request,<br/>200 or 403"| LOGS
  DOCS --> LOGS
```

A user signs in once at the identity provider and then opens pages in either application. Both the
identity provider and the applications write logs. The detectors only see these logs, never the labels.

## Organisation

```mermaid
flowchart TB
  P["Leadership<br/>3 partners"]
  P --> A["Audit · 18"]
  P --> T["Tax · 10"]
  P --> V["Advisory · 18"]
  P --> C["Cyber · 16"]
  P --> H["HR · 6"]
  P --> F["Finance · 5"]
  P --> I["IT · 4"]
```

| Department | Role | Users | IDs before pseudonyms | Clients each | Pages allowed (seed 1) |
|---|---|---|---|---|---|
| Audit | auditor | 15 | u001 to u015 | 2 to 4 | 23 to 39 |
| Audit | audit_manager | 3 | u016 to u018 | 4 to 6 | 41 to 57 |
| Tax | tax_consultant | 8 | u019 to u026 | 2 to 4 | 23 to 39 |
| Tax | tax_manager | 2 | u027 to u028 | 4 to 6 | 49 to 57 |
| Advisory | consultant | 15 | u029 to u043 | 2 to 4 | 23 to 39 |
| Advisory | engagement_manager | 3 | u044 to u046 | 4 to 6 | 41 to 57 |
| Cyber | soc_analyst | 7 | u047 to u053 | 2 to 4 | 24 to 40 |
| Cyber | pentester | 6 | u054 to u059 | 2 to 4 | 24 to 40 |
| Cyber | cyber_manager | 3 | u060 to u062 | 4 to 6 | 43 to 51 |
| HR | hr_officer | 5 | u063 to u067 | none | 9 |
| HR | hr_manager | 1 | u068 | none | 12 |
| Finance | accountant | 4 | u069 to u072 | none | 8 |
| Finance | finance_manager | 1 | u073 | none | 11 |
| IT | helpdesk | 2 | u074 to u075 | none | 8 |
| IT | sysadmin | 2 | u076 to u077 | none | 9 |
| Leadership | partner | 3 | u078 to u080 | 4 to 6 | 50 |

The seven manager roles are audit_manager, tax_manager, engagement_manager, cyber_manager, hr_manager,
finance_manager and partner. In the logs every user appears only as an HMAC-SHA256 pseudonym, never as
`u001`.

Clients are drawn at random for each client-facing user. With seed 1, every client has between 6 and 17
assigned staff.

## Applications and pages

A resource is a pair (application, path). The firm has 191 of them.

```
app_hr (9)
├── /me/profile, /me/payslips, /me/leave, /timesheets     everyone
├── /hr/employees, /hr/contracts                         HR
├── /hr/salaries                                         HR manager, finance manager
├── /finance/payroll                                     Finance
└── /team/approvals                                      managers

app_docs (182)
├── /policies, /training                                 everyone
├── /templates/<department>            (8)               own department only
├── /team/<department>/reports         (7)               managers of that department
├── /cyber/soc-playbooks                                 SOC analysts, cyber managers
├── /cyber/pentest-reports                               pentesters, cyber managers
├── /it/tickets                                          IT
├── /it/admin                                            sysadmins
├── /partners/strategy                                   partners
└── /clients/<c01..c20>/workpapers/1..5, /reports/1..3   assigned staff only (160)
```

## Access model

Rights are role-based, with one extra rule for client data. A user's rights are the sum of these lines:

| Layer | Who gets it | Pages |
|---|---|---|
| Common | Everyone | 6 pages: profile, payslips, leave, timesheets, policies, training |
| Department | Everyone | The template folder of their own department |
| Role extras | Some roles | HR files, payroll, salaries, SOC playbooks, pentest reports, IT tickets, IT admin, partner strategy (tree above) |
| Manager extras | 7 manager roles | `/team/approvals` and the team reports of their department |
| Client wall | Audit, Tax, Advisory, Cyber, Leadership | Only the folders of their assigned clients: 2 to 4 for staff, 4 to 6 for managers and partners |

Any request outside these rights returns **403** and is logged. HR, Finance and IT have no clients, so
they never see a client folder.

The attack stories treat six pages as sensitive: `/hr/salaries`, `/finance/payroll`, `/hr/contracts`,
`/hr/employees`, `/it/admin` and `/partners/strategy`.

Each user also has a **habit**: the 40% to 70% of their allowed pages that they really use. Habits make
users different from each other even inside one role.

## Working hours

| Shift | Hours | Who |
|---|---|---|
| day | 08:00 to 18:00 | Everyone except the cases below |
| evening | 18:00 to 02:00 | SOC analysts on rotation; pentesters on about 20% of days |
| night | 02:00 to 08:00 | SOC analysts on rotation |

SOC analysts change shift every 7 days, and their starting shifts are spread over the team, so the SOC
covers 24 hours. The planned shift of every user for every day is written to `raw/schedule.csv`. The
`off_shift` feature compares each login with it.

About 3% of legitimate sessions fall outside the planned shift (a late report, a payslip checked at
night). Such a session starts at least 30 minutes away from the shift.

## A normal day

| Behaviour | Value |
|---|---|
| A user works with the applications on a given day | 70% |
| Sessions per working user per day | 1 |
| Pages requested in a session | 3 plus a Poisson draw of mean 6, so about 9 |
| Time between two requests | 1 s plus an exponential draw of mean 60 s |
| Request goes to a habit page | 85% |
| Request goes to another allowed page | 13% |
| Request is refused (403) | 2% |
| Session starts with 1 or 2 mistyped passwords | 8% |
| User logs out (otherwise closes the browser) | 75% |

All actions are `view`. We chose these numbers; nobody measured them. Details and charts are in
[Session simulation](03-sessions.md).

## Changes over time

The firm changes during the 60 days, as a real firm would. These changes are legitimate:

| Change | Users | What happens |
|---|---|---|
| New client | 20 | One more client is assigned |
| Promotion | 4 | auditor to audit_manager, tax_consultant to tax_manager or consultant to engagement_manager; the user gets manager rights and their client count is raised to 4 to 6 |

After a change, 60% of the new pages become part of the user's habit. The first 5 sessions after the
change are labelled `legit_novelty`: a good detector should not raise an alert on them.

## Threats against the firm

From day 37 on, the generator adds unusual sessions (12 per story in validation, 12 in test):

| Story | Who | What it looks like |
|---|---|---|
| stolen_account | Any user's account, used by someone else | Often 2 to 5 wrong passwords first, often outside the victim's shift, half the requests on sensitive pages |
| stolen_account_careful | 3 of the 12 stolen accounts | Right password, victim's habit pages only; almost invisible |
| curious_insider | A client-facing user | Normal work mixed with 30% to 50% requests to clients they are not assigned to (refused) |
| mass_collection | A client-facing user | 40 to 100 allowed pages, about 5 seconds apart |

## What the firm logs

| File | One row per | Main columns |
|---|---|---|
| `raw/idp_events.csv` | Login attempt or logout | time, type (`LOGIN`, `LOGIN_ERROR`, `LOGOUT`), user, session_key, client_id, error |
| `raw/app_events.csv` | Page request | time, app, user, session_key, resource, action, status (200 or 403) |
| `raw/schedule.csv` | User and day | shift, shift_start, shift_end |
| `labels/labels.csv` | Session | scenario, label; kept apart from the detectors |

A failed login has no session key. When profiles are built, it is attached to the same user's next login
if that comes within 15 minutes. Full definitions are in the [data dictionary](10-data-dictionary.md).

## Phase 2: mapping to a Keycloak lab (proposal)

Nobody is assigned to the lab yet. If it is built, this mapping keeps it consistent with the simulated
data:

| Simulated | In Keycloak |
|---|---|
| The firm | One realm |
| `app_hr`, `app_docs` | Two OpenID Connect clients with those client IDs |
| 16 roles | Realm roles with the same names |
| 8 departments | Groups |
| Client wall | Checked by the application from a per-user list of clients (or one group per client) |
| Identity logs | User events saved for `LOGIN`, `LOGIN_ERROR` and `LOGOUT` |

Keycloak also records token events (`CODE_TO_TOKEN`, `REFRESH_TOKEN`) that the simulation does not
generate. The applications would also have to log each request with its status, as `app_events.csv`
does.

## Result of the run

![Users, clients, rights and habits per role](images/01_company_summary.jpg)

![One user in detail](images/02_one_user.jpg)

Code: [`src/synth.py`](../src/synth.py) (`STAFF`, `ROLE_EXTRA`, `allowed_resources`, `SHIFTS`).
Notebook: [`notebooks/01_data.ipynb`](../notebooks/01_data.ipynb).
