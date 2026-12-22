"""Retrospective rolling-origin calibration of archived behavioural PDs."""

import argparse
import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import scipy
import sklearn
from scipy.optimize import root
from scipy.special import expit, logit
from sklearn.metrics import average_precision_score, roc_auc_score

CONFIG = Path(__file__).with_suffix(".json")
DB = {"threads": 1, "memory_limit": "512MB"}


@dataclass
class Quarter:
    date: pd.Timestamp
    loans: np.ndarray
    cell: np.ndarray
    counts: np.ndarray


def read_data(cfg):
    """Encode loans and (score, outcome) cells once, keeping identifiers local."""
    quarters = []
    dates = pd.date_range(cfg["history_start"], cfg["last_origin"], freq="QS-MAR")
    with duckdb.connect(config=DB) as db:
        db.read_parquet(cfg["source"]).filter("split in ('VALIDATION','OOT')").create_view("s")
        bad = db.sql("""
            SELECT count(*) FROM s WHERE loan_id IS NULL OR as_of_date IS NULL
              OR target IS NULL OR target NOT IN (0,1) OR pd_raw IS NULL
              OR NOT (pd_raw > 0 AND pd_raw < 1)
              OR (split='OOT') <> (as_of_date >= DATE '2022-03-01')
        """).fetchone()[0]
        actual = db.sql("SELECT DISTINCT as_of_date FROM s ORDER BY 1").df()
        if bad or not dates.equals(pd.DatetimeIndex(actual.as_of_date).as_unit("ns")):
            raise ValueError("Invalid inputs or missing quarterly snapshots")
        scores = db.sql("SELECT DISTINCT pd_raw FROM s ORDER BY 1").fetchnumpy()["pd_raw"]
        db.execute("""
            CREATE TEMP TABLE ids AS
            SELECT loan_id, (row_number() OVER (ORDER BY loan_id)-1)::INTEGER AS id
            FROM (SELECT DISTINCT loan_id FROM s)
        """)
        size = db.sql("SELECT count(*) FROM ids").fetchone()[0]
        for date in dates:
            a = db.execute(
                """
                SELECT id, pd_raw, target FROM s JOIN ids USING (loan_id)
                WHERE as_of_date = ? ORDER BY id
            """,
                [date.date()],
            ).fetchnumpy()
            if np.any(np.diff(a["id"]) == 0):
                raise ValueError("Duplicate loan snapshot")
            cell = 2 * np.searchsorted(scores, a["pd_raw"]) + a["target"].astype(int)
            counts = np.bincount(cell, minlength=2 * len(scores))
            quarters.append(Quarter(date, a["id"], cell.astype(np.int32), counts))
    return quarters, size, np.repeat(scores, 2)


def window(dates, as_of_date, kind, months, first_origin):
    """Return positions and maturity ages of available observations."""
    cutoff = first_origin if kind == "static" else as_of_date
    label_maturity_date = dates + pd.DateOffset(months=12)
    include = (label_maturity_date <= cutoff) & (label_maturity_date <= as_of_date)
    if months:
        include &= label_maturity_date > cutoff - pd.DateOffset(months=months)
    if kind == "raw":
        include[:] = False
    selected = label_maturity_date[include]
    age = (cutoff.year - selected.year) * 12 + cutoff.month - selected.month
    return np.flatnonzero(include), np.asarray(age)


def membership(history, loans, size):
    seen = np.zeros(size, dtype=bool)
    for q in history:
        seen[q.loans] = True
    return int(seen.sum()), seen[loans]


def fit(x, y, counts, intercept_only=False):
    """Solve the binomial likelihood score equations on grouped observations."""
    weights = counts / counts.sum()

    def equations(beta):
        b = 1 if intercept_only else beta[1]
        residual = weights * (expit(beta[0] + b * x) - y)
        return [residual.sum()] if intercept_only else [residual.sum(), residual @ x]

    solution = root(equations, [0.0] if intercept_only else [0.0, 1.0])
    if not np.isfinite(solution.x).all() or np.max(np.abs(solution.fun)) > 1e-10:
        raise ValueError("Calibration did not converge")
    return solution.x[0], 1.0 if intercept_only else solution.x[1]


def losses(p, y):
    return {"brier": (p - y) ** 2, "log_loss": -np.where(y, np.log(p), np.log1p(-p))}


def paired_ci(diff, quarters, size):
    """Accumulate paired snapshot differences across all origins within each loan."""
    totals = np.zeros(size)
    n = np.zeros(size, dtype=int)
    for q, d in zip(quarters, np.split(diff, len(quarters)), strict=True):
        totals[q.loans] += d[q.cell]
        n[q.loans] += 1
    g = np.count_nonzero(n)
    delta = totals.sum() / n.sum()
    half = 1.96 * np.sqrt(g / (g - 1) * np.sum((totals - n * delta) ** 2)) / n.sum()
    return delta, delta - half, delta + half


def distribution(p, counts, edges):
    freq = np.histogram(p, bins=edges, weights=counts)[0] + 0.5
    return freq / freq.sum()


def metrics(p, raw, quarters, size, reference, edges):
    w = np.concatenate([q.counts for q in quarters])
    y = np.arange(len(p)) % 2
    valid = w > 0
    auc = roc_auc_score(y[valid], p[valid], sample_weight=w[valid])
    ap = average_precision_score(y[valid], p[valid], sample_weight=w[valid])
    a, b = fit(logit(p), y, w)
    share = distribution(p, w, edges)
    result = dict(
        snapshots=w.sum(),
        positives=w @ y,
        observed=w @ y / w.sum(),
        mean_pd=w @ p / w.sum(),
        oe=(w @ y) / (w @ p),
        auroc=auc,
        pr_auc=ap,
        gini=2 * auc - 1,
        calibration_intercept=a,
        calibration_slope=b,
        psi=np.sum((share - reference) * np.log(share / reference)),
    )
    base = losses(raw, y)
    for name, loss in losses(p, y).items():
        result[name] = w @ loss / w.sum()
        delta, lo, hi = paired_ci(loss - base[name], quarters, size)
        result.update({name + "_diff": delta, name + "_lower95": lo, name + "_upper95": hi})
    return result


def study(cfg):
    if cfg["horizon_months"] != 12:
        raise ValueError("Frozen targets require 12 months")
    np.random.seed(cfg["seed"])
    quarters, size, raw = read_data(cfg)
    dates = pd.DatetimeIndex([q.date for q in quarters])
    first = pd.Timestamp(cfg["first_origin"])
    if dates[-1] + pd.DateOffset(months=12) > pd.Timestamp(cfg["outcomes_through"]):
        raise ValueError("Immature evaluation labels")
    origins = [q for q in quarters if q.date >= first]
    counts = np.stack([q.counts for q in quarters])
    initial, _ = window(dates, first, "static", 0, first)
    edges = cfg["psi_edges"]
    reference = distribution(raw, counts[initial].sum(axis=0), edges)
    y = np.arange(len(raw)) % 2
    rows, diagnostics, overall = [], [], []
    disjoint = []
    for q in origins:
        idx, _ = window(dates, q.date, "platt", 0, first)
        _, seen = membership([quarters[i] for i in idx], q.loans, size)
        disjoint.append(np.bincount(q.cell[~seen], minlength=len(raw)))
    for strategy, (kind, months) in cfg["strategies"].items():
        start = time.perf_counter()
        predictions = []
        for q, unseen in zip(origins, disjoint, strict=True):
            idx, age = window(dates, q.date, kind, months, first)
            history = [quarters[i] for i in idx]
            unique, shared = membership(history, q.loans, size)
            a, b = 0.0, 1.0
            if kind != "raw":
                weights = (
                    np.exp2(-age / cfg["half_life_months"])
                    if kind == "weighted"
                    else np.ones(len(idx))
                )
                a, b = fit(logit(raw), y, weights @ counts[idx], kind == "intercept")
            p = raw if kind == "raw" else expit(a + b * logit(raw))
            predictions.append(p)
            key = dict(strategy=strategy, origin=q.date.date())
            rows.append(
                dict(
                    **key,
                    fit_intercept=a,
                    fit_slope=b,
                    **metrics(p, raw, [q], size, reference, edges),
                )
            )
            end = history[-1].date if history else None
            diag = dict(
                **key,
                first_observation=history[0].date.date() if history else None,
                last_observation=end.date() if history else None,
                last_maturity=(end + pd.DateOffset(months=12)).date() if history else None,
                fit_snapshots=counts[idx].sum(),
                fit_loans=unique,
                evaluation_loans=len(shared),
                overlap=shared.sum(),
                overlap_rate=shared.mean(),
                common_disjoint=unseen.sum(),
                disjoint_positives=unseen @ y,
            )
            for name, loss in losses(p, y).items():
                diag["disjoint_" + name] = unseen @ loss / unseen.sum() if unseen.sum() else None
            diagnostics.append(diag)
        pooled = metrics(
            np.concatenate(predictions), np.tile(raw, len(origins)), origins, size, reference, edges
        )
        overall.append(dict(strategy=strategy, **pooled))
        print(f"{strategy} {time.perf_counter()-start:.3f}s", flush=True)
    return tuple(pd.DataFrame(items) for items in (overall, rows, diagnostics))


def figure(rows):
    """Plot all forecast paths against observed frequencies on shared axes."""
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" font-size="14" fill="#163047">',
        '<text x="32" y="34" font-size="23">12-month default rates by forecast origin</text>',
    ]
    colors = ["#08776b", "#bd4516", "#3355aa", "#8c478d"]
    groups = list(rows.groupby("strategy", sort=False))
    top = np.ceil(rows[["observed", "mean_pd"]].max().max() * 100) / 100
    for panel in range(2):
        left = 72 + panel * 465
        for i in range(5):
            y = 340 - 65 * i
            parts.append(f'<path d="M{left} {y}h375" stroke="#dce3eb"/>')
            parts.append(f'<text x="{left-52}" y="{y+5}">{top*25*i:.2f}%</text>')
        sample = groups[0][1]
        for i, date in enumerate(sample.origin):
            if i % 4 == 0:
                parts.append(f'<text x="{left+125*(i//4)-16}" y="365">{date.year}</text>')
        paths = [(name, frame.mean_pd) for name, frame in groups[4 * panel : 4 * panel + 4]]
        paths.append(("Observed", sample.observed))
        for j, (name, values) in enumerate(paths):
            color = (colors + ["#101820"])[j]
            points = " ".join(
                f"{left+375*k/(len(values)-1):.2f},{340-260*v/top:.2f}"
                for k, v in enumerate(values)
            )
            dash = ' stroke-dasharray="6 4"' if j == 4 else ""
            parts.append(
                f'<polyline fill="none" stroke="{color}" stroke-width="2.5"'
                f'{dash} points="{points}"/>'
            )
            y = 394 + j * 23
            parts.append(f'<path d="M{left} {y}h32" stroke="{color}" stroke-width="3"{dash}/>')
            label = name.replace("_", " ").capitalize()
            parts.append(f'<text x="{left+42}" y="{y+5}">{label}</text>')
    parts.append(
        '<text x="32" y="523">Quarterly snapshots · March ticks · '
        "Equal weight per observation</text></g></svg>"
    )
    return "\n".join(parts)


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--output", type=Path, default=Path("reports/e02"))
    args = parser.parse_args()
    start = time.perf_counter()
    cfg = json.loads(args.config.read_text())
    source = Path(cfg["source"])
    manifest = dict(
        config=cfg,
        sha256=checksum(source),
        config_sha256=checksum(args.config),
        code_sha256=checksum(Path(__file__)),
        duckdb_settings=DB,
        versions={m.__name__: m.__version__ for m in (duckdb, np, pd, scipy, sklearn)},
    )
    overall, rows, diagnostics = study(cfg)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in [
        ("results_overall", overall),
        ("results_by_origin", rows),
        ("loan_overlap_diagnostics", diagnostics),
    ]:
        data.to_csv(args.output / (name + ".csv"), index=False, float_format="%.12f")
    (args.output / "input.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (args.output / "calibration_drift.svg").write_text(figure(rows))
    print(f"Total elapsed {time.perf_counter()-start:.3f}s")


if __name__ == "__main__":
    main()
