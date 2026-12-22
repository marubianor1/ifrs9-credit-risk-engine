"""Retrospective survival and cure diagnostics on uniquely assigned episodes."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

if __package__:
    from . import e03, e03c, e03d, evidence
else:
    import e03
    import e03c
    import e03d
    import evidence


def prepare(frame, cutoff, horizon, split):
    f = frame.copy()
    f["age"] = cutoff - f.entry
    f["band"] = np.where(f.ead >= split, "higher", "lower")
    f["fallback"] = (
        f.cured & f.actual_loss.isna() & f[e03c.COST + e03c.REC].fillna(0).abs().sum(axis=1).eq(0)
    )
    end = f.cure.where(f.cured, f.terminal).where(f.resolved, f.last_month)
    f["stop"] = (end - f.entry).clip(upper=horizon).astype(int)
    f["event"] = f.resolved & ((end - f.entry) <= horizon)
    f["cohort"] = np.where(f.age >= horizon, "mature", "immature")
    return f


def curve(f, horizon):
    """Return survivor, event mass, loss mass and cure mass, including month zero."""
    result = []
    survival = 1.0
    for month in range(horizon + 1):
        risk = (f.stop >= month).sum()
        events = f[f.event & (f.stop == month)]
        unit = survival / risk if risk else 0.0
        mass = unit * len(events)
        survival -= mass
        result.append([survival, mass, unit * events.y.sum(), unit * events.cured.sum()])
    return np.array(result)


def parts(f):
    """Estimate cure incidence without treating missing cure losses as economic zeros."""
    cure = f[f.cured]
    liq = f[f.liquidated]
    other = f[~(f.cured | f.liquidated)]
    p = len(cure) / (len(cure) + len(liq))
    q = len(other) / len(f)
    observed = cure.loc[~cure.fallback, "y"]
    if observed.empty or liq.empty:
        raise ValueError("Insufficient severity evidence")
    conditional = p * observed.mean() + (1 - p) * liq.y.mean()
    return dict(
        p_cure_given_cure_or_liq=p,
        p_other=q,
        cure_severity=observed.mean(),
        liquidation_severity=liq.y.mean(),
        other_severity=other.y.mean() if q else 0.0,
        cure_evidence=len(observed),
        liquidations=len(liq),
        two_part=(1 - q) * conditional + (q * other.y.mean() if q else 0.0),
    )


def fit(train, test, horizon):
    audit = []
    for band, h in train.groupby("band"):
        km = curve(h, horizon)
        mass, loss, cures = km[:, 1:].sum(axis=0)
        np.testing.assert_allclose(km[-1, 0] + mass, 1, atol=1e-12, rtol=0)
        resolved = h[h.event & (h.age >= horizon)]
        params = parts(resolved)
        idx = test.band == band
        test.loc[idx, "survival"] = loss / mass
        test.loc[idx, "two_part"] = params["two_part"]
        test.loc[idx, "p_cure"] = cures
        test.loc[idx, "part_cure"] = (1 - params["p_other"]) * params["p_cure_given_cure_or_liq"]
        # Conditional loss among future resolutions, excluding the censoring month.
        tail = np.cumsum(km[::-1, 1:3], axis=0)[::-1] - km[:, 1:3]
        future = np.divide(
            tail[:, 1], tail[:, 0], out=np.full(horizon + 1, np.nan), where=tail[:, 0] > 1e-12
        )
        test.loc[idx, "future"] = future[test.loc[idx, "stop"].to_numpy()]
        audit.append(
            dict(
                band=band,
                n=len(h),
                censored=(~h.event).sum(),
                at_horizon=(h.stop == horizon).sum(),
                km_open=km[-1, 0],
                km_cure=cures,
                km_lgd=loss / mass,
                mature_resolved=len(resolved),
                missing_cure=resolved.fallback.sum(),
                **params,
            )
        )
    return audit


def compare(f, cohort, scope):
    rows = []
    for source, label in [("pred", "lgd_v1_2"), ("survival", "survival"), ("two_part", "two_part")]:
        g = f.assign(pred=f[source])
        values, scores = e03.estimates(g)
        if source == "pred":
            base, ref = values, scores
        row = dict(
            cohort=cohort,
            scope=scope,
            model=label,
            n=len(g),
            loans=g.loan_id.nunique(),
            observed=g.y.mean(),
            predicted=g.pred.mean(),
            **values,
        )
        for key, val in values.items():
            row[key + "_lo"], row[key + "_hi"] = e03.interval(val, scores[key])
            delta = val - base[key]
            row[key + "_change"] = delta
            row[key + "_change_lo"], row[key + "_change_hi"] = e03.interval(
                delta, scores[key] - ref[key]
            )
        rows.append(row)
    return rows


def study(cfg):
    parent = json.loads(Path(cfg["parent"]).read_text())
    source = json.loads(Path(parent["parent"]).read_text())
    timeline, terminals, archive = e03c.load(source)
    replay = e03c.verify(e03c.reconstruct(timeline, terminals, source), archive)
    strict = replay[replay.rule == parent["rule"]]
    if len(strict) != parent["episodes"]:
        raise ValueError("Strict episode count changed")
    start = e03c.month(source["oot_start"])
    horizon = cfg["months"]

    def assign(f, date):
        x = next(x for name, x in e03d.variants(f) if name == cfg["ownership"])
        if x[x.terminal.notna()].duplicated(e03c.EVENT).any():
            raise ValueError("Repeated terminal")
        return prepare(x, date, horizon, cfg["balance_split"])

    past = e03c.reconstruct(
        timeline[timeline.t < start],
        terminals[terminals.terminal < start],
        dict(source, rules={parent["rule"]: 3}),
    )
    train = assign(past, start - 1)
    full = assign(strict, e03c.month(source["cutoff"]))
    test = full[full.oot].copy()
    audit = fit(train, test, horizon)
    summary = []
    rows = []
    for cohort, g in test.groupby("cohort", sort=False):
        r = g[g.event]
        known = r[~r.fallback]
        km = curve(g, horizon)
        open_rows = g[~g.event & (g.stop < horizon)]
        summary.append(
            dict(
                cohort=cohort,
                episodes=len(g),
                loans=g.loan_id.nunique(),
                unresolved=(~g.resolved).sum(),
                early_censored=len(open_rows),
                resolved_by_horizon=len(r),
                fallback=r.fallback.sum(),
                cures=r.cured.sum(),
                liquidations=r.liquidated.sum(),
                other=len(r) - r.cured.sum() - r.liquidated.sum(),
                max_followup=g.stop.max(),
                km_open_last=km[-1, 0],
                km_cure_last=km[:, 3].sum(),
                km_cure_prediction=g.p_cure.mean(),
                part_cure_prediction=g.part_cure.mean(),
                resolved_cure_share=r.cured.mean(),
                part_resolved_cure=g.part_cure.loc[r.index].mean(),
                future_supported=open_rows.future.count(),
                conditional_future_lgd=open_rows.future.mean(),
                target_lower=known.y.sum() / len(g),
                target_upper=(known.y.sum() + len(g) - len(known)) / len(g),
            )
        )
        for scope, sample in [("recorded", r), ("excluding_fallback", known)]:
            rows.extend(compare(sample, cohort, scope))
    results = pd.DataFrame(rows)
    if not np.isfinite(results[["oe", "mae", "rmse"]]).all().all():
        raise ValueError("Incomplete predictions")
    panels = []
    for cohort in ["mature", "immature"]:
        g = results[(results.cohort == cohort) & (results.scope == "recorded")]
        panels.append(
            (
                cohort.title() + " cohort · mean LGD",
                ["Recorded", "Archived", "Survival", "Two-part"],
                [g.observed.iloc[0], *g.predicted],
                ".1%",
            )
        )
    svg = evidence.panels(
        "LGD under strict three-month probation",
        "OOT resolutions through month 36 · recorded targets include fallback zeros",
        panels,
    )
    files = [
        cfg["parent"],
        parent["parent"],
        source["archive"],
        "research/experiments/e03.py",
        "research/experiments/e03c.py",
        "research/experiments/e03d.py",
        *sorted(Path().glob(source["performance"])),
    ]
    return (
        {"survival_lgd_summary": pd.DataFrame(summary), "cohort_calibration_comparison": results},
        ("e13_survival_lgd", svg),
        files,
        dict(training_bands=pd.DataFrame(audit).to_dict("records")),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
