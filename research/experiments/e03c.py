"""Replay default episodes from Silver without changing the archived model."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

CONFIG = Path(__file__).parents[1] / "configs/e03c.json"
DB = {"threads": 1, "memory_limit": "512MB"}
BASE = "archived_bug_2m"
KEY = ["loan_id", "entry"]
EVENT = ["loan_id", "terminal"]
REC = ["sale", "mi_recoveries", "non_mi_recoveries"]
COST = [
    "total_expenses",
    "delinquent_accrued_interest",
    "bankruptcy_cramdown_costs",
    "cumulative_modification_costs",
]


def month(date):
    return pd.Period(date, freq="M").ordinal


def load(cfg):
    with duckdb.connect(config=DB) as db:
        db.read_parquet(cfg["performance"]).create_view("s")
        db.read_parquet(cfg["archive"]).create_view("a")
        cutoff = month(cfg["cutoff"])
        db.execute(f"""
            CREATE TEMP VIEW history AS
            SELECT *, date_diff('month',DATE '1970-01-01',period)::INT AS t,
                   coalesce(delinquency_months>=3,false)
                   OR coalesce(current_loan_delinquency_status='RA',false)
                   OR coalesce(zero_balance_code IN ('02','03','09'),false) AS bad
            FROM s WHERE date_diff('month',DATE '1970-01-01',period) <= {cutoff}
        """)
        db.execute("""
            CREATE TEMP TABLE affected AS
            SELECT loan_id FROM history WHERE bad GROUP BY loan_id
        """)
        timeline = db.sql("""
            SELECT loan_id,t,bad,current_actual_upb AS balance,current_interest_rate AS rate
            FROM history SEMI JOIN affected USING(loan_id) ORDER BY loan_id,t
        """).df()
        terminals = db.sql("""
            SELECT loan_id,t AS terminal,zero_balance_code AS code,zero_balance_removal_upb,
                try_cast(net_sale_proceeds AS DOUBLE) AS sale,mi_recoveries,non_mi_recoveries,
                total_expenses,delinquent_accrued_interest,bankruptcy_cramdown_costs,
                cumulative_modification_costs,actual_loss
            FROM history SEMI JOIN affected USING(loan_id)
            WHERE nullif(zero_balance_code,'') IS NOT NULL ORDER BY loan_id,t
        """).df()
        archive = db.sql("""
            SELECT loan_id,date_diff('month',DATE '1970-01-01',default_date) AS entry,
                date_diff('month',DATE '1970-01-01',cure_date) AS cure,
                date_diff('month',DATE '1970-01-01',terminal_date) AS terminal,
                resolution_type,realized_lgd_model_target AS y,predicted_lgd AS pred,split
            FROM a ORDER BY loan_id,entry
        """).df()
    return timeline, terminals, archive


def replay(dates, defaults, rules):
    """Yield (rule, entry position, cure month) for a single ordered loan."""
    active = {}
    streak = 0
    previous = None
    after_default = False
    for i, (t, bad) in enumerate(zip(dates, defaults, strict=True)):
        if previous is not None and t <= previous:
            raise ValueError("Expected unique ascending monthly observations")
        if bad:
            for name in rules:
                active.setdefault(name, i)
            streak = 0
            after_default = True
        elif active:
            if t != previous + 1:
                streak = 0
                after_default = False
            streak += 1
            for name in tuple(active):
                # A gap starts the historical SQL group on a clean row, losing the offset.
                threshold = rules[name] + int(name == BASE and not after_default)
                if streak >= threshold:
                    yield name, active.pop(name), t
        previous = t
    for name, i in active.items():
        yield name, i, None


def reconstruct(timeline, terminals, cfg):
    ids = timeline.loan_id.to_numpy()
    t = timeline.t.to_numpy()
    bad = timeline.bad.to_numpy()
    balance = timeline.balance.to_numpy()
    rate = timeline.rate.to_numpy()
    bounds = np.r_[0, np.flatnonzero(ids[1:] != ids[:-1]) + 1, len(ids)]
    records = []
    for left, right in zip(bounds[:-1], bounds[1:], strict=True):
        for name, i, cure in replay(t[left:right], bad[left:right], cfg["rules"]):
            k = left + i
            ead = balance[k]
            if (pd.isna(ead) or ead == 0) and i and t[k - 1] == t[k] - 1:
                ead = balance[k - 1]
            records.append((name, ids[k], t[k], cure, ead, rate[k], t[right - 1]))
    f = pd.DataFrame(
        records, columns=["rule", "loan_id", "entry", "cure", "ead", "rate", "last_month"]
    )
    # Multiple episodes may reference the same first terminal in the original 60-month rule.
    matched = f.merge(terminals, on="loan_id", how="inner")
    matched = matched[(matched.terminal - matched.entry).between(0, cfg["terminal_months"])]
    keys = ["rule", *KEY]
    matched = matched.sort_values("terminal").drop_duplicates(keys)
    f = f.merge(matched[keys + list(terminals.columns[1:])], on=keys, how="left", validate="1:1")
    f = f.sort_values(keys).reset_index(drop=True)
    f["cured"] = f.cure.notna() & (f.terminal.isna() | (f.cure <= f.terminal))
    f["resolution_type"] = (
        f.code.map(
            {
                "09": "REO_FORECLOSURE",
                "03": "SHORT_SALE_OR_CHARGE_OFF",
                "02": "THIRD_PARTY_SALE",
                **dict.fromkeys(["01", "15", "16", "96"], "OTHER_DOCUMENTED_TERMINAL"),
            }
        )
        .fillna("UNRESOLVED")
        .mask(f.cured, "CURE")
    )
    f["resolved"] = f.resolution_type != "UNRESOLVED"
    f["liquidated"] = f.code.isin(["02", "03", "09"]) & ~f.cured
    f["duration"] = f.cure - f.entry
    f["oot"] = f.entry.between(month(cfg["oot_start"]), month(cfg["oot_end"]))
    gap = f.groupby(["rule", "loan_id"]).entry.shift(-1) - f.cure
    f["redefault"] = f.cured & gap.between(1, cfg["redefault_months"])
    f["mature"] = f.cured & ((f.last_month - f.cure) >= cfg["redefault_months"])
    f["reused"] = f.terminal.notna() & f.duplicated(["rule", *EVENT], keep="last")
    return severity(f)


def severity(f):
    if f.rate.isna().any():
        raise ValueError("Missing default coupon requires original rate review")
    basis = f.zero_balance_removal_upb.where(f.zero_balance_removal_upb > 0, f.ead)
    duration = f.cure.where(f.cured, f.terminal) - f.entry
    discount = (1 + f.rate / 1200) ** (-duration)
    f["signed"] = f[REC].fillna(0).sum(axis=1)
    costs = f[COST].fillna(0).sum(axis=1)
    fallback = f.cured & f[REC + COST].fillna(0).abs().sum(axis=1).eq(0) & f.actual_loss.isna()
    loss = (basis + f.signed * discount + costs * discount).mask(fallback, 0.0)
    f["y"] = (loss / basis).clip(0, 1).where(f.resolved & (basis > 0))
    if not f.y.notna().equals(f.resolved):
        raise ValueError("Invalid resolution target")
    return f


def verify(f, archive):
    baseline = f[f.rule == BASE].set_index(KEY).sort_index()
    a = archive.set_index(KEY).sort_index()
    if not baseline.index.equals(a.index):
        raise ValueError("Baseline entry keys differ")
    for col in ["cure", "terminal", "y"]:
        np.testing.assert_allclose(
            baseline[col].to_numpy(float, na_value=np.nan),
            a[col].to_numpy(float, na_value=np.nan),
            rtol=0,
            atol=1e-12,
            equal_nan=True,
        )
    if (
        not (baseline.resolution_type == a.resolution_type).all()
        or not (baseline.oot == a.split.eq("OOT")).all()
    ):
        raise ValueError("Baseline resolution or split mismatch")
    result = f.merge(archive[KEY + ["pred"]], on=KEY, how="left", validate="m:1")
    if result.pred.isna().any():
        raise ValueError("Unmatched frozen predictions")
    return result


def calibration(r, prefix):
    difference = r.pred - r.y
    return {
        prefix + k: v
        for k, v in dict(
            n=len(r),
            predicted=r.pred.mean(),
            realized=r.y.mean(),
            bias=difference.mean(),
            mae=difference.abs().mean(),
            rmse=np.sqrt((difference**2).mean()),
            oe=r.y.mean() / r.pred.mean(),
        ).items()
    }


def summarize(f, cfg):
    f = f.copy()
    f["common"] = f.groupby(KEY).resolved.transform("sum") == len(cfg["rules"])
    summary = []
    duplication = []
    for scope, frame in [("all", f), ("OOT", f[f.oot])]:
        baseline = frame[frame.rule == BASE].set_index(KEY).y
        for rule in cfg["rules"]:
            g = frame[frame.rule == rule]
            key = dict(scope=scope, rule=rule)
            r = g[g.resolved]
            cures = g[g.cured]
            common = g[g.common].set_index(KEY)
            delta = common.y - baseline.reindex(common.index)
            scores = (delta - delta.mean()).groupby(level="loan_id").sum() / len(delta)
            n = len(scores)
            half = 1.96 * np.sqrt(n / (n - 1) * (scores**2).sum()) if n > 1 else np.nan
            summary.append(
                dict(
                    **key,
                    episodes=len(g),
                    loans=g.loan_id.nunique(),
                    resolved=len(r),
                    unresolved=len(g) - len(r),
                    resolved_share=g.resolved.mean(),
                    cures=len(cures),
                    liquidations=g.liquidated.sum(),
                    other_terminals=len(r) - len(cures) - g.liquidated.sum(),
                    cure_share=g.cured.mean(),
                    liquidation_share=g.liquidated.mean(),
                    cure_share_resolved=r.cured.mean(),
                    liquidation_share_resolved=r.liquidated.mean(),
                    cure_months_q25=cures.duration.quantile(0.25),
                    cure_months_median=cures.duration.median(),
                    cure_months_q75=cures.duration.quantile(0.75),
                    **calibration(r, ""),
                    **calibration(common, "common_"),
                    common_target_change=delta.mean(),
                    change_lo=delta.mean() - half,
                    change_hi=delta.mean() + half,
                )
            )
            t = g[g.terminal.notna()]
            repeats = t[t.duplicated(EVENT, keep="last")]
            mature = cures[cures.mature]
            calendar = cures[month(cfg["cutoff"]) - cures.cure >= cfg["redefault_months"]]
            duplication.append(
                dict(
                    **key,
                    cures=len(cures),
                    redefaults=cures.redefault.sum(),
                    redefault_rate=cures.redefault.mean(),
                    calendar_eligible=len(calendar),
                    calendar_rate=calendar.redefault.mean(),
                    observed_span_eligible=len(mature),
                    observed_span_rate=mature.redefault.mean(),
                    terminal_assignments=len(t),
                    unique_terminals=len(t) - len(repeats),
                    repeated=len(repeats),
                    repeated_including_later_splits=t.reused.sum(),
                    repeated_loss_observed=repeats.actual_loss.notna().sum(),
                    repeated_positive_loss=repeats.actual_loss.clip(lower=0).sum(),
                    repeated_signed_recoveries=repeats.signed.sum(),
                    repeated_abs_recoveries=repeats.signed.abs().sum(),
                )
            )
    return pd.DataFrame(summary), pd.DataFrame(duplication)


def figure(summary, dup):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="500" '
        'viewBox="0 0 1080 500" role="img">',
        "<title>Probation sensitivity by default entry population</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" font-size="14" fill="#14334b">',
        '<text x="32" y="37" font-size="23" font-weight="bold">Cure probation sensitivity</text>',
        '<text x="32" y="65">All splits and out-of-time defaults · observed 12-month '
        "redefaults per cure · repeats within scope</text>",
    ]
    for i, (frame, col, title) in enumerate(
        [
            (summary, "episodes", "Default episodes"),
            (dup, "redefault_rate", "Redefault rate"),
            (dup, "repeated", "Repeated assignments"),
        ]
    ):
        x = 135 + 315 * i
        svg.append(f'<text x="{x}" y="113" font-size="17" font-weight="bold">{title}</text>')
        peak = frame[col].max()
        for j, (scope, color) in enumerate([("all", "#285778"), ("OOT", "#00766a")]):
            for k, row in enumerate(frame[frame.scope == scope].itertuples()):
                y = 147 + k * 72 + j * 23
                val = getattr(row, col)
                label = f"{val:.2%}" if i == 1 else f"{val:,}"
                width = 213 * val / peak if peak else 0
                svg.append(
                    f'<rect x="{x}" y="{y}" width="{width:.2f}" height="17" ' f'fill="{color}"/>'
                )
                svg.append(f'<text x="{x+width+6:.2f}" y="{y+14}">{label}</text>')
                if i == 0 and j == 0:
                    name = "Archived 2m" if row.rule == BASE else row.rule.replace("_", " ").title()
                    svg.append(f'<text x="28" y="{y+24}">{name}</text>')
    svg.extend(
        [
            '<rect x="135" y="444" width="16" height="16" fill="#285778"/>',
            '<text x="160" y="458">All splits</text>',
            '<rect x="285" y="444" width="16" height="16" fill="#00766a"/>',
            '<text x="310" y="458">OOT · January 2022 to March 2025</text>',
            "</g></svg>",
        ]
    )
    return "\n".join(svg)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(config, output):
    cfg = json.loads(config.read_text())
    timeline, terminals, archive = load(cfg)
    f = verify(reconstruct(timeline, terminals, cfg), archive)
    summary, dup = summarize(f, cfg)
    output.mkdir(parents=True, exist_ok=True)
    files = []
    for name, table in [
        ("probation_sensitivity_summary", summary),
        ("redefault_and_duplication_comparison", dup),
    ]:
        path = output / (name + ".csv")
        table.to_csv(path, index=False, float_format="%.12f")
        files.append(path)
    chart = output / "probation_robustness.svg"
    chart.write_text(figure(summary, dup))
    manifest = dict(
        config=cfg,
        config_sha256=digest(config),
        code_sha256=digest(Path(__file__)),
        archive_sha256=digest(Path(cfg["archive"])),
        duckdb_settings=DB,
        baseline_rows_verified=len(archive),
        performance_sha256={str(p): digest(p) for p in sorted(Path().glob(cfg["performance"]))},
        versions={m.__name__: m.__version__ for m in (duckdb, pd, np)},
        output_sha256={p.name: digest(p) for p in files + [chart]},
    )
    (output / "input.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--output", type=Path, default=Path("reports/e03c"))
    args = parser.parse_args()
    start = time.perf_counter()
    run(args.config, args.output)
    print(f"Elapsed {time.perf_counter()-start:.3f}s")
