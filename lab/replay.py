"""Play the company's days against the real lab: every login and page goes through Keycloak and the apps.

src/synth.py decides who does what and when. Here each planned step becomes a real HTTP request, with the
clock accelerated (--speed 720: one day lasts two minutes). The logs are written by Keycloak and the apps.
"""
import argparse
import html
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import DefaultCookiePolicy

import numpy as np
import pandas as pd
import requests

from config import APPS, DATA, RUNS, SEED, user_password
import synth  # found through the path that config adds
from keycloak_admin import Admin, change_rights, reset_realm


def make_plan(seed=SEED, runs=RUNS):
    """Sessions with their steps, the administrator's changes, and the planned shifts."""
    rng = np.random.default_rng(seed)
    users = synth.make_users(rng)
    names = {synth.pseudo(u["user"]): u["user"] for u in users}
    days, _ = synth.plan_stories(rng, users, runs)

    # generate() applies role and client changes internally: listen to them, without editing the Phase 1 code
    changes, original = [], synth.apply_change

    def listen(rng, user, scenario):
        old_role = user["role"]
        new = original(rng, user, scenario)
        day = days[int(user["user"][1:]) - 1][0]
        changes.append({"time": synth.FIRST_DAY + pd.Timedelta(days=day - 1), "username": user["user"],
                        "old_role": old_role, "role": user["role"], "department": user["department"],
                        "clients": list(user["clients"])})
        return new

    synth.apply_change = listen
    try:
        idp, app, labels, schedule = synth.generate(seed, runs)
    finally:
        synth.apply_change = original

    # a failed login has no session: give it to the same user's next login, as profiles.py does
    logins = idp[idp.type == "LOGIN"]
    errors = pd.merge_asof(idp[idp.type == "LOGIN_ERROR"].drop(columns="session_key"),
                           logins[["time", "user", "session_key"]], on="time", by="user", direction="forward")
    steps = pd.concat([errors, idp[idp.type != "LOGIN_ERROR"], app.assign(type="PAGE", client_id=app.app)])
    order = {"LOGIN_ERROR": 0, "LOGIN": 1, "PAGE": 2, "LOGOUT": 3}
    steps = steps.assign(order=steps.type.map(order)).sort_values(["time", "order"], kind="stable")
    info = labels.set_index("session_key")
    sessions = []
    for key, group in steps.groupby("session_key"):
        sessions.append({"plan_key": key, "username": names[group.user.iloc[0]], "start": group.time.iloc[0],
                         "run_id": int(info.run_id[key]), "scenario": info.scenario[key], "label": info.label[key],
                         "steps": list(group[["time", "type", "client_id", "resource", "status"]].itertuples(index=False))})
    return sorted(sessions, key=lambda s: s["start"]), changes, schedule


class LoopbackCookies(DefaultCookiePolicy):
    """Real browsers send Secure cookies to 127.0.0.1 over http; Python does not, so the flag is dropped."""

    def set_ok(self, cookie, request):
        accepted = super().set_ok(cookie, request)
        cookie.secure = False
        return accepted


class Browser:
    """A user's browser: keeps cookies and fills in Keycloak's login form."""

    def __init__(self):
        self.http = requests.Session()
        self.http.trust_env = False
        self.http.cookies.set_policy(LoopbackCookies(secure_protocols=("https", "wss", "http")))

    def get(self, url):
        return self.http.get(url, timeout=60)

    def submit(self, page, username, password):
        form = re.search(r'<form[^>]*id="kc-form-login"[^>]*action="([^"]+)"', page.text)
        if not form:
            raise RuntimeError(f"no login form at {page.url.split('?')[0]} ({page.status_code})")
        return self.http.post(html.unescape(form.group(1)), timeout=60,
                              data={"username": username, "password": password})


def play(session, sleep_until):
    """Returns the real session ID and the pages whose status differs from the plan."""
    browser, wrong, name = Browser(), [], session["username"]
    page = browser.get(APPS[session["steps"][0].client_id] + "/login")
    sid = None
    for step in session["steps"]:
        sleep_until(step.time)
        base = APPS[step.client_id]
        if step.type == "LOGIN_ERROR":
            page = browser.submit(page, name, "wrong-" + user_password(name))
        elif step.type == "LOGIN":
            browser.submit(page, name, user_password(name))
            who = browser.get(base + "/whoami").json()
            if who["user"] != name:
                raise RuntimeError(f"login of {name} failed")
            sid = who["sid"]
        elif step.type == "PAGE":
            status = browser.get(base + step.resource).status_code
            if status != int(step.status):
                wrong.append((step.client_id, step.resource, int(step.status), status))
        else:
            browser.get(base + "/logout")
    return sid, wrong


def replay(sessions, changes, speed, workers=64):
    admin, lock, results = Admin(), threading.Lock(), []
    first = min(s["start"] for s in sessions)
    origin = time.time() + 3
    lateness = []

    def sleep_until(moment):
        delay = origin + (moment - first).total_seconds() / speed - time.time()
        if delay > 0:
            time.sleep(delay)
        else:
            lateness.append(-delay)

    def work(session):
        row = {k: session[k] for k in ("plan_key", "run_id", "scenario", "label")}
        try:
            sid, wrong = play(session, sleep_until)
            row.update(session_key=synth.pseudo(sid), wrong=wrong)
        except Exception as problem:  # one broken session must not stop the others; it is reported at the end
            row.update(error=f"{type(problem).__name__}: {problem}")
        with lock:
            results.append(row)

    agenda = sorted([(c["time"], 0, c) for c in changes] + [(s["start"], 1, s) for s in sessions], key=lambda a: a[:2])
    day = None
    with ThreadPoolExecutor(workers) as pool:
        for moment, kind, item in agenda:
            sleep_until(max(moment, first))
            if moment.date() != day:
                day = moment.date()
                print(f"{time.strftime('%H:%M:%S')} lab day {(day - synth.FIRST_DAY.date()).days + 1}, "
                      f"{len(results)} sessions done", flush=True)
            if kind == 0:
                change_rights(admin, *(item[k] for k in ("username", "old_role", "role", "department", "clients")))
            else:
                pool.submit(work, item)
    clock = {"origin": origin, "first": first.isoformat(), "speed": speed}
    return results, clock, lateness


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--speed", type=float, default=720)
    parser.add_argument("--first-day", type=int, default=1, help="with --last-day: play only these days (tests)")
    parser.add_argument("--last-day", type=int, default=RUNS)
    args = parser.parse_args()
    sessions, changes, schedule = make_plan()
    part = [s for s in sessions if args.first_day <= s["run_id"] <= args.last_day]
    limit = synth.FIRST_DAY + pd.Timedelta(days=args.last_day)
    connection = Admin()
    reset_realm(connection)
    for log in (DATA / "logs").glob("app_*.jsonl"):
        log.unlink()
    results, clock, lateness = replay(part, [c for c in changes if c["time"] < limit], args.speed)
    (DATA / "replay.json").write_text(json.dumps({"clock": clock, "sessions": results}), encoding="utf-8")
    schedule.to_csv(DATA / "planned_schedule.csv", index=False)
    failed = [r for r in results if "error" in r]
    wrong = sum(len(r.get("wrong", [])) for r in results)
    late = np.array(lateness or [0.0]) * args.speed
    print(f"{len(results)} sessions played, {len(failed)} failed, {wrong} pages with an unexpected status")
    print(f"late steps: {len(lateness)}, median {np.median(late):.0f} s and 95% {np.quantile(late, .95):.0f} s of lab time")
    for row in failed[:5]:
        print("  ", row["scenario"], row["error"])
    raise SystemExit(bool(failed or wrong))
