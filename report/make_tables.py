"""Turn the result files into the tables (LaTeX) and figures (PDF) of the report. No number is typed by hand here.

Run from the repository root, after src/evaluate.py and report/experiments.py: python report/make_tables.py
"""
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve

ROOT = pathlib.Path(__file__).resolve().parents[1]
HERE, RES = ROOT / "report", ROOT / "results"
TAB, FIG = HERE / "tables", HERE / "figures"
OFFICIAL = {"phase1": RES, "synth30": RES / "phase2" / "same_plan_synthetic", "lab": RES / "phase2"}
MODELS = {"IF - login only": "IF connexion", "IF - enriched": "IF enrichi", "AE - enriched": "AE enrichi"}
KINDS = {("rule", "enriched"): "Règle $\\max|z|$", ("pca", "enriched"): "ACP (3 composantes)",
         ("lof", "enriched"): "LOF", ("ocsvm", "enriched"): "SVM à une classe",
         ("if", "enriched"): "Isolation Forest", ("ae", "enriched"): "Autoencodeur",
         ("rule", "baseline"): "Règle $\\max|z|$", ("pca", "baseline"): None,
         ("lof", "baseline"): "LOF", ("ocsvm", "baseline"): "SVM à une classe",
         ("if", "baseline"): "Isolation Forest", ("ae", "baseline"): "Autoencodeur"}
STORY = {"stolen_account": "Compte volé", "stolen_account_careful": "Compte volé, intrus prudent",
         "curious_insider": "Employé curieux", "mass_collection": "Collecte massive",
         "new_client": "Nouveau client", "promotion": "Promotion", "normal": "Normal"}
FEATURE = {"n_logins": "n_logins", "fail_ratio": "fail_ratio", "n_apps": "n_apps", "n_resources": "n_resources",
           "n_requests": "n_requests", "deny_ratio": "deny_ratio", "new_resource_ratio": "new_resource_ratio",
           "duration_s": "duration_s", "off_shift": "off_shift"}
BLUE, ORANGE, AQUA, INK, SOFT = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
COLOR = {"IF - login only": BLUE, "IF - enriched": ORANGE, "AE - enriched": AQUA}
plt.rcParams.update({"font.family": "serif", "font.serif": ["CMU Serif", "STIXGeneral", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": SOFT, "axes.labelcolor": INK, "xtick.color": SOFT, "ytick.color": SOFT,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "legend.frameon": False, "figure.dpi": 150, "axes.titlesize": 9.5, "pdf.fonttype": 42})


def fr(value, digits=1):
    return f"{value:.{digits}f}".replace(".", ",")


def pm(mean, std, digits=1):
    return f"${fr(mean, digits)} \\pm {fr(std, digits)}$".replace(",", "{,}")


def num(value, digits=1):
    return f"${fr(value, digits)}$".replace(",", "{,}")


def table(name, columns, header, rows):
    body = "\n".join(r if r.startswith("\\") else r + r" \\" for r in rows)
    (TAB / f"{name}.tex").write_text(f"\\begin{{tabular}}{{{columns}}}\n\\toprule\n{header} \\\\\n\\midrule\n{body}\n"
                                     "\\bottomrule\n\\end{tabular}\n", encoding="utf-8", newline="\n")


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", dpi=130)
    plt.close(fig)


def comma(axis):
    axis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))


def evaluate(scores):
    """Metrics of one run: threshold on the legitimate validation sessions, applied to the test sessions."""
    val, test = scores[scores.split == "val"], scores[scores.split == "test"]
    threshold = np.quantile(val[val.label != "atypical"].score, 0.95)
    y, alert = (test.label == "atypical").to_numpy(), (test.score >= threshold).to_numpy()
    tp, fp = (y & alert).sum(), (~y & alert).sum()
    return pd.Series({"precision": 100 * tp / max(tp + fp, 1), "recall": 100 * alert[y].mean(),
                      "f1": 100 * 2 * tp / (tp + fp + y.sum()), "ap": 100 * average_precision_score(y, test.score),
                      "fa": 100 * alert[~y].mean(),
                      "novelty": 100 * alert[(test.label == "legit_novelty").to_numpy()].mean()})


def at_budget(scores, budget):
    val, test = scores[scores.split == "val"], scores[scores.split == "test"]
    threshold = np.quantile(val[val.label != "atypical"].score, 1 - budget)
    return 100 * (test[test.label == "atypical"].score >= threshold).mean()


def main_table():
    for data, path in OFFICIAL.items():
        s = pd.read_csv(path / "metrics_summary.csv").set_index("experiment")
        rows = []
        for key, name in MODELS.items():
            cells = [pm(100 * s.loc[key, f"{m}_mean"], 100 * s.loc[key, f"{m}_std"])
                     for m in ("precision", "recall", "f1", "average_precision")]
            cells += [pm(s.loc[key, "alerts_per_100_legit_mean"], s.loc[key, "alerts_per_100_legit_std"]),
                      pm(100 * s.loc[key, "alert_rate_legit_novelty_mean"], 100 * s.loc[key, "alert_rate_legit_novelty_std"])]
            rows.append(" & ".join([name, *cells]))
        table(f"main_{data}", "lcccccc", "Détecteur & Précision & Rappel & F1 & AP & FA/100 & Nouveauté", rows)


def scenario_table():
    rows = []
    frames = {d: pd.read_csv(OFFICIAL[d] / "scenario_metrics.csv") for d in ("phase1", "lab")}
    for n, (story, name) in enumerate(STORY.items()):
        cells = []
        for frame in frames.values():
            part = frame[frame.scenario == story]
            cells.append(str(part.sessions.iloc[0]))
            for key in MODELS:
                p = part[part.experiment == key]
                cells.append(num(100 * p.alerts.sum() / p.sessions.sum(), 0 if story != "normal" else 1))
        if n == 4:
            rows.append("\\midrule")
        rows.append(" & ".join([name, *cells]))
    header = ("& \\multicolumn{4}{c}{Phase 1} & \\multicolumn{4}{c}{Laboratoire} \\\\\n"
              "\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\nScénario & $n$ & IF conn. & IF enr. & AE & $n$ & IF conn. & IF enr. & AE")
    table("scenarios", "lcccccccc", header, rows)


def confusion_table():
    rows = []
    for data, title in (("phase1", "Phase 1"), ("lab", "Laboratoire")):
        m = pd.read_csv(OFFICIAL[data] / "metrics.csv").groupby("experiment", sort=False)[["tp", "fn", "fp", "tn"]].mean()
        for n, (key, name) in enumerate(MODELS.items()):
            rows.append(" & ".join([title if n == 0 else "", name, *(num(v) for v in m.loc[key])]))
        if data == "phase1":
            rows.append("\\midrule")
    table("confusion", "llcccc", "Données & Détecteur & VP & FN & FP & VN", rows)


def bootstrap(alerts, label, pairs, repeats=10000, seed=0):
    """Resample test sessions within each label; a run-averaged alert rate per session keeps the pairing."""
    rng, out = np.random.default_rng(seed), []
    y = (label == "atypical").to_numpy()
    groups = {"recall": np.flatnonzero(y), "fa": np.flatnonzero(~y)}
    draws = {m: rng.choice(i, (repeats, len(i))) for m, i in groups.items()}
    for a, b in pairs:
        line = [a, b]
        for metric, index in groups.items():
            diff = alerts[a].to_numpy() - alerts[b].to_numpy()
            line += [100 * diff[index].mean(), *(100 * np.quantile(diff[draws[metric]].mean(axis=1), [0.025, 0.975]))]
        out.append(line)
    return out


def bootstrap_table(scores):
    rows = []
    for data, title in (("phase1", "Phase 1"), ("lab", "Laboratoire")):
        t = pd.read_csv(OFFICIAL[data] / "test_scores.csv")
        alerts = t.assign(alert=t.alert.astype(float)).pivot_table(index="session_key", columns="experiment", values="alert")
        label = t.drop_duplicates("session_key").set_index("session_key").label.loc[alerts.index]
        for kind in ("pca", "rule"):
            run = scores[(scores.experiment == "main") & (scores.dataset == data) & (scores.kind == kind) & (scores.features == "enriched")]
            v = run[(run.split == "val") & (run.label != "atypical")].score
            test = run[run.split == "test"].set_index("session_key").score
            alerts[kind] = (test.loc[alerts.index] >= np.quantile(v, 0.95)).astype(float)
        pairs = [("IF - enriched", "IF - login only"), ("AE - enriched", "IF - enriched"), ("AE - enriched", "pca"), ("AE - enriched", "rule")]
        names = {**MODELS, "pca": "ACP", "rule": "règle"}
        for n, (a, b, r, lo, hi, f, flo, fhi) in enumerate(bootstrap(alerts, label, pairs)):
            sign = lambda v: ("+" if v >= 0 else "-") + fr(abs(v)).replace(",", "{,}")
            rows.append(f"{title if n == 0 else ''} & {names[a]} $-$ {names[b]} & ${sign(r)}$ & $[{sign(lo)}\\,;\\,{sign(hi)}]$ "
                        f"& ${sign(f)}$ & $[{sign(flo)}\\,;\\,{sign(fhi)}]$")
        if data == "phase1":
            rows.append("\\midrule")
    header = ("& & \\multicolumn{2}{c}{Rappel (points)} & \\multicolumn{2}{c}{FA/100 (points)} \\\\\n"
              "\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}\nDonnées & Écart & Moyenne & IC à 95\\,\\% & Moyenne & IC à 95\\,\\%")
    table("bootstrap", "llcccc", header, rows)


def reference_table(runs):
    order = ["rule", "pca", "lof", "ocsvm", "if", "ae"]
    rows = []
    for features, title in (("baseline", "Connexion (3)"), ("enriched", "Enrichi (9)")):
        for n, kind in enumerate(order):
            if KINDS[(kind, features)] is None:
                continue
            cells = []
            for data in ("phase1", "lab"):
                r = runs.loc[("main", data, kind, features)]
                for m in ("recall", "ap", "fa"):
                    cells.append(pm(r[m].mean(), r[m].std()) if len(r) > 1 else num(r[m].iloc[0]))
            rows.append(" & ".join([title if n == 0 else "", KINDS[(kind, features)], *cells]))
        if features == "baseline":
            rows.append("\\midrule")
    header = ("& & \\multicolumn{3}{c}{Phase 1} & \\multicolumn{3}{c}{Laboratoire} \\\\\n"
              "\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}\nVariables & Méthode & Rappel & AP & FA/100 & Rappel & AP & FA/100")
    table("references", "llcccccc", header, rows)


def ablation_table(runs):
    names = {"main": "Neuf variables", "without_off_shift": "sans \\texttt{off\\_shift}",
             "without_deny_ratio": "sans \\texttt{deny\\_ratio}",
             "without_new_resource_ratio": "sans \\texttt{new\\_resource\\_ratio}",
             "without_volume": "sans volume ni durée"}
    rows = []
    for key, name in names.items():
        cells = []
        for data, kind in (("phase1", "if"), ("phase1", "ae"), ("lab", "if")):
            r = runs.loc[(key, data, kind, "enriched")]
            cells += [pm(r.recall.mean(), r.recall.std()), pm(r.fa.mean(), r.fa.std())]
        rows.append(" & ".join([name, *cells]))
    header = ("& \\multicolumn{2}{c}{IF, phase 1} & \\multicolumn{2}{c}{AE, phase 1} & \\multicolumn{2}{c}{IF, laboratoire} \\\\\n"
              "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}\nVariables & Rappel & FA/100 & Rappel & FA/100 & Rappel & FA/100")
    table("ablation", "lcccccc", header, rows)


def company_table(runs):
    rows = []
    c = runs.loc["companies"].reset_index()
    for kind, features, name in (("if", "baseline", "IF connexion"), ("ae", "baseline", "AE connexion"), ("lof", "enriched", "LOF enrichi"),
                                 ("if", "enriched", "IF enrichi"), ("pca", "enriched", "ACP enrichie"), ("ae", "enriched", "AE enrichi")):
        r = c[(c.kind == kind) & (c.features == features)]
        rows.append(" & ".join([name, pm(r.recall.mean(), r.recall.std()), f"${fr(r.recall.min())}$ à ${fr(r.recall.max())}$".replace(",", "{,}"),
                                pm(r.ap.mean(), r.ap.std()), pm(r.fa.mean(), r.fa.std()), pm(r.novelty.mean(), r.novelty.std())]))
    table("companies", "lccccc", "Détecteur & Rappel & Étendue du rappel & AP & FA/100 & Nouveauté", rows)


def profile_table():
    columns = ["n_logins", "fail_ratio", "n_apps", "n_resources", "n_requests", "deny_ratio", "new_resource_ratio", "duration_s", "off_shift"]
    for data, folder in (("phase1", ROOT / "data/report/phase1"), ("lab", ROOT / "data/lab")):
        p = pd.read_csv(folder / "processed/profiles.csv").merge(pd.read_csv(folder / "labels/labels.csv")[["session_key", "scenario"]], on="session_key")
        m = p[~p.warmup.astype(bool)].groupby("scenario")[columns].mean()
        n = p[~p.warmup.astype(bool)].scenario.value_counts()
        rows = [" & ".join([name, str(n[s]), *(num(m.loc[s, c], 0 if c == "duration_s" else 2 if "ratio" in c or c in ("off_shift", "n_logins", "n_apps") else 1)
                                             for c in columns)]) for s, name in reversed(STORY.items())]
        table(f"profiles_{data}", "lcccccccccc", "Scénario & $n$ & " + " & ".join(
            f"\\rotatebox{{90}}{{\\texttt{{{c.replace('_', chr(92) + '_')}}}}}" for c in columns), rows)


def figure_scores():
    order = ["normal", "new_client", "promotion", "curious_insider", "mass_collection", "stolen_account", "stolen_account_careful"]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.0), sharey=True)
    t = pd.read_csv(RES / "test_scores.csv")
    rng = np.random.default_rng(0)
    for ax, (key, name) in zip(axes, MODELS.items()):
        d = t[(t.experiment == key) & (t.seed == 0)]
        for i, story in enumerate(order[::-1]):
            s = d[d.scenario == story]
            attack = s.label.iloc[0] == "atypical"
            ax.scatter(s.score / s.threshold, i + rng.uniform(-0.28, 0.28, len(s)), s=9 if story != "normal" else 4,
                       color=ORANGE if attack else BLUE, alpha=0.35 if story == "normal" else 0.85, linewidths=0)
        ax.axvline(1, color=INK, lw=1, ls="--")
        ax.set(title=name, xlabel="score / seuil")
        if key.startswith("AE"):
            ax.set_xscale("log")
            ax.set_xticks([0.1, 1, 10], ["0,1", "1", "10"])
        else:
            comma(ax.xaxis)
        ax.grid(axis="y", visible=False)
    axes[0].set_yticks(range(len(order)), [STORY[s].replace(", intrus prudent", "\n(intrus prudent)") for s in order[::-1]], color=INK)
    fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=c, label=l) for c, l in ((BLUE, "session légitime"), (ORANGE, "session atypique"))],
               loc="upper center", bbox_to_anchor=(0.55, 1.07), ncol=2)
    fig.tight_layout()
    save(fig, "scores")


def figure_pr():
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.9), sharey=True)
    for ax, (data, title) in zip(axes, (("phase1", "Phase 1 (synthétique)"), ("lab", "Laboratoire Keycloak"))):
        t = pd.read_csv(OFFICIAL[data] / "test_scores.csv")
        for key, name in MODELS.items():
            d = t[(t.experiment == key) & (t.seed == 0)]
            p, r, _ = precision_recall_curve(d.label == "atypical", d.score)
            ax.step(100 * r, 100 * p, where="post", color=COLOR[key], lw=1.8, label=name)
        base = 100 * (d.label == "atypical").mean()
        ax.axhline(base, color=INK, lw=1, ls=":", label="hasard")
        ax.set(title=title, xlabel="Rappel (%)", ylim=(0, 104), xlim=(0, 101))
    axes[0].set_ylabel("Précision (%)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.53, 1.08), ncol=4)
    fig.tight_layout()
    save(fig, "precision_recall")


def figure_budget(scores):
    budgets = np.arange(1, 16) / 100
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.9), sharey=True)
    lines = [("if", "baseline", "IF connexion", BLUE, "-"), ("if", "enriched", "IF enrichi", ORANGE, "-"),
             ("ae", "enriched", "AE enrichi", AQUA, "-"), ("pca", "enriched", "ACP enrichie", INK, "--")]
    for ax, (data, title) in zip(axes, (("phase1", "Phase 1 (synthétique)"), ("lab", "Laboratoire Keycloak"))):
        for kind, features, name, color, style in lines:
            d = scores[(scores.experiment == "main") & (scores.dataset == data) & (scores.kind == kind) & (scores.features == features)]
            curve = [np.mean([at_budget(g, b) for _, g in d.groupby("seed")]) for b in budgets]
            ax.plot(100 * budgets, curve, color=color, ls=style, lw=1.8, label=name)
        ax.axvline(5, color=SOFT, lw=0.9, ls=":")
        ax.set(title=title, xlabel="Budget d'alertes (%)", ylim=(0, 102), xticks=(1, 5, 10, 15))
    axes[0].set_ylabel("Rappel (%)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.53, 1.08), ncol=4)
    fig.tight_layout()
    save(fig, "budget")


def figure_errors():
    e = pd.read_csv(RES / "report" / "feature_errors.csv.gz")
    order = ["normal", "new_client", "promotion", "stolen_account", "stolen_account_careful", "curious_insider", "mass_collection"]
    cols = list(FEATURE)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for ax, (data, title) in zip(axes, (("phase1", "Phase 1 (synthétique)"), ("lab", "Laboratoire Keycloak"))):
        m = e[e.dataset == data].groupby("scenario")[cols].mean().loc[order]
        share = 100 * m.div(m.sum(axis=1), axis=0)
        ax.imshow(share, cmap=matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#ffffff", BLUE]), vmin=0, vmax=100, aspect="auto")
        for i in range(len(order)):
            for j in range(len(cols)):
                if share.iloc[i, j] >= 5:
                    ax.text(j, i, f"{share.iloc[i, j]:.0f}", ha="center", va="center", fontsize=7.5, color="white" if share.iloc[i, j] > 60 else INK)
        ax.set_xticks(range(len(cols)), cols, rotation=55, ha="right", fontsize=7.5, color=INK)
        ax.set_yticks(range(len(order)), [STORY[s] for s in order], color=INK, fontsize=8)
        ax.set_title(title)
        ax.grid(False)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        share.round(1).to_csv(RES / "report" / f"error_share_{data}.csv")
    fig.tight_layout()
    save(fig, "error_share")


def figure_companies(runs):
    c = runs.loc["companies"].reset_index()
    lines = [("if", "baseline", "IF connexion", BLUE), ("ae", "baseline", "AE connexion", SOFT), ("lof", "enriched", "LOF enrichi", SOFT),
             ("if", "enriched", "IF enrichi", ORANGE), ("pca", "enriched", "ACP enrichie", SOFT), ("ae", "enriched", "AE enrichi", AQUA)][::-1]
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.4), sharey=True)
    for ax, (metric, label) in zip(axes, (("recall", "Rappel (%)"), ("fa", "Fausses alertes pour 100 sessions légitimes"))):
        for i, (kind, features, _, color) in enumerate(lines):
            v = c[(c.kind == kind) & (c.features == features)][metric]
            ax.scatter(v, i + np.linspace(-0.2, 0.2, len(v)), s=16, color=color, alpha=0.75, linewidths=0)
            ax.plot([v.mean()] * 2, [i - 0.36, i + 0.36], color=INK, lw=1.6)
        ax.set_xlabel(label)
        ax.grid(axis="y", visible=False)
    axes[1].axvline(5, color=SOFT, lw=0.9, ls=":")
    axes[0].set_yticks(range(len(lines)), [l[2] for l in lines], color=INK)
    axes[0].set_xlim(0, 100)
    axes[1].set_xlim(left=0)
    fig.tight_layout()
    save(fig, "companies")


if __name__ == "__main__":
    TAB.mkdir(exist_ok=True), FIG.mkdir(exist_ok=True)
    keys = ["experiment", "dataset", "kind", "features", "seed"]
    scores = pd.read_csv(RES / "report" / "scores.csv.gz", keep_default_na=False)
    scores["score"] = scores.score.astype(float)
    runs = scores.groupby(keys).apply(evaluate, include_groups=False)
    runs.reset_index().to_csv(RES / "report" / "metrics.csv", index=False)
    runs = runs.sort_index()
    main_table(), scenario_table(), confusion_table(), bootstrap_table(scores), reference_table(runs), ablation_table(runs)
    company_table(runs), profile_table()
    figure_scores(), figure_pr(), figure_budget(scores), figure_errors(), figure_companies(runs)
    pd.set_option("display.width", 200, "display.max_rows", 200)
    print(runs.groupby(level=keys[:4]).agg(["mean", "std"])[["recall", "fa", "ap", "novelty", "f1"]].round(1).to_string())
