"""Frozen EAD diagnostics and quarterly SICR migration sensitivity."""

import duckdb
import numpy as np
import pandas as pd

if __package__:
    from . import evidence
else:
    import evidence

METHODS = {
    "current_balance": "predicted_ead_current_balance",
    "contractual_amortization": "predicted_ead_contractual",
    "empirical": "predicted_ead_empirical_model",
}


def exposure(f):
    rows = []
    for h, block in [("all", f), *f.groupby("months_to_default_band", observed=True)]:
        for segment, g in [("all", block), *block.groupby("current_ltv_band", observed=True)]:
            for method, col in METHODS.items():
                error = g[col] - g.ead_at_default
                rows.append(
                    dict(
                        horizon=h,
                        ltv=segment,
                        method=method,
                        n=len(g),
                        loans=g.loan_id.nunique(),
                        bias=error.mean(),
                        mae=error.abs().mean(),
                        rmse=np.sqrt((error**2).mean()),
                    )
                )
    out = pd.DataFrame(rows)
    for metric in ("mae", "rmse"):
        out["best_" + metric] = out[metric].eq(
            out.groupby(["horizon", "ltv"])[metric].transform("min")
        )
    return out


def stages(f, relative, absolute):
    """A trigger carries through up to two subsequent consecutive clean months."""
    pd_trigger = np.zeros(len(f), dtype=bool)
    if relative is not None:
        pd_trigger |= f.ratio.to_numpy() >= relative
    if absolute is not None:
        pd_trigger |= f.delta.to_numpy() >= absolute
    raw = f.fixed.to_numpy() | (f.available.to_numpy() & pd_trigger)
    default = f.active.to_numpy()
    stage2 = raw & ~default
    adjacent = (f.loan_id.eq(f.loan_id.shift()) & f.t.diff().eq(1)).to_numpy()
    for _ in range(2):
        stage2 |= adjacent & ~default & np.roll(stage2, 1)
    return np.where(default, 3, np.where(stage2, 2, 1))


def sensitivity(f, cfg):
    kept = f.t.mod(3).eq(0)
    q = f.loc[kept, ["loan_id", "t", "stage", "ead"]].reset_index(drop=True)
    consecutive = (q.loan_id.eq(q.loan_id.shift()) & q.t.diff().eq(3)).to_numpy()
    scope = q.t.ge(pd.Timestamp(cfg["start"]).year * 12 + pd.Timestamp(cfg["start"]).month)
    periods = [("pooled", scope.to_numpy())]
    for t in sorted(q.t[scope].unique()):
        periods.append((f"{(t-1)//12}-Q{(t-1)%12//3+1}", q.t.eq(t).to_numpy()))
    archived = q.stage.to_numpy()
    rows = []
    for name, (rel, absolute) in cfg["rules"].items():
        st = stages(f, rel, absolute)[kept.to_numpy()]
        if name == "base_2x":
            assert np.array_equal(st[scope], archived[scope])
        prior = np.roll(st, 1)
        for label, m in periods:
            one = m & consecutive & (prior == 1)
            two = m & consecutive & (prior == 2)
            up = m & (archived == 1) & (st == 2)
            down = m & (archived == 2) & (st == 1)
            rows.append(
                dict(
                    rule=name,
                    period=label,
                    n=m.sum(),
                    stage2=(st[m] == 2).sum(),
                    stage2_share=(st[m] == 2).mean(),
                    stage2_ead=q.ead[m & (st == 2)].sum(),
                    prior_stage1=one.sum(),
                    prior_stage2=two.sum(),
                    migration_1_to_2=(st[one] == 2).mean(),
                    migration_2_to_1=(st[two] == 1).mean(),
                    added_vs_archive=up.sum(),
                    removed_vs_archive=down.sum(),
                    flip_rate=(up.sum() + down.sum()) / m.sum(),
                )
            )
    out = pd.DataFrame(rows)
    vol = out[out.period != "pooled"].groupby("rule").stage2_share.std()
    out["quarterly_share_sd"] = out.rule.map(vol)
    return out


def study(cfg):
    with duckdb.connect(config=evidence.DB) as db:
        db.read_parquet(cfg["ead"]).create_view("ead_data")
        db.read_parquet(cfg["staging"]).create_view("staging")
        ead = db.sql("""
            SELECT loan_id, months_to_default_band, current_ltv_band,ead_at_default,
                predicted_ead_current_balance,predicted_ead_contractual,
                predicted_ead_empirical_model
            FROM ead_data WHERE split='OOT' AND target_observable
            ORDER BY loan_id,as_of_date
        """).df()
        assert not ead.isna().any().any()
        perf = exposure(ead)
        f = db.execute(
            """
            SELECT loan_id,year(as_of_date)*12+month(as_of_date) AS t,
                pd_relative_change AS ratio,pd_absolute_change AS delta,
                origination_baseline_available AS available,
                (sicr_rating_downgrade OR sicr_dpd_backstop OR
                 sicr_other_credit_deterioration) AS fixed,
                active_default_state AS active, stage,ead_current AS ead
            FROM staging WHERE hash(loan_id,?)%100 < ? AND as_of_date BETWEEN
                CAST(? AS DATE)-INTERVAL 6 MONTH AND CAST(? AS DATE)
            ORDER BY loan_id,as_of_date
        """,
            [cfg["seed"], cfg["staging_percent"], cfg["start"], cfg["end"]],
        ).df()
    sicr = sensitivity(f, cfg)
    buckets = ["0-3", "4-6", "7-12", "13-24", "25-60"]
    p = perf[(perf.ltv == "all") & (perf.method == "contractual_amortization")].set_index("horizon")
    s = sicr[sicr.period == "pooled"]
    svg = evidence.panels(
        "Exposure and staging sensitivity",
        "OOT · full exposure sample and seeded quarterly staging sample",
        [
            ("Contractual MAE ($) · months to default", buckets, p.loc[buckets, "mae"], ",.0f"),
            ("Stage 2 share", s.rule, s.stage2_share, ".2%"),
        ],
    )
    return (
        {"ead_segment_horizon_eval": perf, "sicr_threshold_sensitivity": sicr},
        ("ead_sicr_robustness", svg),
        [cfg["ead"], cfg["staging"], "config/sicr.yaml"],
        {},
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
