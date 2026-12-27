"""Simulated delegation on retrospective E11 scores. No participant data."""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
from scipy.special import expit, logit
from threadpoolctl import threadpool_limits

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from research.experiments import e12, evidence

HERE = Path("research/axis_04_human_ai")
OUT = Path("reports/axis_04_human_ai")
POLICIES = ("human_only", "ai_only", "fixed_random", "confidence", "verification")
COLUMNS = ["spline_rolling_intercept_12m", "logistic_frozen", "spline_frozen"]


def load_panel():
    for name in ("e12", "e11"):
        folder = Path("reports") / name
        m = json.loads((folder / "input.json").read_text())
        files = {
            f"research/experiments/{name}.py": m["code_sha256"],
            f"research/configs/{name}.json": m["config_sha256"],
            "research/experiments/evidence.py": m["helper_sha256"],
            **{str(folder / k): v for k, v in m["output_sha256"].items()},
        }
        if name == "e12":
            files.update(m["input_sha256"])
        for path, sha in files.items():
            if evidence.digest(path) != sha:
                raise ValueError(f"Source mismatch: {path}")
    # E12 also hashes all E11 inputs and reconciles each origin to 1e-12.
    frame = e12.replay(Path("reports/e11/input.json"))[0]
    frame = frame.sort_values(["as_of_date", "loan_id"]).reset_index(drop=True)
    maturity = frame.as_of_date + pd.DateOffset(months=12)
    if (
        len(frame) != 101435
        or frame.loan_id.nunique() != 10917
        or not frame.label_maturity_date.eq(maturity).all()
        or maturity.max() > pd.Timestamp("2026-03-01")
        or not frame.target.isin([0, 1]).all()
        or frame.target.sum() != 685
        or list(frame.as_of_date.unique())
        != list(pd.date_range("2022-03-01", "2025-03-01", freq="QS-MAR"))
    ):
        raise ValueError("Unexpected OOT panel")
    # Integer row positions are local keys. Loan codes stay with the evaluator.
    return (
        frame[["as_of_date", *COLUMNS]].copy(),
        frame.target.to_numpy(dtype=bool),
        pd.factorize(frame.loan_id)[0],
    )


def scenarios(cfg):
    yield "base", cfg["base"]
    for key, values in cfg["alternatives"].items():
        for value in values:
            yield f"{key}_{value}", {**cfg["base"], key: value}


def streams(seed, quarter, draw, n):
    seq = np.random.SeedSequence([seed, quarter, draw])
    tie, random, noise = (np.random.default_rng(s) for s in seq.spawn(3))
    return tie.permutation(n), random.permutation(n), noise.standard_normal(n)


def queues(a, b, c, fn, tie):
    threshold = 1 / (1 + fn)
    gap = np.abs(a - b)
    eligible = np.flatnonzero((a >= threshold) != (b >= threshold))
    return (
        np.lexsort((tie, np.abs(a - threshold))),
        eligible[np.lexsort((tie[eligible], -gap[eligible]))],
        np.lexsort((tie, -c * (1 - c))),
    )


def decisions(a, b, order, random, z, *, capacity, w, bias, sd, fn):
    """Return action and workload masks before the evaluator accesses any outcome."""
    n = len(a)
    k = int(capacity * n)
    threshold = 1 / (1 + fn)
    la, lb = (logit(np.clip(p, 1e-6, 1 - 1e-6)) for p in (a, b))
    unaided = expit(lb + bias + sd * z)
    h = expit(w * la + (1 - w) * lb + bias + sd * z) if w else unaided
    actions = np.tile(a >= threshold, (5, 1))
    reviews = np.zeros_like(actions)
    actions[0] = unaided >= threshold
    reviews[0] = True
    for j, queue in enumerate((random, order[0], order[1]), start=2):
        idx = queue[:k]
        reviews[j, idx] = True
        value = h[idx] if j != 4 else (a[idx] + h[idx]) / 2
        actions[j, idx] = value >= threshold
    if reviews[2:].sum(axis=1).max() > k:
        raise ValueError("Capacity exceeded")
    return actions, reviews, order[2][:k]


def evaluate(scores, y, params, cfg):
    """Stream draws within each quarter, retaining only sufficient statistics."""
    n = len(y)
    draws = cfg["replications"]
    cost, fn = params["cost"], params["fn"]
    losses = np.zeros((5, n))
    draw_totals = np.zeros((5, draws))
    stats = []
    for q, (date, g) in enumerate(scores.groupby("as_of_date", sort=True)):
        keys = g.index.to_numpy()
        a, b, c = g[COLUMNS].to_numpy().T
        review = np.zeros((5, len(g)))
        positive = np.zeros_like(review)
        diagnostic = 0.0
        for d in range(draws):
            tie, random, z = streams(cfg["seed"], q, d, len(g))
            act, rev, route = decisions(
                a,
                b,
                queues(a, b, c, fn, tie),
                random,
                z,
                capacity=params["capacity"],
                w=params["w"],
                bias=params["b"],
                sd=params["s"],
                fn=fn,
            )
            truth = y[keys]
            positive += act
            review += rev
            diagnostic += np.square(c[route] - truth[route]).sum()
            draw_totals[:, d] += (
                fn * (~act & truth).sum(axis=1)
                + (act & ~truth).sum(axis=1)
                + cost * rev.sum(axis=1)
            )
        positive /= draws
        review /= draws
        misses = (1 - positive) * truth
        alarms = positive * (~truth)
        gross = fn * misses + alarms
        losses[:, keys] = gross + cost * review
        ai = a >= 1 / (1 + fn)
        changed = np.where(ai, 1 - positive, positive)
        ae = np.square(a - truth)
        stats.append(
            (
                date,
                len(g),
                np.column_stack(
                    [
                        x.sum(axis=1)
                        for x in (
                            misses,
                            alarms,
                            review,
                            changed,
                            changed * (ai != truth),
                            review * ae,
                            gross,
                            losses[:, keys],
                        )
                    ]
                    + [
                        np.full(5, v)
                        for v in (ae.sum(), diagnostic / draws, np.square(c - truth).sum())
                    ]
                ),
            )
        )
    return losses, draw_totals / n, stats


def ratio(x, y):
    return x / y if y else np.nan


def summary(name, p, period, n, totals):
    for j, policy in enumerate(POLICIES):
        miss, fp, work, changed, correct, captured, gross, total, ae, diag, ce = totals[j]
        yield dict(
            scenario=name,
            period=period,
            policy=policy,
            simulated=True,
            n=n,
            **p,
            decision_cost=total / n,
            weighted_error=gross / n,
            review_cost=p["cost"] * work / n,
            missed_positives=miss,
            false_alarms=fp,
            reviews=work,
            referral_rate=work / n,
            escalation_rate=work / n if j >= 2 else 0.0,
            overrides=changed,
            corrected=correct,
            error_captured=ratio(captured, ae),
            retained_brier=ratio(ae - captured, n - work),
            cost_per_correction=ratio(p["cost"] * work, correct),
            break_even_cost=ratio(totals[1, 6] - gross, work),
            frozen_variance_capture=ratio(diag, ce),
            delta_ai=(total - totals[1, 7]) / n,
            delta_random=(total - totals[2, 7]) / n,
        )


def inference(rows, losses, draws, stats, loans, cfg):
    counts = np.array([s[1] for s in stats])
    indices = {
        length: e12.block_indices(len(counts), length, cfg["bootstrap_draws"], cfg["seed"] + length)
        for length in cfg["blocks"]
    }
    for j, row in enumerate(rows):
        row["mc_se"] = draws[j].std(ddof=1) / np.sqrt(draws.shape[1])
        for ref, label in [(1, "ai"), (2, "random")]:
            diff = losses[j] - losses[ref]
            mean = diff.mean()
            cluster = np.bincount(loans, weights=diff - mean)
            size = len(cluster)
            half = 1.96 * np.sqrt(size / (size - 1) * np.square(cluster).sum()) / len(diff)
            row[label + "_loan_lo"], row[label + "_loan_hi"] = mean - half, mean + half
            row[label + "_mc_se"] = (draws[j] - draws[ref]).std(ddof=1) / np.sqrt(draws.shape[1])
            means = np.array([(v[j, 7] - v[ref, 7]) / n for _, n, v in stats])
            for length, idx in indices.items():
                boot = e12.bootstrap(means, counts, idx)
                row[f"{label}_b{length}_lo"], row[f"{label}_b{length}_hi"] = np.quantile(
                    boot, [0.025, 0.975]
                )


def simulate(scores, y, loans, cfg):
    grid, quarters = [], []
    for name, p in scenarios(cfg):
        losses, draws, stats = evaluate(scores, y, p, cfg)
        totals = sum(s[2] for s in stats)
        rows = list(summary(name, p, "pooled", len(y), totals))
        inference(rows, losses, draws, stats, loans, cfg)
        grid.extend(rows)
        if name == "base":
            for date, n, values in stats:
                quarters.extend(summary(name, p, str(date.date()), n, values))
    return pd.DataFrame(grid[:5] + quarters), pd.DataFrame(grid)


def main():
    start = time.perf_counter()
    config = HERE / "config.json"
    cfg = json.loads(config.read_text())
    with threadpool_limits(limits=1):
        result, grid = simulate(*load_panel(), cfg)
    pooled = result.iloc[:5]
    labels = ["Human proxy", "AI only", "Random", "Confidence", "Verification"]
    svg = evidence.panels(
        "Intervention cost and simulated reviewer workload",
        "Mature E11 snapshots · simulated behaviour · 5% constrained capacity",
        [
            ("Mean cost per snapshot", labels, pooled.decision_cost, ".5f"),
            ("Share reviewed", labels, pooled.referral_rate, ".2%"),
        ],
    )
    OUT.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for name, data in [("policy_comparison.csv", result), ("sensitivity_grid.csv", grid)]:
        data.to_csv(OUT / name, index=False, float_format="%.12f")
        outputs[name] = evidence.digest(OUT / name)
    chart = OUT / "axis_04_delegation_tradeoffs.svg"
    chart.write_text(svg)
    outputs[chart.name] = evidence.digest(chart)
    verification = pooled.iloc[4]
    inputs = [
        config,
        HERE / "run_simulation.py",
        HERE / "protocol.md",
        "reports/e11/input.json",
        "reports/e12/input.json",
        "poetry.lock",
    ]
    manifest = dict(
        config=cfg,
        duckdb_settings=evidence.DB,
        input_sha256={str(f): evidence.digest(f) for f in inputs},
        output_sha256=outputs,
        versions={m.__name__: m.__version__ for m in (np, pd, scipy, sklearn, evidence.duckdb)},
        sample=dict(snapshots=101435, loans=10917, origins=13, positives=685),
        status="Simulated reviewers only. Ethics approval required before participant research.",
        verification_promising=all(float(verification[k]) < 0 for k in pooled if k.endswith("_hi")),
    )
    (OUT / "input.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"Runtime {time.perf_counter()-start:.2f} seconds")


if __name__ == "__main__":
    main()
