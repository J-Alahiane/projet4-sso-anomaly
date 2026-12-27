"""Turn the logs of Keycloak and of the two applications into the raw files of Phase 1, then build profiles."""
import json

import pandas as pd

from config import DATA, RUNS
from keycloak_admin import Admin, fetch_events
from profiles import build_profiles, check_profiles, load
from synth import APP_COLUMNS, FIRST_DAY, IDP_COLUMNS, LABEL_COLUMNS, pseudo, save


def lab_time(seconds, clock):
    """Real seconds back to the accelerated clock of the company."""
    elapsed = pd.to_timedelta((pd.Series(seconds, dtype=float) - clock["origin"]) * clock["speed"], unit="s")
    return (pd.Timestamp(clock["first"]) + elapsed).dt.floor("s")


def idp_table(events, clock, runs):
    rows = pd.DataFrame([{"real": e["time"] / 1000, "type": e["type"],
                          "user": pseudo(e["details"]["username"]) if "username" in e.get("details", {}) else None,
                          "session_key": pseudo(e["sessionId"]) if e.get("sessionId") else "",
                          "client_id": e.get("clientId") or "", "error": e.get("error") or ""} for e in events])
    rows["time"] = lab_time(rows.real, clock)
    rows.loc[rows.type == "LOGIN_ERROR", "session_key"] = ""  # no session exists after a refused password
    owner = rows[(rows.type == "LOGIN") & rows.user.notna()].drop_duplicates("session_key").set_index("session_key").user
    rows["user"] = rows.user.fillna(rows.session_key.map(owner))  # a LOGOUT event does not carry the username
    assert rows.user.notna().all(), "event without a user"
    day = (rows.time - FIRST_DAY).dt.days + 1
    rows["run_id"] = rows.session_key.map(runs).fillna(day).astype(int)  # a night shift belongs to the day it started
    return rows.sort_values(["time", "user"], ignore_index=True)[IDP_COLUMNS]


def app_table(lines, clock, runs):
    rows = pd.DataFrame(lines)
    rows["time"] = lab_time(rows.time, clock)
    rows["run_id"] = rows.session_key.map(runs)
    return rows.sort_values(["time", "user"], ignore_index=True)[APP_COLUMNS]


if __name__ == "__main__":
    check_profiles()
    played = json.loads((DATA / "replay.json").read_text(encoding="utf-8"))
    clock = played["clock"]
    labels = pd.DataFrame([s for s in played["sessions"] if "error" not in s])
    runs = labels.set_index("session_key").run_id
    events = [e for e in fetch_events(Admin()) if e["time"] / 1000 >= clock["origin"] - 1]
    lines = [json.loads(line) for name in ("app_hr", "app_docs")
             for line in (DATA / "logs" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]
    idp = idp_table(events, clock, runs)
    app = app_table([line for line in lines if line["session_key"] in runs.index], clock, runs)
    logged_in = set(idp[idp.type == "LOGIN"].session_key)
    assert set(labels.session_key) <= logged_in and set(app.session_key) <= logged_in, "session without a LOGIN event"
    schedule = pd.read_csv(DATA / "planned_schedule.csv", dtype={"user": str})
    idp = idp[idp.session_key.isin(runs.index) | (idp.type == "LOGIN_ERROR")]
    assert idp.run_id.max() <= RUNS + 1
    save((idp, app, labels[LABEL_COLUMNS], schedule), DATA)
    (DATA / "processed").mkdir(exist_ok=True)
    profiles = build_profiles(*load(DATA))
    profiles.to_csv(DATA / "processed" / "profiles.csv", index=False)
    print(f"OK: {len(profiles)} sessions, {len(idp)} Keycloak events, {len(app)} page requests")
    print(idp.type.value_counts().to_string())
    print(profiles.merge(labels[["session_key", "scenario"]], on="session_key").groupby("scenario")[
        ["n_logins", "fail_ratio", "n_resources", "n_requests", "deny_ratio", "new_resource_ratio", "duration_s",
         "off_shift"]].mean().round(2).to_string())
