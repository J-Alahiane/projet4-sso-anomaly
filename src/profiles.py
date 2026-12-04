"""Raw events to one row per session (the model features). Never reads the labels."""
import pathlib

import pandas as pd

from features import FEATURES, off_shift

FAIL_WINDOW = pd.Timedelta(minutes=15)  # a failed login belongs to the user's next login within this time
WARMUP_RUNS = 7                         # first days only build the history; split.py leaves them out
COLUMNS = ["run_id", "session_key", "user", "start", "warmup"] + FEATURES + ["idp_duration_s"]


def load(root):
    """Read the raw files of a data folder. Pseudonyms are text, even when they look like numbers."""
    raw = pathlib.Path(root) / "raw"
    text = {"user": str, "session_key": str}
    return (pd.read_csv(raw / "idp_events.csv", dtype=text, parse_dates=["time"]),
            pd.read_csv(raw / "app_events.csv", dtype=text, parse_dates=["time"]),
            pd.read_csv(raw / "schedule.csv", dtype={"user": str}, parse_dates=["shift_start", "shift_end"]))


def build_profiles(idp, app, schedule):
    logins = idp[idp.type == "LOGIN"].sort_values("time", kind="stable")
    first = logins.drop_duplicates("session_key").set_index("session_key")
    table = pd.DataFrame({"run_id": first.run_id, "user": first.user, "start": first.time})
    assert app.session_key.isin(table.index).all(), "requests of a session that has no LOGIN"
    table["warmup"] = table.run_id <= WARMUP_RUNS
    table["n_logins"] = logins.groupby("session_key").size()

    errors = idp[idp.type == "LOGIN_ERROR"][["time", "user"]].sort_values("time", kind="stable")
    owner = pd.merge_asof(errors, logins[["time", "user", "session_key"]], on="time", by="user",
                          direction="forward", tolerance=FAIL_WINDOW)
    fails = owner.groupby("session_key").size().reindex(table.index, fill_value=0)
    table["fail_ratio"] = fails / (fails + table.n_logins)

    requests = app.assign(denied=app.status.isin([401, 403])).groupby("session_key")
    pages = app[["session_key", "user", "app", "resource"]].drop_duplicates()
    table["n_apps"] = requests.app.nunique()
    table["n_resources"] = pages.groupby("session_key").size()
    table["n_requests"] = requests.size()
    table["deny_ratio"] = requests.denied.mean()

    # new = never opened successfully by this user before this session started; only the past is used
    first_ok = app[app.status == 200].groupby(["user", "app", "resource"]).time.min().rename("first_ok")
    pages = pages.join(first_ok, on=["user", "app", "resource"]).join(table.start, on="session_key")
    pages["new"] = ~(pages.first_ok < pages.start)
    table["new_resource_ratio"] = pages.groupby("session_key").new.mean()

    idp_end = idp.dropna(subset=["session_key"]).query("session_key != ''").groupby("session_key").time.max()
    app_end = requests.time.max()
    end = pd.concat([idp_end, app_end], axis=1).max(axis=1)
    table["duration_s"] = (end - table.start).dt.total_seconds()
    table["idp_duration_s"] = (idp_end - table.start).dt.total_seconds()
    table["off_shift"] = off_shift(idp, schedule)

    table = table.fillna({name: 0 for name in FEATURES})  # a session without any request
    table = table.reset_index().sort_values(["start", "session_key"], ignore_index=True)
    return table[COLUMNS]


def check_profiles():
    """Hand-written sessions with known values, and proof that the future is never used."""
    t = pd.Timestamp
    idp = pd.DataFrame(
        [(1, t("2026-12-07 08:00"), "LOGIN_ERROR", "u", ""),     # more than 15 minutes before: ignored
         (1, t("2026-12-07 08:58"), "LOGIN_ERROR", "u", ""),
         (1, t("2026-12-07 08:59"), "LOGIN_ERROR", "u", ""),
         (1, t("2026-12-07 09:00"), "LOGIN", "u", "A"),
         (1, t("2026-12-07 09:10"), "LOGOUT", "u", "A"),
         (1, t("2026-12-07 10:00"), "LOGIN", "v", "V"),
         (2, t("2026-12-08 20:00"), "LOGIN", "u", "B"),
         (3, t("2026-12-09 09:00"), "LOGIN", "u", "C")],
        columns=["run_id", "time", "type", "user", "session_key"])
    app = pd.DataFrame(
        [(t("2026-12-07 09:01"), "hr", "u", "A", "/p", 200), (t("2026-12-07 09:02"), "hr", "u", "A", "/s", 403),
         (t("2026-12-07 09:05"), "docs", "u", "A", "/x", 200), (t("2026-12-07 10:01"), "docs", "v", "V", "/y", 200),
         (t("2026-12-08 20:01"), "hr", "u", "B", "/p", 200), (t("2026-12-08 20:02"), "hr", "u", "B", "/s", 403),
         (t("2026-12-08 20:03"), "docs", "u", "B", "/y", 200), (t("2026-12-08 20:04"), "docs", "u", "B", "/y", 200),
         (t("2026-12-09 09:01"), "docs", "u", "C", "/y", 200)],
        columns=["time", "app", "user", "session_key", "resource", "status"])
    schedule = pd.DataFrame([(run, user, t(f"2026-12-0{6 + run} 08:00"), t(f"2026-12-0{6 + run} 18:00"))
                             for run in (1, 2, 3) for user in ("u", "v")],
                            columns=["run_id", "user", "shift_start", "shift_end"])
    rows = build_profiles(idp, app, schedule).set_index("session_key")
    #            logins fail  apps res req deny  new  duration off idp_duration
    expected = {"A": [1, 2 / 3, 2, 3, 3, 1 / 3, 1.0, 600, 0, 600],
                "B": [1, 0, 2, 3, 4, 0.25, 2 / 3, 240, 1, 0],   # /p seen; /s only refused and /y only by v: new
                "C": [1, 0, 1, 1, 1, 0, 0.0, 60, 0, 0]}
    for key, values in expected.items():
        for name, value in zip(FEATURES + ["idp_duration_s"], values):
            assert abs(rows.loc[key, name] - value) < 1e-9, (key, name, rows.loc[key, name], value)
    past = idp[idp.session_key != "C"], app[app.session_key != "C"]
    before = build_profiles(*past, schedule).set_index("session_key")
    assert before.equals(rows.loc[before.index]), "a later session changed an earlier row"
    print(f"OK: profiles, {len(rows)} hand-written sessions match; later sessions change nothing")


if __name__ == "__main__":
    check_profiles()
    data = pathlib.Path(__file__).resolve().parents[1] / "data"
    (data / "processed").mkdir(parents=True, exist_ok=True)
    build_profiles(*load(data)).to_csv(data / "processed" / "profiles.csv", index=False)
