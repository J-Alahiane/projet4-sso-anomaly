"""Complementary experiments of the report. The main results stay those of src/evaluate.py.

Run from the repository root: python report/experiments.py
Same splits, scaling, threshold rule and metrics as src/evaluate.py. Nothing here is tuned: the settings are the
frozen ones of the main runs, or library defaults for the reference methods.
"""
import os

os.environ.update(TF_CPP_MIN_LOG_LEVEL="3", TF_ENABLE_ONEDNN_OPTS="0", OMP_NUM_THREADS="1",
                  TF_NUM_INTRAOP_THREADS="1", TF_NUM_INTEROP_THREADS="1")
import json
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
from split import load_splits  # noqa: E402

OUT, SYNTH, LAB = ROOT / "results" / "report", ROOT / "data" / "report", ROOT / "data" / "lab"
SEEDS, COMPANIES = range(5), range(101, 111)
CONFIG = {"phase1": json.loads((ROOT / "results/experiment_config.json").read_text()),
          "lab": json.loads((ROOT / "results/phase2/experiment_config.json").read_text())}
WITHOUT = {"off_shift": ["off_shift"], "deny_ratio": ["deny_ratio"], "new_resource_ratio": ["new_resource_ratio"],
           "volume": ["n_resources", "n_requests", "duration_s"]}


def folder(dataset):
    return LAB if dataset == "lab" else SYNTH / dataset


def make_company(name, seed):
    from profiles import build_profiles, load
    from synth import generate, save
    path = folder(name)
    if not (path / "processed" / "profiles.csv").exists():
        save(generate(seed, 60), path)
        (path / "processed").mkdir(exist_ok=True)
        build_profiles(*load(path)).to_csv(path / "processed" / "profiles.csv", index=False)
    return name


class Distance:
    """Naive rule: the largest absolute standardised value of the session."""
    def fit(self, X):
        return self

    def score(self, X):
        return np.abs(X).max(axis=1)


class PCAError:
    """Linear counterpart of the autoencoder: same latent size, squared reconstruction error."""
    def fit(self, X):
        from sklearn.decomposition import PCA
        self.model = PCA(n_components=3).fit(X)
        return self

    def score(self, X):
        return np.mean((X - self.model.inverse_transform(self.model.transform(X))) ** 2, axis=1)


class Sklearn:
    def __init__(self, model):
        self.model = model

    def fit(self, X):
        self.model.fit(X)
        return self

    def score(self, X):
        return -self.model.score_samples(X)


def build(kind, dataset, features, seed):
    config = CONFIG["lab" if dataset == "lab" else "phase1"]
    if kind == "if":
        from detectors.iforest import IForestDetector
        return IForestDetector(**config["iforest"][features], random_state=seed)
    if kind == "ae":
        import keras
        from detectors.autoencoder import AutoencoderDetector
        keras.backend.clear_session()
        return AutoencoderDetector(**config["autoencoder"], seed=seed)
    if kind == "lof":
        from sklearn.neighbors import LocalOutlierFactor
        return Sklearn(LocalOutlierFactor(n_neighbors=20, novelty=True))
    if kind == "ocsvm":
        from sklearn.svm import OneClassSVM
        return Sklearn(OneClassSVM(kernel="rbf", gamma="scale", nu=0.05))
    return {"pca": PCAError, "rule": Distance}[kind]()


def job(experiment, dataset, kind, features, seed, dropped=()):
    data = load_splits(features, folder(dataset))
    keep = [i for i, name in enumerate(data["columns"]) if name not in dropped]
    detector, start = build(kind, dataset, features, seed), time.perf_counter()
    if kind == "ae":
        detector.fit(data["X_train"][:, keep], data["X_val_legit"][:, keep])
    else:
        detector.fit(data["X_train"][:, keep])
    seconds = time.perf_counter() - start
    parts = []
    for split in ("val", "test"):
        rows = data[f"meta_{split}"][["session_key", "scenario", "label"]].copy()
        rows["score"] = detector.score(data[f"X_{split}"][:, keep])
        parts.append(rows.assign(split=split))
    errors = None
    if kind == "ae" and experiment == "main":
        errors = pd.DataFrame(detector.feature_errors(data["X_test"]), columns=data["columns"])
        errors = errors.assign(scenario=data["meta_test"].scenario, dataset=dataset, seed=seed)
    epochs = len(detector.history.history["loss"]) if kind == "ae" else None
    info = dict(experiment=experiment, dataset=dataset, kind=kind, features=features, seed=seed,
                dropped="+".join(dropped))
    return pd.concat(parts).assign(**info), {**info, "fit_seconds": seconds, "epochs": epochs}, errors


def plan():
    jobs = []
    for dataset in ("phase1", "lab"):
        for features in ("baseline", "enriched"):
            jobs += [("main", dataset, kind, features, s) for kind in ("if", "ae") for s in SEEDS]
            jobs += [("main", dataset, kind, features, 0) for kind in ("pca", "lof", "ocsvm", "rule")]
        for name, dropped in WITHOUT.items():
            jobs += [(f"without_{name}", dataset, "if", "enriched", s, tuple(dropped)) for s in SEEDS]
            if dataset == "phase1":
                jobs += [(f"without_{name}", dataset, "ae", "enriched", s, tuple(dropped)) for s in SEEDS]
        jobs += [("without_n_logins", dataset, "if", "baseline", s, ("n_logins",)) for s in SEEDS]
    for company in COMPANIES:
        jobs += [("companies", f"company{company}", kind, features, 0)
                 for kind, features in (("if", "baseline"), ("if", "enriched"), ("ae", "baseline"), ("ae", "enriched"),
                                        ("pca", "enriched"), ("lof", "enriched"))]
    return jobs


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    with ProcessPoolExecutor(workers) as pool:
        for name in pool.map(make_company, ["phase1"] + [f"company{s}" for s in COMPANIES], [1, *COMPANIES]):
            print("data ready:", name, flush=True)
        jobs = sorted(plan(), key=lambda j: j[2] != "ae")  # long trainings first
        futures = {pool.submit(job, *j): j for j in jobs}
        scores, infos, errors = [], [], []
        for n, future in enumerate(as_completed(futures), 1):
            s, i, e = future.result()
            scores.append(s), infos.append(i)
            if e is not None:
                errors.append(e)
            if n % 20 == 0 or n == len(jobs):
                print(f"{time.strftime('%H:%M:%S')} {n}/{len(jobs)} runs", flush=True)
    keys = ["experiment", "dataset", "kind", "features", "seed"]
    pd.concat(scores).sort_values(keys + ["split"], kind="stable").to_csv(OUT / "scores.csv.gz", index=False)
    pd.DataFrame(infos).sort_values(keys).to_csv(OUT / "runs.csv", index=False)
    pd.concat(errors).sort_values(["dataset", "seed"], kind="stable").to_csv(OUT / "feature_errors.csv.gz", index=False)
    print("OK:", len(jobs), "runs")
