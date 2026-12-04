# 2. The fictional company

[Back to the README](../README.md)

**Atlas Advisory Group** is an invented consulting firm. No real person or company is described.

## Staff: 80 users

| Department | Roles (number of users) | Total |
|---|---|---|
| Audit | auditor (15), audit_manager (3) | 18 |
| Tax | tax_consultant (8), tax_manager (2) | 10 |
| Advisory | consultant (15), engagement_manager (3) | 18 |
| Cyber | soc_analyst (7), pentester (6), cyber_manager (3) | 16 |
| HR | hr_officer (5), hr_manager (1) | 6 |
| Finance | accountant (4), finance_manager (1) | 5 |
| IT | helpdesk (2), sysadmin (2) | 4 |
| Leadership | partner (3) | 3 |

## Applications and access rights

Two applications, `app_hr` and `app_docs`, hold 191 resources.

| Rule | Detail |
|---|---|
| Everyone | Own profile, payslips, leave, timesheets, policies, training, department templates |
| Role extras | HR pages, payroll, SOC playbooks, pentest reports, IT tickets and administration, partner strategy |
| Managers and partners | Team approvals and team reports |
| Client wall | Audit, tax, advisory, cyber and leadership see only their assigned clients (20 clients) |
| Clients per person | Staff 2 to 4, managers 4 to 6; each client has 5 workpapers and 3 reports |
| Salaries | Only the HR manager and the finance manager |
| Habits | Each user regularly uses 40% to 70% of what they may open |

## Result of the run

![Users, clients, rights and habits per role](images/01_company_summary.jpg)

![One user in detail](images/02_one_user.jpg)

Code: [`src/synth.py`](../src/synth.py). Notebook: [`notebooks/01_data.ipynb`](../notebooks/01_data.ipynb).
