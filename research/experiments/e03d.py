"""Attribution sensitivity on the strict three-month replay."""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

if __package__:
    from . import e03, e03c, evidence
else:
    import e03
    import e03c
    import evidence

BASE = "duplicated_baseline"
LAST = "last_episode_only"
FIRST = "first_episode_consolidated"
CUT = "truncation_no_post_cure"


def variants(f):
    f = f.sort_values(e03c.KEY).reset_index(drop=True)
    assigned = f.terminal.notna()
    earlier = assigned & f.duplicated(e03c.EVENT, keep="last")
    later = assigned & f.duplicated(e03c.EVENT)
    yield BASE, f
    for name, remove in [(LAST, earlier), (CUT, f.cured & (f.terminal > f.cure))]:
        x = f.copy()
        if (remove & ~x.cured).any():
            raise ValueError("Unexpected non-cure losing its only terminal")
        x.loc[
            remove, ["terminal", "actual_loss", "zero_balance_removal_upb", *e03c.COST, *e03c.REC]
        ] = np.nan
        yield name, e03c.severity(x)
    # Discount each shared terminal once from its report month to the first entry.
    x = f[~later].copy()
    x.loc[earlier.loc[x.index], "cured"] = False
    yield FIRST, e03c.severity(x)


def signals(f, source):
    entries = f[["loan_id", "entry", "cure"]]
    with duckdb.connect(config=evidence.DB) as db:
        db.register("entries", entries)
        db.read_parquet(source).create_view("s")
        data = db.sql("""
            SELECT loan_id,entry,
              count(current_period_modification_costs) AS observed,
              countif(coalesce(current_period_modification_costs,0)<>0) AS nonzero
            FROM entries JOIN s USING(loan_id)
            WHERE date_diff('month', DATE '1970-01-01',period) BETWEEN entry AND cure
            GROUP BY 1,2
        """).df()
    return f.merge(data, on=e03c.KEY, how="left", validate="1:1")


def compare(samples):
    common = samples[BASE].index
    for frame in samples.values():
        common = common.intersection(frame.index)
    tables = []
    for matched in [False, True]:
        rows = []
        reference = None
        for name, frame in samples.items():
            g = frame.loc[common] if matched else frame
            values, scores = e03.estimates(g)
            values["realized"] = g.y.mean()
            scores["realized"] = (g.y - g.y.mean()).groupby(g.loan_id).sum() / len(g)
            if reference is None:
                reference = values, scores
            row = dict(
                rule=name, n=len(g), loans=g.loan_id.nunique(), predicted=g.pred.mean(), **values
            )
            for metric, val in values.items():
                delta = val - reference[0][metric]
                diff = scores[metric].sub(reference[1][metric], fill_value=0)
                row[metric + "_change"] = delta
                row[metric + "_lo"], row[metric + "_hi"] = e03.interval(delta, diff)
            rows.append(row)
        tables.append(pd.DataFrame(rows))
    return tables


def study(cfg):
    parent = json.loads(Path(cfg["parent"]).read_text())
    timeline, terminals, archive = e03c.load(parent)
    replay = e03c.verify(e03c.reconstruct(timeline, terminals, parent), archive)
    f = signals(replay[replay.rule == cfg["rule"]], parent["performance"])
    assert len(f) == cfg["episodes"]
    samples = {}
    audit = []
    for name, x in variants(f):
        t = x[x.terminal.notna()]
        sizes = t.groupby(e03c.EVENT).size()
        repeated = len(t) - len(sizes)
        assert repeated == (cfg["repeats"] if name == BASE else 0)
        g = x[x.oot & x.resolved].copy()
        samples[name] = g.copy()
        samples[name].index = pd.MultiIndex.from_arrays([g.loan_id, g.entry], names=["id", "month"])
        fallback = (
            g.cured
            & g.actual_loss.isna()
            & g[e03c.COST + e03c.REC].fillna(0).abs().sum(axis=1).eq(0)
        )
        mod = fallback & (g.nonzero > 0)
        audit.append(
            dict(
                rule=name,
                episodes=len(x),
                assignments=len(t),
                events=len(sizes),
                repeated_terminal_assignments=repeated,
                twice=(sizes == 2).sum(),
                three_or_more=(sizes >= 3).sum(),
                maximum=sizes.max(),
                repeated_positive_loss=(
                    t.loc[t.duplicated(e03c.EVENT, keep="last"), "actual_loss"].clip(lower=0).sum()
                ),
                oot_fallback=fallback.sum(),
                mod_signal=mod.sum(),
                observed_only_zero=(fallback & (g.observed > 0) & ~mod).sum(),
                missing_mod=(fallback & g.observed.fillna(0).eq(0)).sum(),
                lower=g.y.mean(),
                upper_mod=g.y.mask(mod, 1).mean(),
                upper_all=g.y.mask(fallback, 1).mean(),
            )
        )
    full, paired = compare(samples)
    labels = ["Duplicated", "Latest only", "Truncated", "First consolidated"]
    svg = evidence.panels(
        "Terminal ownership and recorded severity",
        "Strict three-month probation · resolved OOT entries · fixed forecasts",
        [
            ("Eligible sample · mean LGD", labels, full.realized, ".2%"),
            ("Common entries · mean LGD", labels, paired.realized, ".2%"),
        ],
    )
    files = [
        cfg["parent"],
        parent["archive"],
        "research/experiments/e03c.py",
        "research/experiments/e03.py",
        *sorted(Path().glob(parent["performance"])),
    ]
    return (
        {
            "attribution_rules_summary": full,
            "matched_sample_comparison": paired,
            "cash_flow_uniqueness_audit": pd.DataFrame(audit),
        },
        ("attribution_robustness", svg),
        files,
        {},
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
