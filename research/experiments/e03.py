"""Frozen LGD episode audit. All estimates are episode weighted."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

CONFIG = Path(__file__).parents[1] / "configs/e03.json"
DB = {"threads": 1, "memory_limit": "512MB"}


def read_episodes(path):
    with duckdb.connect(config=DB) as db:
        db.read_parquet(str(path)).create_view("episodes")
        return db.sql("""
            SELECT loan_id, default_episode_id, default_date, resolution_date,
                   split, vintage_year, resolved_flag, resolution_type, cured_flag,
                   months_to_resolution, terminal_date, cure_lgd_fallback_used,
                   predicted_cure_probability AS p, predicted_cure_lgd AS c,
                   predicted_non_cure_lgd AS s, predicted_lgd AS pred,
                   expected_lgd_calibration_factor AS factor,
                   realized_lgd_model_target AS y
            FROM episodes ORDER BY loan_id, default_episode_id
        """).df()


def audit(data, cutoff):
    """Separate available calendar follow-up from observed duration."""
    f = data.copy()
    start = f.default_date
    resolved = f.resolved_flag
    f["year"] = start.dt.year
    f["age"] = (cutoff.year - start.dt.year) * 12 + cutoff.month - start.dt.month
    end = f.resolution_date
    duration = (end.dt.year - start.dt.year) * 12 + end.dt.month - start.dt.month
    if (
        f[["loan_id", "default_episode_id", "default_date", "resolved_flag", "cured_flag"]]
        .isna()
        .any()
        .any()
        or f.duplicated(["loan_id", "default_episode_id"]).any()
        or (start > cutoff).any()
        or (resolved != f.y.notna()).any()
        or (resolved != (f.resolution_type != "UNRESOLVED")).any()
        or (f.cured_flag != (f.resolution_type == "CURE")).any()
        or not duration[resolved].between(0, f.age[resolved]).all()
        or not np.array_equal(duration[resolved], f.months_to_resolution[resolved])
        or (end[resolved] > cutoff).any()
        or (f.terminal_date > cutoff).any()
        or not f.y[resolved].between(0, 1).all()
        or not f[["p", "c", "s", "pred"]].apply(lambda x: x.between(0, 1)).all().all()
    ):
        raise ValueError("Inconsistent episode, date or LGD")
    f["later_terminal"] = f.cured_flag & (f.terminal_date > end)
    return f


def components(f):
    """Replace estimated cure weights with observed branches before replacing severity."""
    z = f.cured_flag.astype(float)
    mixture = f.p * f.c + (1 - f.p) * f.s
    result = pd.DataFrame(
        {
            "probability": (f.p - z) * (f.c - f.s),
            "non_cure_severity": (1 - z) * (f.s - f.y),
            "cure_severity": z * (f.c - f.y),
            "calibration": f.pred - mixture,
        }
    )
    np.testing.assert_allclose((mixture * f.factor).clip(0, 1), f.pred, atol=1e-12, rtol=0)
    np.testing.assert_allclose(result.sum(axis=1), f.pred - f.y, atol=1e-12, rtol=0)
    return result


def interval(value, influence):
    """Normal interval using summed loan influence, already scaled by sample size."""
    g = len(influence)
    half = 1.96 * np.sqrt(g / (g - 1) * np.square(influence).sum()) if g > 1 else np.nan
    return value - half, value + half


def estimates(f):
    error = f.pred - f.y
    ratio = f.y.mean() / f.pred.mean()
    rmse = np.sqrt((error**2).mean())
    values = dict(bias=error.mean(), mae=error.abs().mean(), rmse=rmse, oe=ratio)
    influence = pd.DataFrame(
        {
            "bias": error - values["bias"],
            "mae": error.abs() - values["mae"],
            "rmse": (error**2 - rmse**2) / (2 * rmse) if rmse else error * 0,
            "oe": (f.y - ratio * f.pred) / f.pred.mean(),
        }
    ).groupby(f.loan_id).sum() / len(f)
    return values, influence


def selection(f, dimension, group, reference=None):
    r = f[f.resolved_flag]
    result = dict(
        dimension=dimension,
        group=group,
        episodes=len(f),
        resolved=len(r),
        unresolved=len(f) - len(r),
        predicted_all=f.pred.mean(),
        target_min=f.y.fillna(0).mean(),
        target_max=f.y.fillna(1).mean(),
        predicted=r.pred.mean(),
        realized=r.y.mean(),
        loans=r.loan_id.nunique(),
    )
    if r.empty:
        return result
    values, scores = estimates(r)
    for name, value in values.items():
        result[name] = value
        result[name + "_lo"], result[name + "_hi"] = interval(value, scores[name])
        if reference is not None:
            base, base_scores = reference
            delta = value - base[name]
            diff = scores[name].sub(base_scores[name], fill_value=0)
            result[name + "_change"] = delta
            result[name + "_change_lo"], result[name + "_change_hi"] = interval(delta, diff)
    return result


def decomposition(r, group):
    parts = components(r)
    parts["total"] = r.pred - r.y
    parts["cure_rate_error"] = r.p - r.cured_flag.astype(float)
    parts["conditional_non_cure_error"] = (r.s - r.y).where(~r.cured_flag)
    parts["conditional_cure_error"] = (r.c - r.y).where(r.cured_flag)
    for name, series in parts.items():
        x = series.dropna()
        if x.empty:
            continue
        score = (x - x.mean()).groupby(r.loan_id).sum() / len(x)
        lo, hi = interval(x.mean(), score)
        yield dict(
            group=group,
            component=name,
            episodes=len(x),
            loans=len(score),
            estimate=x.mean(),
            lower95=lo,
            upper95=hi,
        )


def cohort(f, split, year, cfg):
    r = f[f.resolved_flag]
    d = r.months_to_resolution
    row = dict(
        split=split,
        default_year=year,
        episodes=len(f),
        resolved=len(r),
        unresolved=len(f) - len(r),
        resolved_share=len(r) / len(f),
        unresolved_share=1 - len(r) / len(f),
        min_followup=f.age.min(),
        max_followup=f.age.max(),
        cures=r.cured_flag.sum(),
        later_terminal=r.later_terminal.sum(),
        positive_later_terminal=(r.later_terminal & (r.y > 0)).sum(),
        cure_fallback=r.cure_lgd_fallback_used.sum(),
        over_60m=(d > 60).sum(),
        predicted=r.pred.mean(),
        realized=r.y.mean(),
    )
    for q in (25, 50, 75, 90):
        row[f"months_p{q}"] = d.quantile(q / 100)
    for h in cfg["maturity_months"]:
        eligible = f.age >= h
        row[f"eligible_{h}m"] = eligible.sum()
        row[f"resolved_by_{h}m_share"] = (f.resolved_flag & (f.months_to_resolution <= h))[
            eligible
        ].mean()
    return row


def study(f, cfg):
    summary = [cohort(g, s, y, cfg) for (s, y), g in f.groupby(["split", "year"])]
    oot = f[f.split == cfg["split"]].copy()
    r = oot[oot.resolved_flag].copy()
    reference = estimates(r)
    rows = [selection(oot, "split", cfg["split"])]
    parts = list(decomposition(r, "all_resolved"))
    for h in cfg["maturity_months"]:
        mature = oot[oot.age >= h]
        label = f"at_least_{h}m"
        rows.append(selection(mature, "followup", label, reference))
        if mature.resolved_flag.any():
            parts.extend(decomposition(mature[mature.resolved_flag], label))
        if h == cfg["primary_months"]:
            rows.append(selection(oot[oot.age < h], "followup", f"under_{h}m", reference))
            complete = oot.groupby("year").age.transform("min") >= h
            rows.append(selection(oot[complete], "whole_year", label, reference))
    r["workout"] = pd.cut(
        r.months_to_resolution, [-1, 11, 23, 35, np.inf], labels=["0-11", "12-23", "24-35", "36+"]
    )
    r["loss"] = np.where(r.y == 0, "zero", "positive")
    r["branch_loss"] = np.where(r.cured_flag, "cure_", "non_cure_") + r.loss
    r["timing"] = np.where(r.later_terminal, "later_terminal", "no_later_terminal")
    for dim in (
        "year",
        "vintage_year",
        "resolution_type",
        "workout",
        "loss",
        "branch_loss",
        "timing",
    ):
        sample = oot if dim in ("year", "vintage_year") else r
        for key, g in sample.groupby(dim, observed=True, dropna=False):
            rows.append(selection(g, dim, str(key)))
    for key, g in r.groupby("year"):
        parts.extend(decomposition(g, str(key)))
    return pd.DataFrame(summary), pd.DataFrame(parts), pd.DataFrame(rows)


def figure(summary, diagnostics, split):
    cohort_data = summary[summary.split == split]
    workout = diagnostics[diagnostics.dimension == "workout"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="490" '
        'viewBox="0 0 1020 490" role="img">',
        "<title>OOT resolution shares and resolved LGD by workout duration</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" font-size="14" fill="#182e43">',
        '<text x="35" y="38" font-size="24" font-weight="bold">Workouts and LGD</text>',
        '<text x="35" y="66">OOT defaults · equal weights · n = resolved episodes</text>',
    ]
    for j, (frame, title) in enumerate(
        [
            (cohort_data, "A   Resolution by default year"),
            (workout, "B   LGD by months to resolution"),
        ]
    ):
        left = 78 + 498 * j
        svg.append(f'<text x="{left}" y="111" font-size="18">{title}</text>')
        for tick in range(0, 101, 25):
            y = 359 - 2.1 * tick
            svg.append(f'<path d="M{left} {y}h400" stroke="#d4dee6"/>')
            svg.append(f'<text x="{left-9}" y="{y+5}" text-anchor="end">{tick}%</text>')
        for i, row in enumerate(frame.itertuples()):
            x = left + 400 * (i + 0.5) / len(frame)
            label = row.group if j else row.default_year
            svg.append(f'<text x="{x}" y="383" text-anchor="middle">{label}</text>')
            svg.append(f'<text x="{x}" y="403" text-anchor="middle">n={row.resolved:,}</text>')
            bars = (
                [(x, row.resolved_share, "#325771")]
                if not j
                else [(x - 19, row.predicted, "#ae4617"), (x + 19, row.realized, "#00776c")]
            )
            for mid, value, color in bars:
                h = 210 * value
                svg.append(
                    f'<rect x="{mid-17}" y="{359-h:.2f}" width="34" height="{h:.2f}" '
                    f'fill="{color}"/>'
                )
                svg.append(
                    f'<text x="{mid}" y="{352-h:.2f}" text-anchor="middle" '
                    f'font-size="12">{100*value:.1f}</text>'
                )
    for x, color, name in [
        (80, "#325771", "Resolved share"),
        (600, "#ae4617", "Predicted"),
        (790, "#00776c", "Realized"),
    ]:
        svg.append(
            f'<rect x="{x}" y="440" width="16" height="16" fill="{color}"/>'
            f'<text x="{x+24}" y="454">{name}</text>'
        )
    return "\n".join(svg + ["</g></svg>"])


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(config, output):
    cfg = json.loads(config.read_text())
    root = Path(cfg["artifact_dir"])
    source = root / "lgd_episodes.parquet"
    archive = root / "backtesting_split.csv"
    snapshot = root / "config_snapshot.json"
    f = audit(read_episodes(source), pd.Timestamp(cfg["cutoff"]))
    summary, parts, diag = study(f, cfg)
    expected = pd.read_csv(archive).set_index("split").loc[cfg["split"]]
    for key, old in {
        "episodes": "default_episodes",
        "resolved": "resolved_defaults",
        "predicted": "predicted_lgd",
        "realized": "realized_mean_lgd",
        "mae": "mae",
        "rmse": "rmse",
        "oe": "oe_ratio",
    }.items():
        np.testing.assert_allclose(diag.iloc[0][key], expected[old], atol=1e-12, rtol=0)
    output.mkdir(parents=True, exist_ok=True)
    files = []
    for name, table in [
        ("cohort_maturity_summary", summary),
        ("lgd_decomposition", parts),
        ("resolution_selection_diagnostics", diag),
    ]:
        path = output / (name + ".csv")
        table.to_csv(path, index=False, float_format="%.12f")
        files.append(path)
    chart = output / "lgd_maturity_and_bias.svg"
    chart.write_text(figure(summary, diag, cfg["split"]))
    manifest = dict(
        config=cfg,
        duckdb_settings=DB,
        versions={m.__name__: m.__version__ for m in (duckdb, pd, np)},
        input_sha256={
            p.name: digest(p) for p in [source, archive, snapshot, config, Path(__file__)]
        },
        output_sha256={p.name: digest(p) for p in files + [chart]},
    )
    (output / "input.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--output", type=Path, default=Path("reports/e03"))
    args = parser.parse_args()
    start = time.perf_counter()
    run(args.config, args.output)
    print(f"Elapsed {time.perf_counter()-start:.3f}s")
