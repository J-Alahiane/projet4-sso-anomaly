"""Feature contract shared by the team. profiles.py (next step) computes the first eight."""
import pandas as pd

FEATURES = ["n_logins", "fail_ratio", "n_apps", "n_resources", "n_requests",
            "deny_ratio", "new_resource_ratio", "duration_s", "off_shift"]
GRACE = pd.Timedelta(minutes=15)  # logging in a few minutes early or late is not off shift


def off_shift(idp, schedule):
    """1 if a session's first LOGIN is outside the user's planned shift for that run, else 0."""
    logins = idp[idp.type == "LOGIN"].sort_values("time").drop_duplicates("session_key")
    logins = logins.merge(schedule, on=["run_id", "user"], how="left", validate="many_to_one")
    assert logins.shift_start.notna().all(), "login without a schedule row"
    outside = (logins.time < logins.shift_start - GRACE) | (logins.time > logins.shift_end + GRACE)
    return pd.Series(outside.astype(int).to_numpy(), index=logins.session_key.to_numpy(), name="off_shift")


def check_off_shift():
    t = pd.Timestamp
    schedule = pd.DataFrame([(1, "a", t("2026-12-07 08:00"), t("2026-12-07 18:00")),
                             (1, "soc", t("2026-12-07 18:00"), t("2026-12-08 02:00"))],
                            columns=["run_id", "user", "shift_start", "shift_end"])
    cases = [("in", "a", "2026-12-07 09:00", 0), ("grace", "a", "2026-12-07 07:50", 0),
             ("early", "a", "2026-12-07 07:00", 1), ("night", "a", "2026-12-08 03:00", 1),
             ("soc_after_midnight", "soc", "2026-12-08 01:00", 0), ("soc_morning", "soc", "2026-12-07 10:00", 1)]
    idp = pd.DataFrame([(1, t(time), "LOGIN", user, key) for key, user, time, _ in cases],
                       columns=["run_id", "time", "type", "user", "session_key"])
    result = off_shift(idp, schedule)
    for key, _, _, expected in cases:
        assert result[key] == expected, key
    print(f"OK: off_shift, {len(FEATURES)} features in the contract")


if __name__ == "__main__":
    check_off_shift()
