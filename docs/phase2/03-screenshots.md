# Screenshots of the lab

[Back to Phase 2](README.md) · [Back to the project README](../../README.md)

Taken from the running lab on 27 December 2026. Passwords appear as dots only.

## Create the company in Keycloak

### 1. Administrator login

The Keycloak console on 127.0.0.1:8080.

![Administrator login](../images/phase2/01_admin_login.png)

### 2. The two applications

`app_hr` and `app_docs` are registered as clients of the realm.

![The two applications](../images/phase2/02_clients.png)

### 3. Roles

The 16 roles of the company, as realm roles.

![Roles](../images/phase2/03_roles.png)

### 4. Groups

Departments and clients of the firm are groups.

![Groups](../images/phase2/04_groups.png)

### 5. Users

The 80 users, `u001` to `u080`. The console shows ten per page.

![Users](../images/phase2/05_users.png)

### 6. Event recording

Saving user events is switched on, for 30 days.

![Event recording](../images/phase2/06_event_settings.png)

## One user, step by step

### 7. Wrong password

Keycloak refuses `u001` and saves a `LOGIN_ERROR` event.

![Wrong password](../images/phase2/07_failed_login.png)

### 8. Correct password

Second attempt. The red message is left from the first one.

![Correct password](../images/phase2/08_login_form.png)

### 9. Logged in to `app_hr`

The role comes from the ID token.

![Logged in to app_hr](../images/phase2/09_app_hr_home.png)

### 10. Allowed page

The application answers 200 and logs the request.

![Allowed page](../images/phase2/10_allowed_page.png)

### 11. Refused page

An auditor may not open the salaries: 403, also logged.

![Refused page](../images/phase2/11_refused_page.png)

### 12. Single sign-on

`app_docs` opens without asking for the password again.

![Single sign-on](../images/phase2/12_sso_app_docs.png)

### 13. Logout

Keycloak closes the session and saves a `LOGOUT` event.

![Logout](../images/phase2/13_logged_out.png)

## The 30-day replay

### 14. Open sessions

Several users are connected at the same time, to one or both applications.

![Open sessions](../images/phase2/14_live_sessions.png)

### 15. Events as they arrive

One `LOGIN` event per application, even with single sign-on.

![Events as they arrive](../images/phase2/15_live_events.png)

### 16. Events after the run

The end of day 30, with a `LOGIN_ERROR` before a successful login.

![Events after the run](../images/phase2/16_events_after_run.png)
