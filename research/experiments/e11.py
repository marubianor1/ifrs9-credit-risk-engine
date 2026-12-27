"""Retrospective rolling recalibration with historically available spline scores."""

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from scipy.special import expit, logit
from threadpoolctl import threadpool_limits

if __package__:
    from . import e02, e04, evidence
else:
    import e02
    import e04
    import evidence

LOG = "logistic_frozen"
SPL = "spline_frozen"
BASES = (LOG, SPL)
LOSSES = ("brier", "log_loss")


def mature_window(frame, origin, months=0):
    """Select E02 maturities in (origin - months, origin], or all mature rows."""
    maturity = frame.label_maturity_date
    mask = maturity <= origin
    if months:
        mask &= maturity > origin - pd.DateOffset(months=months)
    return frame.loc[mask]


def score_model(model, train, test, cols, clip):
    x = train[cols].to_numpy(float)
    model.fit(x, train.target.to_numpy(int))
    return np.clip(model.predict_proba(test[cols].to_numpy(float))[:, 1], clip, 1 - clip)


def predictions(frame, cfg, parent):
    train, test = e04.split(frame, parent)
    actual = dict(
        train=len(train),
        oot=len(test),
        loans=test.loan_id.nunique(),
        positives=int(test.target.sum()),
    )
    if actual != cfg["expected"]:
        raise ValueError("E04 sample changed")
    cols = parent["features"]
    first = pd.Timestamp(cfg["first_origin"])
    dates = pd.date_range(first, cfg["last_origin"], freq="QS-MAR")
    if list(sorted(test.as_of_date.unique())) != list(dates):
        raise ValueError("Unexpected OOT calendar")
    if train.label_maturity_date.max() > first:
        raise ValueError("Immature base fit")
    scores = test[["loan_id", "as_of_date", "label_maturity_date", "target"]].copy()
    refs = {}
    for name, key in [(LOG, "logistic"), (SPL, "spline_logistic")]:
        start = time.perf_counter()
        model = e04.models(parent)[key]
        scores[name] = score_model(model, train, test, cols, cfg["clip"])
        refs[name] = e04.distribution(
            model.predict_proba(train[cols].to_numpy(float))[:, 1], parent["psi_edges"]
        )
        print(f"{name} fit, OOT and reference scoring {time.perf_counter()-start:.4f}s")
    past = []
    start = time.perf_counter()
    audit = []
    for date in pd.date_range(cfg["history_start"], first, freq="QS-MAR", inclusive="left"):
        available = mature_window(frame, date)
        current = frame[frame.as_of_date == date]
        rows = current[["loan_id", "as_of_date", "label_maturity_date", "target"]].copy()
        rows[SPL] = score_model(
            e04.models(parent)["spline_logistic"], available, current, cols, cfg["clip"]
        )
        audit.append(
            dict(
                score_date=str(date.date()),
                n_train=len(available),
                n_scored=len(rows),
                latest_fit_maturity=str(available.label_maturity_date.max().date()),
            )
        )
        past.append(rows)
    print(f"Historical scoring {time.perf_counter()-start:.4f}s")
    history = pd.concat([*past, scores.drop(columns=LOG)], ignore_index=True)
    history["log_odds"] = logit(history[SPL])
    scores["base_seen"] = scores.loan_id.isin(train.loan_id)
    scores["seen"] = False
    for date in dates:
        known = mature_window(history, date)
        idx = scores.as_of_date == date
        scores.loc[idx, "seen"] = scores.loc[idx, "loan_id"].isin(known.loan_id)
    scores["seen"] = scores.seen.astype(bool)
    scores["ever_seen"] = scores.seen | scores.base_seen
    return scores, history, refs, audit


def update(cal, date, kind, half_life):
    if cal.empty or cal.label_maturity_date.max() > date or cal.target.nunique() != 2:
        raise ValueError("Calibration requires both classes and mature labels")
    age = (
        (date.year - cal.label_maturity_date.dt.year) * 12
        + date.month
        - cal.label_maturity_date.dt.month
    )
    weights = np.exp2(-age.to_numpy() / half_life) if kind == "weighted" else np.ones(len(cal))
    return e02.fit(cal.log_odds.to_numpy(), cal.target.to_numpy(int), weights, kind == "intercept")


def calibrate(scores, history, cfg):
    folds = {}
    for name, (kind, months) in cfg["strategies"].items():
        start = time.perf_counter()
        for date, g in scores.groupby("as_of_date"):
            fold = dict(fit_rows=0, fit_positives=0, overlap=0, fit_intercept=0.0, fit_slope=1.0)
            if kind != "raw":
                cal = mature_window(history, date, months)
                a, b = update(cal, date, kind, cfg["half_life_months"])
                p = expit(a + b * logit(g[SPL].to_numpy()))
                scores.loc[g.index, name] = np.clip(p, cfg["clip"], 1 - cfg["clip"])
                fold.update(
                    fit_rows=len(cal),
                    fit_positives=cal.target.sum(),
                    fit_loans=cal.loan_id.nunique(),
                    overlap=g.loan_id.isin(cal.loan_id).sum(),
                    first_snapshot=cal.as_of_date.min().date(),
                    last_snapshot=cal.as_of_date.max().date(),
                    latest_maturity=cal.label_maturity_date.max().date(),
                    fit_intercept=a,
                    fit_slope=b,
                )
            folds[name, date] = fold
        if kind != "raw":
            print(f"{name} recalibration and scoring {time.perf_counter()-start:.4f}s")
    return folds


def differences(g, name):
    y = g.target.to_numpy(int)
    loss = e02.losses(g[name].to_numpy(), y)
    for base in BASES:
        reference = e02.losses(g[base].to_numpy(), y)
        for metric in LOSSES:
            yield metric + "_vs_" + base, loss[metric] - reference[metric]


def metrics(g, name, refs, edges):
    ref = refs[LOG if name == LOG else SPL]
    row = e04.metrics(
        g.target.to_numpy(int),
        g[name].to_numpy(),
        g[LOG].to_numpy(),
        g.loan_id.to_numpy(),
        ref,
        edges,
    )
    for metric in LOSSES:
        for old, new in [("delta", ""), ("lo", "_lo"), ("hi", "_hi")]:
            row[metric + "_vs_" + LOG + new] = row.pop(metric + "_" + old)
    for key, d in differences(g, name):
        if key.endswith(SPL):
            row[key], row[key + "_lo"], row[key + "_hi"] = e04.interval(d, g.loan_id)
    return dict(strategy=name, **row)


def sensitivity(scores, strategies):
    """Combine influence sums for loans appearing on both sides at different dates."""
    rows = []
    for flag, label in [("seen", "mature_history"), ("ever_seen", "history_and_base")]:
        for name in strategies:
            influences = {}
            groups = []
            for seen, segment in [(False, "unseen"), (True, "seasoned")]:
                g = scores[scores[flag] == seen]
                y = g.target.to_numpy(int)
                p = g[name].to_numpy()
                loss = e02.losses(p, y)
                row = dict(
                    scope=label,
                    segment=segment,
                    strategy=name,
                    n=len(g),
                    loans=g.loan_id.nunique(),
                    positives=y.sum(),
                    observed=y.mean(),
                    predicted=p.mean(),
                    oe=y.mean() / p.mean(),
                    brier=loss["brier"].mean(),
                    log_loss=loss["log_loss"].mean(),
                )
                for key, d in differences(g, name):
                    row[key], row[key + "_lo"], row[key + "_hi"] = e04.interval(d, g.loan_id)
                    s = pd.Series(d - d.mean()).groupby(g.loan_id.to_numpy()).sum() / len(g)
                    influences[key] = s if not seen else influences[key].sub(s, fill_value=0)
                rows.append(row)
                groups.append(row)
            contrast = dict(
                scope=label,
                segment="unseen_minus_seasoned",
                strategy=name,
                n=len(scores),
                loans=scores.loan_id.nunique(),
            )
            for key, s in influences.items():
                delta = groups[0][key] - groups[1][key]
                half = 1.96 * np.sqrt(len(s) / (len(s) - 1) * (s**2).sum())
                contrast.update({key: delta, key + "_lo": delta - half, key + "_hi": delta + half})
            rows.append(contrast)
    return pd.DataFrame(rows)


def figure(overall):
    labels = [
        "Frozen logistic",
        "Frozen spline",
        "Rolling intercept",
        "Rolling Platt",
        "Expanding Platt",
        "Weighted Platt",
    ]
    colors = ["#64748b", "#193958", "#097567", "#1f669f", "#9c4819", "#653e94"]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="458" '
        'viewBox="0 0 1060 458" role="img"><title>Spline recalibration</title>',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" font-size="15" fill="#193958">',
        '<text x="32" y="40" font-size="24">12-month PD under temporal shift</text>',
        '<text x="32" y="73">Quarterly OOT snapshots · March 2022 to March 2025 · '
        "loan-clustered 95% intervals</text>",
    ]
    for j, (metric, title) in enumerate([("brier", "Brier"), ("log_loss", "Log loss")]):
        left = 225 + 420 * j
        key = metric + "_vs_" + SPL
        low = overall[key + "_lo"].min() * 1e4
        high = overall[key + "_hi"].max() * 1e4
        limit = max(abs(low), abs(high)) * 1.1
        parts.append(f'<text x="{left}" y="118">{title} difference × 10,000</text>')
        for tick in (-1, -0.5, 0, 0.5, 1):
            x = left + 175 * (1 + tick)
            color = "#526879" if not tick else "#dce4ea"
            parts.append(f'<path d="M{x} 135v261" stroke="{color}"/>')
            parts.append(f'<text x="{x}" y="419" text-anchor="middle">{tick*limit:.1f}</text>')
        for i, row in overall.iterrows():
            y = 157 + i * 43
            if not j:
                parts.append(f'<text x="32" y="{y+5}">{labels[i]}</text>')
            a, b, c = (left + 175 * (1 + row[key + k] * 1e4 / limit) for k in ["_lo", "", "_hi"])
            parts.append(f'<path d="M{a:.2f} {y}H{c:.2f}" stroke="{colors[i]}" stroke-width="3"/>')
            parts.append(f'<circle cx="{b:.2f}" cy="{y}" r="5" fill="{colors[i]}"/>')
    parts.append(
        '<text x="32" y="445">Negative differences favour the strategy over '
        "the frozen spline. Each panel has its own scale.</text></g></svg>"
    )
    return "\n".join(parts)


def study(cfg):
    parent = json.loads(Path(cfg["parent"]).read_text())
    if cfg["seed"] != parent["seed"] or cfg["label_months"] != 12:
        raise ValueError("E04 seed and target horizon required")
    frame = e04.load(parent)
    frame["label_maturity_date"] = frame.as_of_date + pd.DateOffset(months=cfg["label_months"])
    with threadpool_limits(limits=1):
        scores, history, refs, audit = predictions(frame, cfg, parent)
        folds = calibrate(scores, history, cfg)
        pooled, origins = [], []
        for name in cfg["strategies"]:
            pooled.append(metrics(scores, name, refs, parent["psi_edges"]))
            for date, g in scores.groupby("as_of_date"):
                origins.append(
                    dict(
                        origin=date.date(),
                        **folds[name, date],
                        **metrics(g, name, refs, parent["psi_edges"]),
                    )
                )
    overall = pd.DataFrame(pooled)
    original = pd.read_csv(cfg["reference_results"]).set_index("model")
    cols = ["auroc", "pr_auc", "brier", "log_loss", "oe", "psi"]
    np.testing.assert_allclose(
        overall.set_index("strategy").loc[list(BASES), cols],
        original.loc[["logistic", "spline_logistic"], cols],
        rtol=0,
        atol=1e-10,
    )
    tables = {
        "results_overall": overall,
        "results_by_origin": pd.DataFrame(origins),
        "loan_disjoint_sensitivity": sensitivity(scores, cfg["strategies"]),
    }
    inputs = [
        cfg["parent"],
        cfg["reference_results"],
        parent["source"],
        "research/experiments/e02.py",
        "research/experiments/e04.py",
        *sorted(Path().glob(parent["monthly"])),
        *sorted(Path().glob(parent["static"])),
    ]
    return (
        tables,
        ("e11_spline_recalibration", figure(overall)),
        inputs,
        dict(historical_fits=audit, sklearn=sklearn.__version__),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
