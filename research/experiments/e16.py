"""Identification of reported workout losses and retrospective landmark sensitivity."""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

if __package__:
    from . import e03, e03c, e03d, e13, evidence
else:
    import e03
    import e03c
    import e03d
    import e13
    import evidence


def unique(frame):
    assigned = frame[frame.terminal.notna()]
    if assigned.duplicated(e03c.EVENT).any() or frame.duplicated(e03c.KEY).any():
        raise ValueError("Duplicated terminal or entry")
    if (assigned.terminal < assigned.entry).any():
        raise ValueError("Pre-entry terminal")


def link(frame, source, window):
    """Reconcile servicing reports against episode intervals, including open workouts."""
    entries = frame[e03c.KEY + ["terminal", "last_month"]].copy()
    entries["next_entry"] = entries.groupby("loan_id").entry.shift(-1)
    with duckdb.connect(config=evidence.DB) as db:
        db.register("entries", entries)
        db.read_parquet(source).create_view("silver")
        signals = db.sql(f"""
            WITH service AS (
              SELECT loan_id, date_diff('month', DATE '1970-01-01',period) AS t,
                     current_period_modification_costs AS cost, actual_loss,
                     zero_balance_code AS code
              FROM silver
            )
            SELECT loan_id, entry, count(*) AS months_seen,
                   count(cost) AS mod_reports, countif(cost<>0) AS mod_nonzero,
                   countif(t=terminal AND code<>'') AS linked,
                   countif(actual_loss IS NOT NULL AND t-entry<={window}
                           AND t IS DISTINCT FROM terminal) AS extra,
                   countif(actual_loss IS NOT NULL AND t-entry>{window}) AS late
            FROM entries JOIN service USING(loan_id)
            WHERE t BETWEEN entry AND last_month AND (next_entry IS NULL OR t<next_entry)
            GROUP BY loan_id,entry
        """).df()
    x = frame.merge(signals, on=e03c.KEY, how="left", validate="1:1")
    if not x.linked.eq(x.terminal.notna().astype(int)).all() or x.extra.sum():
        raise ValueError("Unreconciled terminal or additional loss posting")
    return x


def snapshot(frame, months):
    """Replay the owner at each entry-relative cutoff using only reports through it."""
    x = frame[
        [
            *e03c.KEY,
            "last_month",
            "cure",
            "terminal",
            "code",
            "ead",
            "rate",
            "pred",
            "actual_loss",
            "zero_balance_removal_upb",
            *e03c.REC,
            *e03c.COST,
        ]
    ].copy()
    end = np.minimum(x.entry + months, x.last_month)
    # The latest eligible entry at a terminal is determined by that month's prefix.
    # A later default cannot change ownership of an already visible terminal.
    visible = x.terminal.le(end)
    x.loc[
        ~visible, ["terminal", "actual_loss", "zero_balance_removal_upb", *e03c.REC, *e03c.COST]
    ] = np.nan
    x.loc[~visible, "code"] = None
    x["last_month"] = end
    x.loc[x.cure.gt(end), "cure"] = np.nan
    x["cured"] = x.cure.notna() & (x.terminal.isna() | x.cure.le(x.terminal))
    x["resolved"] = x.cured | (visible & x.code.isin(["01", "02", "03", "09", "15", "16", "96"]))
    return e03c.severity(x)


def supported(x):
    return x.resolved & x.actual_loss.notna() & x[e03c.REC].notna().all(axis=1)


def bounds(f):
    known = supported(f)
    lo = f.y.where(known, 0).mean()
    hi = f.y.where(known, 1).mean()
    point = f.y.fillna(0).mean()
    p = f.pred.mean()
    if not (0 <= lo <= point <= hi <= 1 and p > 0):
        raise ValueError("Invalid identification interval")
    return dict(
        episodes=len(f),
        loans=f.loan_id.nunique(),
        supported=known.sum(),
        missing=(~known).sum(),
        supported_mean=f.y[known].mean(),
        supported_oe=f.y[known].mean() / f.pred[known].mean(),
        predicted=p,
        lower=lo,
        point=point,
        upper=hi,
        oe_lower=lo / p,
        oe_point=point / p,
        oe_upper=hi / p,
    )


def audit(x):
    complete = x[e03c.REC].notna().all(axis=1)
    return dict(
        episodes=len(x),
        months_seen=x.months_seen.sum(),
        terminals=x.terminal.count(),
        repeated_assignments=x[x.terminal.notna()].duplicated(e03c.EVENT).sum(),
        late_loss_reports=int(x.late.sum()),
        post_cure=(x.cured & x.terminal.gt(x.cure)).sum(),
        actual_zero=x.actual_loss.eq(0).sum(),
        actual_positive=x.actual_loss.gt(0).sum(),
        actual_negative=x.actual_loss.lt(0).sum(),
        actual_missing=x.actual_loss.isna().sum(),
        recovery_zero=(complete & x.signed.eq(0)).sum(),
        recovery_positive=(complete & x.signed.lt(0)).sum(),
        recovery_reversal=(complete & x.signed.gt(0)).sum(),
        recovery_incomplete=(~complete).sum(),
        fallback_zero=x.fallback.sum(),
        fallback_with_mod=(x.fallback & x.mod_nonzero.gt(0)).sum(),
        fallback_no_mod_report=(x.fallback & x.mod_reports.eq(0)).sum(),
        supported_zero=(supported(x) & x.y.eq(0)).sum(),
        supported=supported(x).sum(),
    )


def metrics(f):
    values, scores = e03.estimates(f)
    values.pop("bias")
    values["mean_lgd"] = f.y.mean()
    scores["mean_lgd"] = (f.y - f.y.mean()).groupby(f.loan_id).sum() / len(f)
    return values, scores


def contrasts(f, months):
    short = snapshot(f, months)
    for policy in [
        "recorded_open_zero",
        "unsupported_zero",
        "unsupported_one",
        "mature_supported_open_zero",
        "resolved_only",
    ]:
        a, b = short.copy(), f.copy()
        if policy == "resolved_only":
            a = a[a.resolved]
        elif policy == "mature_supported_open_zero":
            a, b = a[supported(b)].copy(), b[supported(b)].copy()
            a["y"] = a.y.where(supported(a), 0)
        elif policy == "recorded_open_zero":
            a["y"] = a.y.fillna(0)
        else:
            for sample in [a, b]:
                sample["y"] = sample.y.where(supported(sample), int(policy == "unsupported_one"))
        left, ls = metrics(a)
        right, rs = metrics(b)
        row = dict(
            months=months,
            policy=policy,
            mature_n=len(b),
            landmark_n=len(a),
            loans=b.loan_id.nunique(),
            resolved=a.resolved.sum(),
            supported=supported(a).sum(),
            visible_terminals=a.terminal.count(),
        )
        for key, val in left.items():
            delta = val - right[key]
            row[key] = val
            row[key + "_full"] = right[key]
            row[key + "_shift"] = delta
            row[key + "_lo"], row[key + "_hi"] = e03.interval(
                delta, ls[key].sub(rs[key], fill_value=0)
            )
        yield row


def study(cfg):
    parent = json.loads(Path(cfg["parent"]).read_text())
    strict = json.loads(Path(parent["parent"]).read_text())
    source = json.loads(Path(strict["parent"]).read_text())
    history, terminals, archive = e03c.load(source)
    replay = e03c.verify(e03c.reconstruct(history, terminals, source), archive)
    f = replay[replay.rule == strict["rule"]]
    if len(f) != strict["episodes"] or f.reused.sum() != strict["repeats"]:
        raise ValueError("Strict replay drift")
    owned = next(x for rule, x in e03d.variants(f) if rule == parent["ownership"])
    unique(owned)
    all_rows = e13.prepare(
        link(owned, source["performance"], source["terminal_months"]),
        e03c.month(source["cutoff"]),
        parent["months"],
        parent["balance_split"],
    )
    oot = all_rows[all_rows.oot]
    rows, signals = [], []
    for cohort, g in [("all_splits", all_rows), ("oot", oot), *oot.groupby("cohort")]:
        for scope, sample in [("all", g), ("resolved", g[g.resolved])]:
            rows.append(dict(cohort=cohort, scope=scope, **bounds(sample)))
        for cause, sample in g.groupby("resolution_type"):
            signals.append(dict(cohort=cohort, cause=cause, **audit(sample)))
    mature = oot[oot.resolved & oot.cohort.eq("mature")]
    results = pd.DataFrame([r for h in cfg["landmarks"] for r in contrasts(mature, h)])
    panel = results[results.policy == "recorded_open_zero"]
    limits = bounds(mature)
    chart = evidence.panels(
        "Recovery evidence and landmark sensitivity",
        "Mature resolved OOT · recorded targets · open episodes assigned zero at landmarks",
        [
            (
                "Mean LGD · identification limits",
                ["Lower", "Recorded", "Upper"],
                [limits[k] for k in ("lower", "point", "upper")],
                ".2%",
            ),
            (
                "Mean LGD · report cutoff",
                [f"Month {h}" for h in panel.months] + ["Full"],
                [*panel.mean_lgd, mature.y.mean()],
                ".2%",
            ),
        ],
    )
    files = [
        cfg["parent"],
        parent["parent"],
        strict["parent"],
        source["archive"],
        *[f"research/experiments/{name}.py" for name in ("e03", "e03c", "e03d", "e13")],
        *sorted(Path().glob(source["performance"])),
    ]
    return (
        {
            "lgd_partial_identification_bounds": pd.DataFrame(rows),
            "artificial_truncation_eval": results,
            "cash_flow_signal_audit": pd.DataFrame(signals),
        },
        ("e16_lgd_identification", chart),
        files,
        dict(
            repeated_before=int(f.reused.sum()),
            repeated_after=int(owned[owned.terminal.notna()].duplicated(e03c.EVENT).sum()),
        ),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
