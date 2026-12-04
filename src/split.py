"""Session table to the arrays the detectors use. Split by whole runs; the scaler learns from train only."""
import json
import pathlib

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from features import FEATURES
from profiles import WARMUP_RUNS
from synth import TRAIN_SHARE, VAL_SHARE

FEATURE_SETS = {"baseline": ["n_logins", "fail_ratio", "idp_duration_s"], "enriched": FEATURES}
LOG = ["n_resources", "n_requests", "duration_s", "idp_duration_s"]  # long tails: log(1 + x)
UNSCALED = ["off_shift"]  # a rare 0/1 flag; standardised, a 1 would become about 5.7
LEGIT = ["normal", "legit_novelty"]
META = ["session_key", "run_id", "user", "scenario", "label"]


def split_runs(runs):
    """Whole days in time order: warm-up, train, validation, test."""
    train_end, val_end = int(runs * TRAIN_SHARE), int(runs * (TRAIN_SHARE + VAL_SHARE))
    assert WARMUP_RUNS < train_end < val_end < runs, "too few runs to split"
    bounds = {"warmup": (1, WARMUP_RUNS), "train": (WARMUP_RUNS + 1, train_end),
              "val": (train_end + 1, val_end), "test": (val_end + 1, runs)}
    return {name: list(range(first, last + 1)) for name, (first, last) in bounds.items()}


def prepare(profiles, labels, feature_set="enriched"):
    """Labels only choose the legitimate rows and fill the meta tables; they are never a model input."""
    columns = FEATURE_SETS[feature_set]
    scaled = [c for c in columns if c not in UNSCALED]
    days = split_runs(int(profiles.run_id.max()))
    table = profiles.merge(labels[["session_key", "scenario", "label"]], on="session_key", how="left",
                           validate="one_to_one")
    table[["scenario", "label"]] = table[["scenario", "label"]].fillna("unlabeled")
    train, val, test = (table[table.run_id.isin(days[name])] for name in ("train", "val", "test"))
    train = train[train.label.isin(LEGIT)]  # unlabeled is not the same as legitimate

    def logged(rows):
        frame = rows[columns].astype(float)
        long_tail = [c for c in columns if c in LOG]
        frame[long_tail] = np.log1p(frame[long_tail])
        return frame

    scaler = StandardScaler().fit(logged(train)[scaled])

    def matrix(rows):
        frame = logged(rows)
        frame[scaled] = scaler.transform(frame[scaled])
        return frame.to_numpy()

    return {"X_train": matrix(train), "X_val": matrix(val), "X_test": matrix(test),
            "X_val_legit": matrix(val[val.label.isin(LEGIT)]),
            "meta_val": val[META].reset_index(drop=True), "meta_test": test[META].reset_index(drop=True),
            "columns": columns, "scaled": scaled, "scaler": scaler, "days": days}


def load_splits(feature_set="enriched", root=None):
    """The one function the detectors and the evaluation call. Run profiles.py first."""
    root = pathlib.Path(root) if root else pathlib.Path(__file__).resolve().parents[1] / "data"
    text = {"user": str, "session_key": str}
    profiles = pd.read_csv(root / "processed" / "profiles.csv", dtype=text)
    labels = pd.read_csv(root / "labels" / "labels.csv", dtype=text)
    return prepare(profiles, labels, feature_set)


def save_splits(root=None):
    """Record which days went where, and the fitted scalers."""
    root = pathlib.Path(root) if root else pathlib.Path(__file__).resolve().parents[1] / "data"
    data = {name: load_splits(name, root) for name in FEATURE_SETS}
    (root / "processed" / "splits.json").write_text(json.dumps(data["enriched"]["days"]), encoding="utf-8")
    # joblib files are pickles: load only a scaler.joblib you produced yourself (data/ is not committed)
    joblib.dump({name: {"columns": d["scaled"], "scaler": d["scaler"]} for name, d in data.items()},
                root / "processed" / "scaler.joblib")
    return data


def check_split():
    """20 invented days, two sessions a day, with an unusual and an unlabeled session inside train."""
    rng = np.random.default_rng(0)
    keys = [f"{run}-{k}" for run in range(1, 21) for k in (0, 1)]
    profiles = pd.DataFrame(rng.integers(1, 50, size=(40, len(FEATURES))).astype(float), columns=FEATURES)
    profiles["n_logins"] = 1.0
    profiles["off_shift"] = rng.integers(0, 2, size=40).astype(float)
    profiles["idp_duration_s"] = rng.integers(0, 900, size=40).astype(float)
    profiles["session_key"], profiles["user"] = keys, "u"
    profiles["run_id"] = [int(key.split("-")[0]) for key in keys]
    special = {"10-1": "atypical", "12-1": "legit_novelty", "14-1": "atypical"}
    labels = pd.DataFrame([(key, "x", special.get(key, "normal")) for key in keys if key != "11-1"],
                          columns=["session_key", "scenario", "label"])
    data = prepare(profiles, labels)
    days = data["days"]
    assert sum(days.values(), []) == list(range(1, 21)), "a day is missing or in two sets"
    assert [(d[0], d[-1]) for d in days.values()] == [(1, 7), (8, 12), (13, 16), (17, 20)]
    assert data["X_train"].shape == (8, 9), "train must drop the unusual and the unlabeled session"
    assert len(data["X_val"]) == len(data["meta_val"]) == 8 and len(data["X_val_legit"]) == 7
    assert len(data["X_test"]) == len(data["meta_test"]) == 8
    train = pd.DataFrame(data["X_train"], columns=FEATURES)
    for name in data["scaled"]:
        spread = 0 if name == "n_logins" else 1  # a constant feature becomes all zeros
        assert abs(train[name].mean()) < 1e-9 and abs(train[name].std(ddof=0) - spread) < 1e-9, name
    flag = data["X_val"][:, FEATURES.index("off_shift")]
    assert np.array_equal(flag, profiles[profiles.run_id.between(13, 16)].off_shift), "off_shift was changed"
    changed = profiles.copy()
    changed.loc[changed.run_id > 16, ["n_requests", "fail_ratio", "duration_s"]] *= 100
    again = prepare(changed, labels)
    assert np.array_equal(again["X_train"], data["X_train"]) and np.array_equal(again["X_val"], data["X_val"]), \
        "test days changed the scaler"
    assert prepare(profiles, labels, "baseline")["X_train"].shape == (8, 3)
    assert all(np.isfinite(data[name]).all() for name in ("X_train", "X_val", "X_test"))
    print("OK: split, days disjoint, train legitimate only, scaler from train only, both feature sets")


if __name__ == "__main__":
    check_split()
    save_splits()
