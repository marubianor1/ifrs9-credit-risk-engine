"""Paired temporal inference conditional on the E11 forecasts."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.stats import t
from threadpoolctl import threadpool_limits

if __package__:
    from . import e11, evidence
else:
    import e11
    import evidence


def block_indices(size, length, draws, seed):
    """Sample complete overlapping blocks and trim the final block."""
    if not 1 <= length <= size or draws < 1:
        raise ValueError("Invalid block design")
    rng = np.random.default_rng(seed)
    starts = rng.integers(size - length + 1, size=(draws, (size + length - 1) // length))
    return (starts[:, :, None] + np.arange(length)).reshape(draws, -1)[:, :size]


def bootstrap(means, counts, indices):
    weights = counts[indices]
    return np.sum(means[indices] * weights, axis=1) / weights.sum(axis=1)


def hac(means, counts, lags):
    """Bartlett variance of the ratio estimator, with T/(T-1) adjustment."""
    n = len(means)
    if n < 2 or not 0 <= lags < n or np.any(counts <= 0):
        raise ValueError("Invalid HAC design")
    delta = np.average(means, weights=counts)
    u = counts * (means - delta) / counts.sum()
    kernel = np.maximum(0, 1 - np.abs(np.subtract.outer(np.arange(n), np.arange(n))) / (lags + 1))
    return max(0.0, float(u @ kernel @ u) * n / (n - 1))


def tost(delta, se, margin, df, alpha=0.05):
    if (
        not np.isfinite([delta, se, margin, df, alpha]).all()
        or min(se, margin, df, alpha) <= 0
        or alpha >= 0.5
    ):
        raise ValueError("Invalid TOST inputs")
    lower = t.sf((delta + margin) / se, df)
    upper = t.cdf((delta - margin) / se, df)
    half = t.ppf(1 - alpha, df) * se
    return dict(
        delta=delta,
        hac_se=se,
        df=df,
        margin=margin,
        alpha=alpha,
        lower_p=lower,
        upper_p=upper,
        tost_p=max(lower, upper),
        ci90_lo=delta - half,
        ci90_hi=delta + half,
        equivalent=max(lower, upper) < alpha,
    )


def replay(parent):
    manifest = json.loads(parent.read_text())
    cfg = manifest["config"]
    inputs = {
        **manifest["input_sha256"],
        e11.__file__: manifest["code_sha256"],
        "research/configs/e11.json": manifest["config_sha256"],
        **{str(parent.parent / name): sha for name, sha in manifest["output_sha256"].items()},
    }
    for path, digest in inputs.items():
        if evidence.digest(path) != digest:
            raise ValueError(f"E11 source mismatch at {path}")
    base = json.loads(Path(cfg["parent"]).read_text())
    frame = e11.e04.load(base)
    frame["label_maturity_date"] = frame.as_of_date + pd.DateOffset(months=12)
    scores, history, _, _ = e11.predictions(frame, cfg, base)
    e11.calibrate(scores, history, cfg)
    if scores.duplicated(["loan_id", "as_of_date"]).any():
        raise ValueError("Expected a unique loan panel")
    by_date = pd.read_csv(parent.parent / "results_by_origin.csv", parse_dates=["origin"])
    overall = pd.read_csv(parent.parent / "results_overall.csv").set_index("strategy")
    losses = {}
    for name in cfg["strategies"]:
        by = by_date[by_date.strategy == name].set_index("origin").sort_index()
        losses[name] = e11.e02.losses(scores[name].to_numpy(), scores.target.to_numpy())
        check = pd.DataFrame(losses[name]).groupby(scores.as_of_date.to_numpy())
        np.testing.assert_array_equal(check.size().index, by.index)
        np.testing.assert_array_equal(check.size(), by.n)
        np.testing.assert_allclose(check.mean(), by[list(e11.LOSSES)], rtol=0, atol=1e-12)
    return scores, losses, overall


def dependence(panel, means, counts, cfg):
    n = len(means)
    variance = hac(means, counts, cfg["hac_lags"])
    iid = hac(means, counts, 0)
    if min(variance, iid) <= 0:
        raise ValueError("Degenerate origin variance")
    centered = means - means.mean()
    # Ordered distinct-loan pairs within a date, without quadratic expansion.
    residual = panel - np.nanmean(panel)
    squares = np.nansum(residual**2, axis=0)
    cross = np.sum(np.nansum(residual, axis=0) ** 2 - squares)
    out = dict(
        same_origin_distinct_loan_corr=cross / np.dot(counts - 1, squares),
        equal_origin_delta=means.mean(),
        independent_origin_se=np.sqrt(iid),
        hac_se=np.sqrt(variance),
        variance_ratio=variance / iid,
        n_eff_origins=n * iid / variance,
        n_eff_snapshots=np.nanvar(panel, ddof=1) / variance,
    )
    for k in cfg["diagnostic_lags"]:
        left, right = panel[:, :-k], panel[:, k:]
        shared = np.isfinite(left) & np.isfinite(right)
        out[f"acf_{k}"] = centered[:-k] @ centered[k:] / (centered @ centered)
        out[f"shared_pairs_{k}"] = shared.sum()
        out[f"same_loan_corr_{k}"] = np.corrcoef(left[shared], right[shared])[0, 1]
    return out


def infer(scores, losses, overall, cfg):
    dates = np.sort(scores.as_of_date.unique())
    n = len(dates)
    if n != 13 or cfg["resamples"] < 2000:
        raise ValueError("E12 requires 13 quarters and at least 2000 replicates")
    blocks = {
        k: block_indices(n, k, cfg["resamples"], [cfg["seed"], k]) for k in cfg["block_lengths"]
    }
    diagnostics, intervals, tests = [], [], []
    for a, b in cfg["contrasts"]:
        for metric in e11.LOSSES:
            key = dict(strategy=a, reference=b, metric=metric)
            diff = losses[a][metric] - losses[b][metric]
            panel = (
                scores[["loan_id", "as_of_date"]]
                .assign(diff=diff)
                .pivot(index="loan_id", columns="as_of_date", values="diff")
                .to_numpy()
            )
            means = np.nanmean(panel, axis=0)
            counts = np.isfinite(panel).sum(axis=0)
            delta, lo, hi = e11.e04.interval(diff, scores.loan_id)
            np.testing.assert_allclose(delta, np.average(means, weights=counts), atol=1e-14)
            if b in e11.BASES:
                col = metric + "_vs_" + b
                saved = overall.loc[a, [col, col + "_lo", col + "_hi"]].to_numpy(float)
                np.testing.assert_allclose([delta, lo, hi], saved, atol=1e-12, rtol=0)
            dep = dependence(panel, means, counts, cfg)
            diagnostics.append(dict(**key, delta=delta, origins=n, snapshots=len(diff), **dep))
            if [a, b] == cfg["contrasts"][-1]:
                tests.append(
                    dict(
                        **key,
                        **tost(delta, dep["hac_se"], cfg["margins"][metric], n - 1, cfg["alpha"]),
                    )
                )
            for k, idx in blocks.items():
                draws = bootstrap(means, counts, idx)
                low, high = np.quantile(draws, [0.025, 0.975])
                intervals.append(
                    dict(
                        **key,
                        block_quarters=k,
                        delta=delta,
                        loan_lo=lo,
                        loan_hi=hi,
                        block_lo=low,
                        block_hi=high,
                        loan_excludes_zero=lo * hi > 0,
                        block_excludes_zero=low * high > 0,
                        width_ratio=(high - low) / (hi - lo),
                        bootstrap_mean=draws.mean(),
                    )
                )
    return pd.DataFrame(diagnostics), pd.DataFrame(intervals), pd.DataFrame(tests)


def figure(intervals):
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="590" role="img">',
        "<title>Quarterly block and loan intervals for E11 loss differences</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<g fill="#173650" font-family="Arial,sans-serif" font-size="14">',
        '<text x="24" y="35" font-size="23">Paired loss differences with 95% intervals</text>',
        '<text x="24" y="62">Negative favours first · units 0.0001 · separate scales</text>',
    ]
    labels = [
        "Intercept vs frozen spline",
        "Platt vs frozen spline",
        "Intercept vs logistic",
        "Intercept vs Platt",
    ]
    for j, metric in enumerate(e11.LOSSES):
        subset = intervals[intervals.metric == metric]
        left = 258 + 395 * j
        limit = 1.08 * subset[["loan_lo", "loan_hi", "block_lo", "block_hi"]].abs().max().max()

        def coord(x, left=left, limit=limit):
            return left + 340 * (x / limit + 1) / 1.12

        items.append(f'<text x="{left}" y="95" font-size="18">{["Brier","Log loss"][j]}</text>')
        for tick in (-1, -0.75, -0.5, -0.25, 0):
            x = coord(tick * limit)
            color = "#7f8993" if tick == 0 else "#dde4e9"
            items.append(f'<path d="M{x} 108v440" stroke="{color}"/>')
            items.append(f'<text x="{x}" y="573" text-anchor="middle">{tick*limit*1e4:.1f}</text>')
        for i, (_, g) in enumerate(subset.groupby(["strategy", "reference"], sort=False)):
            row = g.iloc[0]
            y = 125 + i * 110
            if not j:
                items.append(f'<text x="24" y="{y}" font-weight="bold">{labels[i]}</text>')
            lines = [("Loan", row.loan_lo, row.loan_hi)] + [
                (f"{r.block_quarters} quarters", r.block_lo, r.block_hi) for r in g.itertuples()
            ]
            for m, (label, low, high) in enumerate(lines):
                pos = y + 17 + 19 * m
                color = "#a6471c" if m == 0 else "#086e6c"
                if not j:
                    items.append(f'<text x="42" y="{pos+4}">{label}</text>')
                items.append(
                    f'<path d="M{coord(low)} {pos}H{coord(high)}" stroke="{color}"'
                    ' stroke-width="3"/>'
                )
                items.append(f'<circle cx="{coord(row.delta)}" cy="{pos}" r="4" fill="{color}"/>')
    return "\n".join(items + ["</g></svg>"])


def study(cfg):
    parent = Path(cfg["parent"])
    with threadpool_limits(limits=1):
        diag, blocks, tests = infer(*replay(parent), cfg)
    files = [
        parent,
        parent.parent / "results_by_origin.csv",
        parent.parent / "results_overall.csv",
        "research/experiments/e11.py",
    ]
    return (
        {
            "temporal_dependence_diagnostics": diag,
            "block_bootstrap_cis": blocks,
            "tost_equivalence": tests,
        },
        ("e12_inference_comparison", figure(blocks)),
        files,
        dict(scipy=scipy.__version__, joint_equivalence=bool(tests.equivalent.all())),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
