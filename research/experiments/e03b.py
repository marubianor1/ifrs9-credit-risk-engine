"""Read-only forensic audit of archived cure targets and terminal reuse."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

CONFIG = Path(__file__).parents[1] / "configs/e03b.json"
DB = {"threads": 1, "memory_limit": "512MB"}
KEY = ["loan_id", "default_episode_id"]
EVENT = ["loan_id", "terminal_date"]


def load(cfg):
    with duckdb.connect(config=DB) as db:
        db.read_parquet(cfg["episodes"]).create_view("e")
        db.read_parquet(cfg["performance"], hive_partitioning=True).create_view("s")
        return db.execute(
            """
            WITH history AS (
                SELECT e.loan_id, e.default_episode_id,
                    count(*) FILTER (WHERE s.period=e.terminal_date) AS matched,
                    max(s.actual_loss) FILTER (WHERE s.period=e.terminal_date) AS silver_loss,
                    max(s.cumulative_modification_costs) FILTER (WHERE s.period=e.terminal_date)
                        AS silver_mod,
                    count(s.miscellaneous_expenses) FILTER (WHERE s.period<=e.cure_date)
                        AS fee_observed,
                    count(s.delinquent_accrued_interest) FILTER (WHERE s.period<=e.cure_date)
                        AS interest_observed,
                    max(s.zero_balance_effective_date) FILTER (WHERE s.period=e.terminal_date)
                        AS effective,
                    max(s.zero_balance_code) FILTER (WHERE s.period=e.terminal_date) AS code,
                    count(*) FILTER (WHERE s.period BETWEEN e.cure_date-INTERVAL 2 MONTH
                        AND e.cure_date AND NOT (coalesce(s.delinquency_months>=3,false)
                        OR coalesce(s.current_loan_delinquency_status='RA',false)
                        OR coalesce(s.zero_balance_code IN ('02','03','09'),false))) AS clean,
                    count(*) FILTER (WHERE s.period<=e.cure_date AND
                        coalesce(s.current_period_modification_costs,0)<>0) AS mod_months,
                    count(*) FILTER (WHERE s.period<=e.cure_date AND
                        coalesce(s.miscellaneous_expenses,0)<>0) AS fee_months,
                    count(*) FILTER (WHERE s.period<=e.cure_date AND
                        coalesce(s.delinquent_accrued_interest,0)<>0) AS interest_months,
                    count(*) FILTER (WHERE s.period<=e.cure_date AND
                        coalesce(s.cumulative_modification_costs,0)<>0) AS cumulative_months
                FROM s JOIN e ON s.loan_id=e.loan_id AND s.vintage_year=e.vintage_year
                WHERE e.cured_flag AND e.split=? AND s.period BETWEEN e.default_date
                    AND coalesce(e.terminal_date,e.cure_date)
                GROUP BY 1,2
            )
            SELECT e.*, h.* EXCLUDE(loan_id,default_episode_id)
            FROM e LEFT JOIN history h USING(loan_id,default_episode_id)
            ORDER BY loan_id,default_date,default_episode_id
        """,
            [cfg["split"]],
        ).df()


def months(start, end):
    return 12 * (end.dt.year - start.dt.year) + end.dt.month - start.dt.month


def link(f, probation):
    f = f.sort_values(["loan_id", "default_date", "default_episode_id"]).reset_index(drop=True)
    if f.duplicated(KEY).any() or f.duplicated(["loan_id", "default_date"]).any():
        raise ValueError("Duplicate episode")
    loans = f.groupby("loan_id")
    f["lag"] = months(f.cure_date, f.terminal_date).where(f.cured_flag)
    f["next_default"] = loans.default_date.shift(-1)
    gap = months(f.cure_date, f.next_default)
    f["overlap"] = f.cured_flag & (gap > 0) & (f.next_default <= f.terminal_date)
    f["same_terminal"] = f.overlap & (loans.terminal_date.shift(-1) == f.terminal_date)
    f["linked"] = f.cured_flag & gap.between(1, probation)
    f["chain"] = (~loans.linked.shift(fill_value=False)).cumsum()
    f["reused"] = f.terminal_date.notna() & f.duplicated(EVENT, keep="last")
    return f


def audit(f, cfg):
    f = link(f, cfg["probation_months"])
    f["y"] = f.realized_lgd_model_target
    f["strict"] = f.y.mask(f.lag > 0, 0.0)
    f["scope"] = f.split.eq(cfg["split"])
    cures = f[f.scope & f.cured_flag].copy()
    terminal = cures.terminal_date.notna()
    if (
        cures.matched.isna().any()
        or (cures.matched != terminal.astype(int)).any()
        or not (cures.code[terminal] == cures.zero_balance_code[terminal]).all()
        or not np.allclose(cures.actual_loss, cures.silver_loss, equal_nan=True, rtol=0)
        or not np.allclose(
            cures.cumulative_modification_costs, cures.silver_mod, equal_nan=True, rtol=0
        )
        or (cures.lag < 0).any()
        or (cures.resolution_date != cures.cure_date).any()
        or (f.resolved_flag != f.y.notna()).any()
        or (f[["default_date", "resolution_date", "terminal_date"]] > pd.Timestamp(cfg["cutoff"]))
        .any()
        .any()
    ):
        raise ValueError("Unreconciled source, cutoff or episode flags")
    fields = [
        "net_sale_proceeds",
        "mi_recoveries",
        "non_mi_recoveries",
        "total_expenses",
        "delinquent_accrued_interest",
        "bankruptcy_cramdown_costs",
        "cumulative_modification_costs",
    ]
    fallback = cures[fields].fillna(0).abs().sum(axis=1).eq(0) & cures.actual_loss.isna()
    if not fallback.equals(cures.cure_lgd_fallback_used):
        raise ValueError("Archived fallback not reproduced")
    cures["evidence"] = np.select(
        [
            cures.same_terminal,
            cures.overlap,
            cures.effective.le(cures.cure_date),
            cures.actual_loss.gt(0),
            cures.cumulative_modification_costs.fillna(0).ne(0),
        ],
        [
            "shared_redefault",
            "intervening_default",
            "effective_by_cure",
            "reported_loss_no_link",
            "modification_no_link",
        ],
        default="unclassified",
    )
    cures["availability"] = np.select(
        [
            ~terminal,
            cures[fields].isna().all(axis=1),
            fallback,
            cures.actual_loss.eq(0),
            cures.actual_loss.lt(0),
        ],
        [
            "no_terminal",
            "all_components_missing",
            "recorded_zero_or_partial",
            "reported_zero",
            "reported_gain",
        ],
        default="other",
    )
    return f, cures


def reconcile(c, edges):
    positive = c[c.y > 0]
    later = positive[positive.lag > 0].copy()
    later["lag_band"] = pd.cut(later.lag, edges)
    zero = c[c.y == 0]
    rows = []

    def add(dim, key, g):
        lag = g.lag.dropna()
        rows.append(
            dict(
                dimension=dim,
                group=str(key),
                episodes=len(g),
                loans=g.loan_id.nunique(),
                terminals=len(lag),
                lag_min=lag.min(),
                lag_p25=lag.quantile(0.25),
                lag_median=lag.median(),
                lag_p75=lag.quantile(0.75),
                lag_p90=lag.quantile(0.9),
                lag_max=lag.max(),
                lag_mean=lag.mean(),
                shared=g.same_terminal.sum(),
                effective_known=g.effective.notna().sum(),
                effective_before_report=(g.effective < g.terminal_date).sum(),
                any_fee_record=g.fee_observed.gt(0).sum(),
                any_interest_record=g.interest_observed.gt(0).sum(),
                effective_by_cure=(g.effective <= g.cure_date).sum(),
                reported_loss=g.actual_loss.gt(0).sum(),
                reported_zero=g.actual_loss.eq(0).sum(),
                reported_gain=g.actual_loss.lt(0).sum(),
                missing_loss=g.actual_loss.isna().sum(),
                fallback=g.cure_lgd_fallback_used.sum(),
                three_clean=g.clean.eq(3).sum(),
                two_clean=g.clean.eq(2).sum(),
                fee_signal=g.fee_months.gt(0).sum(),
                interest_signal=g.interest_months.gt(0).sum(),
                mod_signal=g.mod_months.gt(0).sum(),
                cumulative_signal=g.cumulative_months.gt(0).sum(),
                terminal_mod=g.cumulative_modification_costs.fillna(0).ne(0).sum(),
                realized=g.y.mean(),
            )
        )

    for key, g in [
        ("all", c),
        ("positive", positive),
        ("same_month", positive[positive.lag == 0]),
        ("post_cure", later),
        ("zero", zero),
        ("fallback", zero[zero.cure_lgd_fallback_used]),
    ]:
        add("cures", key, g)
    for dim, sample in [
        ("lag_band", later),
        ("evidence", later),
        ("zero_balance_code", later),
        ("availability", zero),
    ]:
        for key, g in sample.groupby(dim, observed=False):
            add(dim, key, g)
    return pd.DataFrame(rows)


def duplicates(f, c):
    rows = []
    for name, g in [
        ("all_splits", f),
        ("OOT", f[f.scope]),
        ("OOT_cures", c),
        ("positive_post_cure", c[(c.y > 0) & (c.lag > 0)]),
    ]:
        t = g[g.terminal_date.notna()]
        extra = t[t.reused]
        rows.append(
            dict(
                scope=name,
                episodes=len(g),
                with_terminal=len(t),
                unique_terminals=len(t.drop_duplicates(EVENT)),
                repeats_within_scope=t.duplicated(EVENT).sum(),
                reassigned_to_later_episode=len(extra),
                shared_events=len(extra.drop_duplicates(EVENT)),
                shared_with_next=t.same_terminal.sum(),
                linked_within_probation=g.linked.sum(),
                repeated_actual_loss_rows=extra.actual_loss.notna().sum(),
                repeated_positive_loss=extra.actual_loss.clip(lower=0).sum(),
                repeated_abs_recoveries=extra.signed_recoveries.abs().sum(),
                repeated_abs_modification=extra.cumulative_modification_costs.abs().sum(),
            )
        )
    return pd.DataFrame(rows)


def sensitivity(f, cfg):
    """One first-default forecast per chain, last resolution discounted to the anchor."""
    first = f.drop_duplicates("chain").set_index("chain")
    last = f.drop_duplicates("chain", keep="last").set_index("chain")
    elapsed = months(first.default_date, last.default_date)
    final_rate = first.current_interest_rate_at_default.fillna(first.original_interest_rate).fillna(
        0
    )
    rolled = (
        last.strict
        * last.lgd_exposure_basis
        / (1 + final_rate / 1200) ** elapsed
        / first.ead_at_default
    )
    first["consolidated"] = rolled.clip(0, 1).where(elapsed > 0, first.strict)
    complete = ~last.cured_flag | (
        months(last.cure_date, pd.Series(pd.Timestamp(cfg["cutoff"]), index=last.index))
        >= cfg["probation_months"]
    )
    first["merged"] = elapsed > 0
    first["cross_split"] = first.split != last.split
    eligible = first[first.scope & first.y.notna()]
    paired = eligible[complete.loc[eligible.index] & eligible.consolidated.notna()]
    rows = []
    for scope, g, targets in [
        ("resolved_episodes", f[f.scope & f.y.notna()], ["y", "strict"]),
        ("matched_chains", paired, ["y", "strict", "consolidated"]),
    ]:
        p = g.predicted_lgd
        for target in targets:
            y = g[target]
            row = dict(
                scope=scope,
                target={"y": "archived", "strict": "truncated", "consolidated": "consolidated"}[
                    target
                ],
                n=len(g),
                loans=g.loan_id.nunique(),
                predicted=p.mean(),
                realized=y.mean(),
                mae=(p - y).abs().mean(),
                bias=(p - y).mean(),
                changed=(abs(y - g.y) > 1e-12).sum(),
            )
            if scope == "matched_chains":
                row.update(
                    candidate_anchors=len(eligible),
                    merged=g.merged.sum(),
                    cross_split=g.cross_split.sum(),
                )
            for key, x in {
                "mean": y - g.y,
                "mae": (p - y).abs() - (p - g.y).abs(),
                "bias": g.y - y,
            }.items():
                scores = (x - x.mean()).groupby(g.loan_id).sum() / len(x)
                n = len(scores)
                half = 1.96 * np.sqrt(n / (n - 1) * (scores**2).sum()) if n > 1 else np.nan
                row[key + "_change"] = x.mean()
                row[key + "_lo"] = x.mean() - half
                row[key + "_hi"] = x.mean() + half
            rows.append(row)
    return pd.DataFrame(rows)


def figure(rec, comparison):
    lag = rec[rec.dimension == "lag_band"]
    paired = comparison[comparison.scope == "matched_chains"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="442" '
        'viewBox="0 0 1040 442" role="img">',
        "<title>Post-cure terminal lags and LGD target sensitivity</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" font-size="15" fill="#163047">',
        '<text x="35" y="40" font-size="24" font-weight="bold">Cure timing and LGD</text>',
        '<text x="35" y="84" font-size="18">A   Months from cure to terminal record</text>',
        '<text x="552" y="84" font-size="18">B   Mean LGD on matched chains</text>',
    ]
    for j, (table, col) in enumerate([(lag, "episodes"), (paired, "realized")]):
        left = 80 + 515 * j
        top = (
            max(40, 40 * np.ceil(table.episodes.max() / 40))
            if not j
            else max(0.4, paired.predicted.max() * 1.1)
        )
        for i in range(5):
            y = 332 - i * 51
            tick = f"{top*i/4:.0f}" if not j else f"{top*i/4:.0%}"
            svg.append(f'<path d="M{left} {y}h400" stroke="#cbd7e1"/>')
            svg.append(f'<text x="{left-9}" y="{y+5}" text-anchor="end">{tick}</text>')
        for k, r in enumerate(table.itertuples()):
            x = left + 400 * (k + 0.5) / len(table)
            v = getattr(r, col)
            h = 204 * v / top
            label = r.target.capitalize() if j else r.group.replace(" ", "")
            value = f"{v:.2%}" if j else str(v)
            color = "#00746b" if j else "#335879"
            svg.append(
                f'<rect x="{x-24}" y="{332-h:.2f}" width="48" height="{h:.2f}" ' f'fill="{color}"/>'
            )
            svg.append(f'<text x="{x}" y="{324-h:.2f}" text-anchor="middle">{value}</text>')
            svg.append(f'<text x="{x}" y="356" font-size="14" text-anchor="middle">{label}</text>')
    p = paired.predicted.iloc[0]
    svg.append(
        f'<path d="M595 {332-204*p/top:.2f}h400" stroke="#b44916" '
        'stroke-width="2" stroke-dasharray="6 3"/>'
    )
    svg.append(f'<text x="80" y="405">Positive-loss cures · n = {lag.episodes.sum():,}</text>')
    svg.append(
        f'<text x="595" y="405">n = {paired.n.iloc[0]:,} · dashed line = '
        f"frozen prediction ({p:.2%})</text>"
    )
    return "\n".join(svg + ["</g></svg>"])


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(config, output):
    cfg = json.loads(config.read_text())
    f, c = audit(load(cfg), cfg)
    rec = reconcile(c, cfg["lag_edges"])
    comparison = sensitivity(f, cfg)
    output.mkdir(parents=True, exist_ok=True)
    files = []
    for name, table in [
        ("post_cure_reconciliation", rec),
        ("redefault_duplication_diagnostics", duplicates(f, c)),
        ("target_sensitivity_comparison", comparison),
    ]:
        path = output / (name + ".csv")
        table.to_csv(path, index=False, float_format="%.12f")
        files.append(path)
    chart = output / "cure_lgd_integrity.svg"
    chart.write_text(figure(rec, comparison))
    manifest = dict(
        config=cfg,
        config_sha256=digest(config),
        code_sha256=digest(Path(__file__)),
        episodes_sha256=digest(Path(cfg["episodes"])),
        duckdb_settings=DB,
        performance_sha256={str(p): digest(p) for p in sorted(Path().glob(cfg["performance"]))},
        versions={m.__name__: m.__version__ for m in (duckdb, pd, np)},
        output_sha256={p.name: digest(p) for p in files + [chart]},
    )
    (output / "input.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--output", type=Path, default=Path("reports/e03b"))
    args = parser.parse_args()
    start = time.perf_counter()
    run(args.config, args.output)
    print(f"Elapsed {time.perf_counter()-start:.3f}s")
