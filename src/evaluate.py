"""WP4 - SSO evaluation. Run from repository root: python -m src.evaluate --all.

Labels are used only for evaluation/calibration (and WP1 legitimate train filtering).
Higher detector score always means more anomalous. Test is never used for selection.
"""
import argparse
import itertools
import os
from importlib.metadata import version, PackageNotFoundError
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score)

# WP1 uses direct imports (from features import ...); support both launch styles.
SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
from split import FEATURE_SETS, LEGIT, load_splits  # noqa: E402
from detectors.iforest import IForestDetector  # noqa: E402

LABELS = (*LEGIT, "atypical", "unlabeled")
EXPERIMENTS = [("IF - login only", "iforest", "baseline"),
               ("IF - enriched", "iforest", "enriched"),
               ("AE - enriched", "autoencoder", "enriched")]
SEEDS = [0, 1, 2, 3, 4]


def checked(scores, labels):
    scores, labels = np.asarray(scores, dtype=float), np.asarray(labels)
    if scores.ndim != 1 or labels.ndim != 1 or scores.shape != labels.shape:
        raise ValueError("Expected one score and one label per session")
    if not len(scores) or not np.isfinite(scores).all():
        raise ValueError("Scores must be nonempty and finite")
    if not np.isin(labels, LABELS).all():
        raise ValueError("Unknown label; use 'unlabeled' explicitly")
    return scores, labels


def threshold_from_budget(val_scores, val_labels, budget=0.05):
    """Guide's quantile rule. Ties can exceed the nominal budget; log actual rates."""
    scores, labels = checked(val_scores, val_labels)
    if not 0 < budget < 1:
        raise ValueError("Budget must be between 0 and 1")
    legit = np.isin(labels, LEGIT)
    if not legit.any():
        raise ValueError("Validation requires legitimate sessions")
    return float(np.quantile(scores[legit], 1 - budget))


def metrics(scores, labels, thr):
    scores, labels = checked(scores, labels)
    if not np.isfinite(thr):
        raise ValueError("Threshold must be finite")
    alert = scores >= thr
    known = labels != "unlabeled"
    legit = np.isin(labels, LEGIT)
    y, a = labels[known] == "atypical", alert[known]
    tn, fp, fn, tp = confusion_matrix(y, a, labels=[False, True]).ravel()

    def rate(mask):
        return float(alert[mask].mean()) if mask.any() else np.nan

    return dict(precision=precision_score(y, a, zero_division=0),
                recall=recall_score(y, a, zero_division=0) if y.any() else np.nan,
                f1=f1_score(y, a, zero_division=0) if y.any() else np.nan,
                average_precision=average_precision_score(y, scores[known]) if y.any() and (~y).any() else np.nan,
                alerts_per_100_legit=100 * rate(legit),
                alert_rate_normal=rate(labels == "normal"),
                alert_rate_legit_novelty=rate(labels == "legit_novelty"),
                alert_rate_atypical=rate(labels == "atypical"),
                alert_rate_unlabeled=rate(~known),
                tp=int(tp), fp=int(fp), fn=int(fn), tn=int(tn),
                n_legit=int(legit.sum()), n_atypical=int(y.sum()), n_unlabeled=int((~known).sum()),
                n_alerts=int(alert.sum()))


class RandomDetector:
    """Score independently of features, as a negative control."""
    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)

    def fit(self, X_train):
        return self

    def score(self, X):
        return self.rng.random(len(X))


def check_splits(data):
    """Reject unaligned sessions or overlapping days before running comparisons."""
    a, b = data['baseline'], data['enriched']
    for split in ('val', 'test'):
        if not a[f'meta_{split}'].equals(b[f'meta_{split}']):
            raise ValueError(f"Mismatched {split} metadata across feature sets")
    for d in (a, b):
        sets = [set(d['days'][s]) for s in ('warmup', 'train', 'val', 'test')]
        if any(x & y for x, y in itertools.combinations(sets, 2)):
            raise ValueError('Run leakage between splits')
        for split in ('train', 'val', 'test'):
            X = d[f'X_{split}']
            if not len(X) or not np.isfinite(X).all():
                raise ValueError(f'Invalid {split} matrix')
            if split != 'train':
                meta = d[f'meta_{split}']
                if len(meta) != len(X) or meta.duplicated(['run_id', 'session_key']).any():
                    raise ValueError(f'Invalid {split} metadata')
                if not set(meta.run_id).issubset(d['days'][split]):
                    raise ValueError(f'Unexpected run in {split}')


def validate_holdout(data_root, days, application=None, scenario=None):
    """Phase 2 hook: verify a pre-prepared independent holdout, never resplit test.

    WP1 must reserve the variant before building profiles/history/scalers. A scenario
    is identified in labels.csv; an application in raw/app_events.csv. Reject any
    occurrence outside test (including warmup), not merely remove rows after scaling.
    """
    if not (application or scenario):
        return
    tests = set(days['test'])
    for value, path, column in [(application, 'raw/app_events.csv', 'app'),
                                (scenario, 'labels/labels.csv', 'scenario')]:
        if value is None:
            continue
        rows = pd.read_csv(data_root / path)
        runs = set(rows.loc[rows[column] == value, 'run_id'])
        if not runs or not runs <= tests:
            raise ValueError(f'Holdout {value!r} must exist exclusively in test; prepare with WP1 first')


def tune_iforest(data, budget, out):
    """Same WP2 notebook grid/selection policy, validation only (seed 0)."""
    rows, configs = [], {}
    for fs, d in data.items():
        for trees, samples, features in itertools.product([100, 200, 500], [64, 128, 256, 'auto'], [0.5, 1.0]):
            config = dict(n_estimators=trees, max_samples=samples, max_features=features)
            det = IForestDetector(**config, random_state=0).fit(d['X_train'])
            scores = det.score(d['X_val'])
            labels = d['meta_val'].label
            thr = threshold_from_budget(scores, labels, budget)
            rows.append(dict(feature_set=fs, **config, threshold=thr, **metrics(scores, labels, thr)))
        choices = pd.DataFrame([r for r in rows if r['feature_set'] == fs])
        # As in WP2, exclude auto from selection (it equals min(256, n_train)).
        best = choices[choices.max_samples != 'auto'].sort_values(
            ['recall', 'alerts_per_100_legit', 'n_estimators', 'max_features', 'max_samples'],
            ascending=[False, True, True, False, True]).iloc[0]
        configs[fs] = dict(n_estimators=int(best.n_estimators), max_samples=int(best.max_samples),
                           max_features=float(best.max_features))
    pd.DataFrame(rows).to_csv(out / 'iforest_validation_grid.csv', index=False)
    return configs


def get_configs(args, data, out):
    if args.random:
        return {}, {}
    if args.smoke:
        return {k: dict(n_estimators=20) for k in data}, dict(epochs=2, patience=1)
    path = ROOT / 'results/wp2_iforest/iforest_config.json'
    if path.exists():
        cfg = json.loads(path.read_text())
        if cfg['budget_alertes'] != args.budget:
            raise ValueError('WP2 config budget differs; retune on validation')
        if_cfg = cfg['configurations']
    else:
        print('WP2 frozen config absent: reproducing its validation-only grid.', flush=True)
        if_cfg = tune_iforest(data, args.budget, out)
    if args.iforest_only:
        return if_cfg, {}
    cfg = json.loads((ROOT / 'results/autoencoder/best_config.json').read_text())
    if cfg['alert_budget'] != args.budget:
        raise ValueError('WP3 config budget differs; retune on validation')
    ae_cfg = {k: v for k, v in cfg.items() if k not in ('seeds', 'alert_budget')}
    return if_cfg, ae_cfg


def package_versions():
    result = {}
    for package in ("numpy", "pandas", "scikit-learn", "matplotlib", "keras", "tensorflow", "jax"):
        try:
            result[package] = version(package)
        except PackageNotFoundError:
            result[package] = None
    return result


def run(args):
    data_root = Path(args.data_root).resolve()
    out = Path(args.output).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'metrics.csv').exists() and not args.overwrite:
        raise FileExistsError(f'{out}/metrics.csv exists; use a new directory or --overwrite explicitly')
    data = {fs: load_splits(fs, data_root) for fs in FEATURE_SETS}
    check_splits(data)
    validate_holdout(data_root, data['enriched']['days'], args.holdout_app, args.holdout_scenario)
    seeds = [0] if args.smoke else SEEDS
    if args.random:
        experiments = [('Random control', 'random', 'enriched')]
    else:
        experiments = [e for e in EXPERIMENTS if not args.iforest_only or e[1] == 'iforest']
    if_cfg, ae_cfg = get_configs(args, data, out)
    # Freeze all choices before test scoring, including each model's validation threshold.
    plan = dict(budget=args.budget, seeds=seeds, iforest=if_cfg, autoencoder=ae_cfg,
                mode='random' if args.random else 'smoke' if args.smoke else 'iforest-only' if args.iforest_only else 'all',
                days=data['enriched']['days'], feature_sets=FEATURE_SETS,
                holdout_app=args.holdout_app, holdout_scenario=args.holdout_scenario,
                threshold_rule='np.quantile(legitimate validation scores, 1-budget); score >= threshold',
                data_root=str(data_root), keras_backend=os.environ.get('KERAS_BACKEND', 'tensorflow'),
                package_versions=package_versions())
    (out / 'experiment_config.json').write_text(json.dumps(plan, indent=2))
    records, session_rows, error_rows, scenario_rows = [], [], [], []
    raw = pd.read_csv(data_root / 'processed/profiles.csv', dtype={'session_key': str, 'user': str})
    raw = raw[['run_id', 'session_key', *FEATURE_SETS['enriched']]]
    for name, kind, fs in experiments:
        d = data[fs]
        for seed in seeds:
            if kind == 'random':
                det = RandomDetector(seed).fit(d['X_train'])
            elif kind == 'iforest':
                det = IForestDetector(**if_cfg[fs], random_state=seed).fit(d['X_train'])
            else:
                import keras
                from detectors.autoencoder import AutoencoderDetector
                keras.backend.clear_session()
                det = AutoencoderDetector(**ae_cfg, seed=seed).fit(d['X_train'], d['X_val_legit'])
            val = det.score(d['X_val'])
            vl = d['meta_val'].label
            thr = threshold_from_budget(val, vl, args.budget)
            vm = metrics(val, vl, thr)
            # Test first accessed for scoring here; no subsequent parameter selection.
            test = det.score(d['X_test'])
            meta = d['meta_test'].copy()
            tm = metrics(test, meta.label, thr)
            row = dict(experiment=name, feature_set=fs, seed=seed, budget=args.budget, threshold=thr,
                       val_recall=vm['recall'], val_alerts_per_100_legit=vm['alerts_per_100_legit'], **tm)
            records.append(row)
            meta = meta.assign(experiment=name, seed=seed, score=test, threshold=thr, alert=test >= thr)
            session_rows.append(meta)
            errors = meta.assign(error=np.select([meta.label.isin(LEGIT) & meta.alert,
                                                   (meta.label == 'atypical') & ~meta.alert],
                                                  ['false_positive', 'false_negative'], default=''))
            fp = errors[errors.error == 'false_positive'].nlargest(10, 'score')
            fn = errors[errors.error == 'false_negative'].nsmallest(10, 'score')
            error_rows.append(pd.concat([fp, fn]).merge(raw, on=['run_id', 'session_key'], validate='one_to_one'))
            for (label, scenario), g in meta.groupby(['label', 'scenario']):
                scenario_rows.append(dict(experiment=name, seed=seed, label=label, scenario=scenario,
                                          sessions=len(g), alerts=int(g.alert.sum()), alert_rate=g.alert.mean()))
            print(f'{name} | seed {seed} | recall={tm["recall"]:.3f} | FP/100={tm["alerts_per_100_legit"]:.2f}', flush=True)
    frame, sessions = pd.DataFrame(records), pd.concat(session_rows, ignore_index=True)
    frame.to_csv(out / 'metrics.csv', index=False)
    sessions.to_csv(out / 'test_scores.csv', index=False)
    pd.concat(error_rows, ignore_index=True).to_csv(out / 'error_analysis.csv', index=False)
    pd.DataFrame(scenario_rows).to_csv(out / 'scenario_metrics.csv', index=False)
    cols = ['precision', 'recall', 'f1', 'average_precision', 'alerts_per_100_legit',
            'alert_rate_legit_novelty', 'alert_rate_unlabeled', 'val_alerts_per_100_legit']
    grouped = frame.groupby('experiment', sort=False)[cols]
    mean, std = grouped.mean(), grouped.std()
    summary = pd.concat({'mean': mean, 'std': std}, axis=1)
    summary.columns = [f'{metric}_{stat}' for stat, metric in summary.columns]
    summary.to_csv(out / 'metrics_summary.csv')
    table = mean.copy().astype(object)
    for col in cols:
        table[col] = [f'{m:.3f} +/- {s:.3f}' if np.isfinite(s) else f'{m:.3f} (SD n/a)' if np.isfinite(m) else 'N/A'
                      for m, s in zip(mean[col], std[col])]
    # Split wide report table into a concise LaTeX table, full rates in CSV.
    table[cols[:5]].to_latex(out / 'metrics.tex', escape=True)
    plots(frame, sessions, out)
    return frame


def plots(frame, sessions, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names = list(frame.experiment.unique())
    # Use a fixed representative seed, not the best test seed.
    seed = int(frame.seed.min())
    sample = sessions[sessions.seed == seed]
    fig, axes = plt.subplots(1, len(names), figsize=(5 * len(names), 4), squeeze=False)
    for ax, name in zip(axes[0], names):
        d = sample[sample.experiment == name]
        for label in LABELS:
            scores = d.loc[d.label == label, 'score']
            if len(scores):
                ax.hist(scores, bins=25, histtype='step', density=True, label=label)
        ax.axvline(d.threshold.iloc[0], color='black', linestyle='--', label='Validation threshold')
        ax.set(title=name, xlabel='Anomaly score', ylabel='Density')
        ax.legend(fontsize=8)
    fig.suptitle(f'Test score distributions (seed {seed})'); fig.tight_layout()
    fig.savefig(out / 'score_distributions.png', dpi=180); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 5))
    for name in names:
        d = sample[(sample.experiment == name) & (sample.label != 'unlabeled')]
        y = d.label == 'atypical'
        if y.any() and (~y).any():
            p, r, _ = precision_recall_curve(y, d.score)
            ax.step(r, p, where='post', label=f'{name} (AP={average_precision_score(y, d.score):.3f})')
    ax.set(xlabel='Recall', ylabel='Precision', xlim=(0, 1), ylim=(0, 1.05), title=f'Test precision-recall (seed {seed})')
    if ax.lines: ax.legend()
    fig.tight_layout(); fig.savefig(out / 'precision_recall.png', dpi=180); plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, col, label in zip(axes, ['recall', 'alerts_per_100_legit'], ['Recall (%)', 'False alerts per 100 legitimate']):
        g = frame.groupby('experiment', sort=False)[col]
        scale = 100 if col == 'recall' else 1
        ax.bar(range(len(names)), g.mean() * scale, yerr=g.std().fillna(0) * scale, capsize=4)
        ax.set_xticks(range(len(names)), names, rotation=18, ha='right'); ax.set_ylabel(label)
        if col != 'recall': ax.axhline(frame.budget.iloc[0] * 100, ls='--', color='black', label='Nominal validation budget'); ax.legend(fontsize=8)
    fig.suptitle('Test performance: mean and sample SD across seeds'); fig.tight_layout()
    fig.savefig(out / 'comparison.png', dpi=180); plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--all', action='store_true', help='Final three-model comparison (5 seeds)')
    modes.add_argument('--random', action='store_true', help='Random control (5 seeds)')
    modes.add_argument('--iforest-only', action='store_true', help='Two IF experiments only')
    modes.add_argument('--smoke', action='store_true', help='Quick integration test, not report results')
    parser.add_argument('--budget', type=float, default=0.05)
    parser.add_argument('--data-root', default=str(ROOT / 'data'))
    parser.add_argument('--output', default=None)
    parser.add_argument('--holdout-app')
    parser.add_argument('--holdout-scenario')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    if not 0 < args.budget < 1: parser.error('--budget must be between 0 and 1')
    if args.output is None:
        args.output = ROOT / 'results' / ('random_control' if args.random else 'wp4_smoke' if args.smoke else 'wp4_iforest' if args.iforest_only else '')
    run(args)


if __name__ == '__main__':
    main()
