"""Synthetic data generator: the fictional firm Atlas Advisory Group and its sessions."""
import argparse
import hashlib
import hmac
import os
import pathlib
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

# Test value only; set PROJET4_SECRET for anything real, and never commit the real one.
SECRET = os.environ.get("PROJET4_SECRET", "lab-secret-change-me").encode()
FIRST_DAY = datetime(2026, 12, 7)
IDP_COLUMNS = ["run_id", "time", "type", "user", "session_key", "client_id", "error"]
APP_COLUMNS = ["run_id", "time", "app", "user", "session_key", "resource", "action", "status"]
LABEL_COLUMNS = ["run_id", "session_key", "scenario", "label"]
SCHEDULE_COLUMNS = ["run_id", "user", "shift", "shift_start", "shift_end"]

# Assumptions of the simulation (our choices, not from the guide; report them in the dataset sheet).
P_WORKS = 0.70          # a user uses the applications on a given day
P_MISTYPE = 0.08        # a session starts with 1-2 failed logins
P_HABIT = 0.85          # a requested page is a habit
P_OTHER_ALLOWED = 0.13  # allowed but outside the habits; the remaining 2% are refused
P_LOGOUT = 0.75         # otherwise the browser is just closed
P_PENTEST_EVENING = 0.20
P_OFF_HOURS = 0.03      # a legitimate session outside the planned shift (late report, payslip at night)
SHIFTS = {"day": (8, 18), "evening": (18, 26), "night": (2, 8)}  # start hours; 26 = 2 a.m. next day

# Stories. Legitimate novelty happens at any time; unusual sessions only after the training days.
N_NEW_CLIENT = 20       # users who are assigned one more client
N_PROMOTION = 4         # staff who become managers
NOVELTY_SESSIONS = 5    # sessions after the change that are labelled legit_novelty
P_NEW_PAGE = 0.40       # in those sessions, a request goes to a newly granted page
TRAIN_SHARE, VAL_SHARE = 0.6, 0.2   # share of runs; the rest is test
N_PER_STORY = 12        # unusual sessions of each story in validation, and again in test
N_CAREFUL = 3           # of the stolen accounts: valid password, victim's usual pages only
P_STOLEN_FAIL = 0.60    # a loud intruder first types 2-5 wrong passwords
P_STOLEN_OFF = 0.50     # an intruder connects outside the victim's shift
SENSITIVE = [("app_hr", "/hr/salaries"), ("app_hr", "/finance/payroll"), ("app_hr", "/hr/contracts"),
             ("app_hr", "/hr/employees"), ("app_docs", "/it/admin"), ("app_docs", "/partners/strategy")]
PROMOTIONS = {"auditor": "audit_manager", "tax_consultant": "tax_manager", "consultant": "engagement_manager"}

# department -> {role: number of users}
STAFF = {
    "audit": {"auditor": 15, "audit_manager": 3},
    "tax": {"tax_consultant": 8, "tax_manager": 2},
    "advisory": {"consultant": 15, "engagement_manager": 3},
    "cyber": {"soc_analyst": 7, "pentester": 6, "cyber_manager": 3},
    "hr": {"hr_officer": 5, "hr_manager": 1},
    "finance": {"accountant": 4, "finance_manager": 1},
    "it": {"helpdesk": 2, "sysadmin": 2},
    "leadership": {"partner": 3},
}
CLIENT_FACING = {"audit", "tax", "advisory", "cyber", "leadership"}
MANAGERS = {"audit_manager", "tax_manager", "engagement_manager", "cyber_manager",
            "hr_manager", "finance_manager", "partner"}

# A resource is an (application, path) pair.
COMMON = [("app_hr", p) for p in ("/me/profile", "/me/payslips", "/me/leave", "/timesheets")] + \
         [("app_docs", p) for p in ("/policies", "/training")]

ROLE_EXTRA = {
    "hr_officer": [("app_hr", "/hr/employees"), ("app_hr", "/hr/contracts")],
    "hr_manager": [("app_hr", "/hr/employees"), ("app_hr", "/hr/contracts"), ("app_hr", "/hr/salaries")],
    "accountant": [("app_hr", "/finance/payroll")],
    "finance_manager": [("app_hr", "/finance/payroll"), ("app_hr", "/hr/salaries")],
    "soc_analyst": [("app_docs", "/cyber/soc-playbooks")],
    "pentester": [("app_docs", "/cyber/pentest-reports")],
    "cyber_manager": [("app_docs", "/cyber/soc-playbooks"), ("app_docs", "/cyber/pentest-reports")],
    "helpdesk": [("app_docs", "/it/tickets")],
    "sysadmin": [("app_docs", "/it/tickets"), ("app_docs", "/it/admin")],
    "partner": [("app_docs", "/partners/strategy")],
}

CLIENTS = [f"c{i:02d}" for i in range(1, 21)]


def client_docs(client):
    """Each client folder holds 5 workpapers and 3 reports."""
    return [("app_docs", f"/clients/{client}/workpapers/{i}") for i in range(1, 6)] + \
           [("app_docs", f"/clients/{client}/reports/{i}") for i in range(1, 4)]


def allowed_resources(department, role, clients):
    """Everything this user may open. Anything else must return 403."""
    allowed = COMMON + [("app_docs", f"/templates/{department}")] + ROLE_EXTRA.get(role, [])
    if role in MANAGERS:
        allowed += [("app_hr", "/team/approvals"), ("app_docs", f"/team/{department}/reports")]
    for client in clients:
        allowed += client_docs(client)
    return allowed


def all_resources():
    """Every resource that exists in the two applications."""
    found = set()
    for department, roles in STAFF.items():
        for role in roles:
            found.update(allowed_resources(department, role, CLIENTS))
    return sorted(found)


def make_users(rng):
    """Create the 80 users, their client assignments and their habits."""
    users = []
    for department, roles in STAFF.items():
        for role, count in roles.items():
            for _ in range(count):
                clients = []
                if department in CLIENT_FACING:
                    low, high = (4, 6) if role in MANAGERS else (2, 4)
                    n = int(rng.integers(low, high + 1))
                    clients = sorted(str(c) for c in rng.choice(CLIENTS, size=n, replace=False))
                allowed = allowed_resources(department, role, clients)
                # habit = the 40-70% of their rights that this person really uses
                size = int(len(allowed) * rng.uniform(0.4, 0.7))
                habit = [allowed[i] for i in sorted(rng.choice(len(allowed), size=size, replace=False))]
                users.append({"user": f"u{len(users) + 1:03d}", "department": department, "role": role,
                              "clients": clients, "allowed": allowed, "habit": habit})
    return users


def pseudo(value):
    """Same input gives the same token; it cannot be recomputed without the secret."""
    return hmac.new(SECRET, value.encode(), hashlib.sha256).hexdigest()[:16]


def pick(rng, items):
    return items[int(rng.integers(len(items)))]


def normal_requests(rng, user, resources):
    """Mostly habits, sometimes another allowed page, rarely a refused one."""
    other = [r for r in user["allowed"] if r not in user["habit"]]
    refused = [r for r in resources if r not in user["allowed"]]
    requests = []
    for _ in range(3 + int(rng.poisson(6))):
        draw = rng.random()
        if draw < P_HABIT:
            requests.append(pick(rng, user["habit"]))
        elif draw < P_HABIT + P_OTHER_ALLOWED:
            requests.append(pick(rng, other))
        else:
            requests.append(pick(rng, refused))
    return requests


def shift_of(rng, user, run_id):
    """SOC analysts cover 24 hours on a weekly rotation; pentesters sometimes test in the evening."""
    if user["role"] == "soc_analyst":
        return list(SHIFTS)[(int(user["user"][1:]) + (run_id - 1) // 7) % 3]
    if user["role"] == "pentester" and rng.random() < P_PENTEST_EVENING:
        return "evening"
    return "day"


def apply_change(rng, user, scenario):
    """Give a user new rights (one more client, or a promotion). Returns the newly allowed pages."""
    before = set(user["allowed"])
    free = [c for c in CLIENTS if c not in user["clients"]]
    extra = 1
    if scenario == "promotion":
        user["role"] = PROMOTIONS[user["role"]]
        extra = max(1, int(rng.integers(4, 7)) - len(user["clients"]))
    user["clients"] = sorted(user["clients"] + [str(c) for c in rng.choice(free, size=extra, replace=False)])
    user["allowed"] = allowed_resources(user["department"], user["role"], user["clients"])
    new = [r for r in user["allowed"] if r not in before]
    kept = rng.choice(len(new), size=max(1, int(len(new) * 0.6)), replace=False)
    user["habit"] = user["habit"] + [new[i] for i in sorted(kept)]  # part of the new pages becomes habit
    return new


def novelty_requests(rng, user, resources, new):
    requests = [pick(rng, new) if rng.random() < P_NEW_PAGE else r for r in normal_requests(rng, user, resources)]
    requests[int(rng.integers(len(requests)))] = pick(rng, new)  # at least one new page
    return requests


def stolen_requests(rng, user):
    """A loud intruder explores: half sensitive pages, half whatever the account can open."""
    return [pick(rng, SENSITIVE) if rng.random() < 0.5 else pick(rng, user["allowed"])
            for _ in range(int(rng.integers(8, 21)))]


def insider_requests(rng, user, resources):
    """Usual work mixed with attempts on files of clients the user is not assigned to."""
    walled = [d for c in CLIENTS if c not in user["clients"] for d in client_docs(c)]
    share = rng.uniform(0.3, 0.5)
    return [pick(rng, walled) if rng.random() < share else r for r in normal_requests(rng, user, resources)]


def mass_requests(rng, user):
    """Open everything the user may open, again and again if needed."""
    order = [user["allowed"][i] for i in rng.permutation(len(user["allowed"]))]
    n = int(rng.integers(40, 101))
    return (order * (n // len(order) + 1))[:n]


def plan_stories(rng, users, runs):
    """Decide in advance who changes role or client, and which (day, user) pairs are unusual."""
    facing = [i for i, u in enumerate(users) if u["clients"]]
    staff = [i for i in facing if users[i]["role"] in PROMOTIONS]
    promoted = [int(i) for i in rng.choice(staff, size=N_PROMOTION, replace=False)]
    others = [i for i in facing if i not in promoted]
    moved = [int(i) for i in rng.choice(others, size=N_NEW_CLIENT, replace=False)]
    changes = {i: (int(rng.integers(2, max(3, runs - 3))), name)
               for name, group in (("promotion", promoted), ("new_client", moved)) for i in group}
    train_end, val_end = int(runs * TRAIN_SHARE), int(runs * (TRAIN_SHARE + VAL_SHARE))
    unusual = {}
    for first, last in ((train_end + 1, val_end), (val_end + 1, runs)):
        for story in ("stolen_account", "curious_insider", "mass_collection"):
            done = 0
            while done < N_PER_STORY:
                run_id = int(rng.integers(first, last + 1))
                i = int(rng.integers(len(users))) if story == "stolen_account" else pick(rng, facing)
                if (run_id, i) in unusual:
                    continue
                careful = story == "stolen_account" and done < N_CAREFUL
                unusual[(run_id, i)] = story + "_careful" if careful else story
                done += 1
    return changes, unusual


def make_session(rng, run_id, user, session_key, requests, window, gap=60, failures=None, p_off=P_OFF_HOURS):
    """Turn a list of requested resources into timestamped IdP and application events."""
    name = pseudo(user["user"])
    client = requests[0][0]
    start, end = window
    if rng.random() < p_off:  # anywhere in the rest of the 24 h, half an hour clear of the shift
        start, end = end + timedelta(minutes=30), start + timedelta(hours=23.5)
    now = start + timedelta(seconds=int(rng.integers(int((end - start).total_seconds()))))
    idp, app = [], []
    if failures is None:  # an ordinary mistyped password
        failures = int(rng.integers(1, 3)) if rng.random() < P_MISTYPE else 0
    for _ in range(failures):  # failed logins have no session yet
        idp.append((run_id, now, "LOGIN_ERROR", name, "", client, "invalid_user_credentials"))
        now += timedelta(seconds=int(rng.integers(5, 60)))
    idp.append((run_id, now, "LOGIN", name, session_key, client, ""))
    for application, path in requests:
        now += timedelta(seconds=1 + int(rng.exponential(gap)))
        status = 200 if (application, path) in user["allowed"] else 403
        app.append((run_id, now, application, name, session_key, path, "view", status))
    if rng.random() < P_LOGOUT:  # some people close the browser without logging out
        now += timedelta(seconds=1 + int(rng.exponential(60)))
        idp.append((run_id, now, "LOGOUT", name, session_key, client, ""))
    return idp, app


def generate(seed=1, runs=60):
    """One run is one day. Returns four tables: IdP events, app events, labels, shift schedule."""
    rng = np.random.default_rng(seed)
    users = make_users(rng)
    resources = all_resources()
    changes, unusual = plan_stories(rng, users, runs)
    idp, app, labels, schedule = [], [], [], []
    novelty = {}  # user index -> [scenario, new pages, sessions still labelled]

    def add(run_id, user, key, requests, window, scenario, label, **how):
        i, a = make_session(rng, run_id, user, key, requests, window, **how)
        idp.extend(i)
        app.extend(a)
        labels.append((run_id, key, scenario, label))

    for run_id in range(1, runs + 1):
        midnight = FIRST_DAY + timedelta(days=run_id - 1)
        for n, user in enumerate(users):
            if n in changes and changes[n][0] == run_id:
                novelty[n] = [changes[n][1], apply_change(rng, user, changes[n][1]), NOVELTY_SESSIONS]
            shift = shift_of(rng, user, run_id)  # planned in advance, whether or not the user connects
            window = tuple(midnight + timedelta(hours=h) for h in SHIFTS[shift])
            schedule.append((run_id, pseudo(user["user"]), shift, *window))
            works = rng.random() < P_WORKS  # not everyone works with the apps every day
            story = unusual.get((run_id, n), "")
            key = pseudo(f"{seed}-{run_id}-{user['user']}")
            if story == "curious_insider":  # the user's own session of that day
                add(run_id, user, key, insider_requests(rng, user, resources), window, story, "atypical")
            elif story == "mass_collection":
                add(run_id, user, key, mass_requests(rng, user), window, story, "atypical", gap=4)
            elif works and n in novelty and novelty[n][2] > 0:
                novelty[n][2] -= 1
                add(run_id, user, key, novelty_requests(rng, user, resources, novelty[n][1]), window,
                    novelty[n][0], "legit_novelty")
            elif works:
                add(run_id, user, key, normal_requests(rng, user, resources), window, "normal", "normal")
            if story.startswith("stolen"):  # someone else, in addition to whatever the victim does
                other = pseudo(f"{seed}-{run_id}-{user['user']}-x")
                if story == "stolen_account_careful":
                    pages = [pick(rng, user["habit"]) for _ in range(3 + int(rng.poisson(6)))]
                    add(run_id, user, other, pages, window, story, "atypical", failures=0, p_off=P_STOLEN_OFF)
                else:
                    fails = int(rng.integers(2, 6)) if rng.random() < P_STOLEN_FAIL else 0
                    add(run_id, user, other, stolen_requests(rng, user), window, story, "atypical",
                        failures=fails, p_off=P_STOLEN_OFF)
    return (pd.DataFrame(idp, columns=IDP_COLUMNS).sort_values(["time", "user"], ignore_index=True),
            pd.DataFrame(app, columns=APP_COLUMNS).sort_values(["time", "user"], ignore_index=True),
            pd.DataFrame(labels, columns=LABEL_COLUMNS),
            pd.DataFrame(schedule, columns=SCHEDULE_COLUMNS))


def save(tables, root):
    """Raw inputs (events, schedule) and labels go to separate folders."""
    root = pathlib.Path(root)
    for table, name in zip(tables, ("raw/idp_events.csv", "raw/app_events.csv", "labels/labels.csv", "raw/schedule.csv")):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(root / name, index=False)


def check_sessions():
    idp, app, labels, schedule = generate(seed=1, runs=20)
    for table, again in zip((idp, app, labels, schedule), generate(seed=1, runs=20)):
        assert table.equals(again), "same seed must give identical tables"
    assert not {"label", "scenario"} & (set(idp.columns) | set(app.columns)), "labels leaked into raw data"
    keys = set(labels.session_key)
    assert len(keys) == len(labels) and set(app.session_key) == keys
    assert set(idp.session_key) - {""} == keys
    login = idp[idp.type == "LOGIN"].set_index("session_key").time
    assert (app.time > app.session_key.map(login)).all(), "request before login"
    assert (idp[idp.type == "LOGIN_ERROR"].session_key == "").all()
    users = {pseudo(u["user"]): u for u in make_users(np.random.default_rng(1))}  # rights before any change
    info = labels.set_index("session_key")
    kind = app.session_key.map(info.label)
    normal = app[kind == "normal"]
    assert 0.01 < (normal.status == 403).mean() < 0.03, "refused share should be about 2%"
    changed = set(app[kind == "legit_novelty"].user)
    stable = normal[~normal.user.isin(changed)]
    habit = stable.apply(lambda r: (r.app, r.resource) in users[r.user]["habit"], axis=1).mean()
    assert 0.83 < habit < 0.87, "habit share should be about 85%"
    logins = idp[idp.type == "LOGIN"]
    soc = logins.user.map(lambda name: users[name]["role"] == "soc_analyst")
    assert ((logins[soc].time.dt.hour < 8) | (logins[soc].time.dt.hour >= 19)).any(), "SOC never works nights"
    security = logins.user.map(lambda name: users[name]["role"] in {"soc_analyst", "pentester"})
    office = logins[~security & (logins.session_key.map(info.label) == "normal")]
    assert office.time.dt.hour.between(8, 18).mean() > 0.94, "office staff mostly in office hours"
    assert len(schedule) == 80 * 20 and not schedule.duplicated(["run_id", "user"]).any()

    # unusual sessions: only after the training days, in the planned numbers
    odd = labels[labels.label == "atypical"]
    assert odd.run_id.min() > 12, "unusual session inside the training days"
    for period in (odd[odd.run_id <= 16], odd[odd.run_id > 16]):
        found = period.scenario.value_counts().to_dict()
        assert found == {"stolen_account": N_PER_STORY - N_CAREFUL, "stolen_account_careful": N_CAREFUL,
                         "curious_insider": N_PER_STORY, "mass_collection": N_PER_STORY}, found
    stats = app.assign(refused=app.status == 403).groupby("session_key").refused.agg(["size", "mean"])
    stats = stats.join(info.scenario)
    by = {name: group for name, group in stats.groupby("scenario")}
    assert by["mass_collection"]["size"].min() >= 40 and by["mass_collection"]["mean"].max() == 0
    assert by["stolen_account_careful"]["mean"].max() == 0
    assert 0.35 < by["stolen_account"]["mean"].mean() < 0.65, "loud intruder refusals"
    assert 0.30 < by["curious_insider"]["mean"].mean() < 0.50, "insider refusals"
    for name in ("new_client", "promotion"):
        assert by[name]["mean"].mean() < 0.05, name
    new = app[(kind == "legit_novelty") & (app.status == 200)]
    fresh = new[new.apply(lambda r: (r.app, r.resource) not in users[r.user]["allowed"], axis=1)]
    assert set(fresh.session_key) == set(labels[labels.label == "legit_novelty"].session_key)
    print(f"OK: {len(labels)} sessions, {len(idp)} IdP events, {len(app)} requests in 20 runs")
    print(labels.scenario.value_counts().to_string())


def self_check():
    users = make_users(np.random.default_rng(1))
    assert len(users) == 80 and len({u["user"] for u in users}) == 80
    assert users == make_users(np.random.default_rng(1)), "same seed must give the same users"
    for u in users:
        assert u["habit"] and set(u["habit"]) <= set(u["allowed"])
        if ("app_hr", "/hr/salaries") in u["allowed"]:
            assert u["role"] in {"hr_manager", "finance_manager"}
        for _, path in u["allowed"]:
            if path.startswith("/clients/"):
                assert path.split("/")[2] in u["clients"], "client wall broken"
    print(f"OK: {len(users)} users, {len(all_resources())} resources")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--runs", type=int, default=60)
    args = parser.parse_args()
    self_check()
    check_sessions()
    save(generate(args.seed, args.runs), pathlib.Path(__file__).resolve().parents[1] / "data")
