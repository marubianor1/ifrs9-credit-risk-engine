"""Paired retrospective validation of frozen behavioural PD forecasts."""

import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd

SOURCE = Path("artifacts/pd/pd_behavioural_qe_v1/pd_predictions.parquet")
OUTPUT = Path("reports/e01")


def evaluate(source: Path) -> pd.DataFrame:
    """Estimate snapshot means with loan-clustered uncertainty on the difference."""
    with duckdb.connect(config={"threads": 1, "memory_limit": "512MB"}) as db:
        db.read_parquet(str(source)).filter("split = 'OOT'").create_view("sample")
        invalid = db.sql("""
            SELECT count(*) FROM sample WHERE
            loan_id IS NULL OR as_of_date IS NULL OR target IS NULL OR
            target NOT IN (0,1) OR pd_raw IS NULL OR pd_calibrated_12m IS NULL OR
            pd_raw NOT BETWEEN 0 AND 1 OR pd_calibrated_12m NOT BETWEEN 0 AND 1 OR
            as_of_date NOT BETWEEN DATE '2022-03-01' AND DATE '2025-03-01'
            OR month(as_of_date) % 3 <> 0 OR day(as_of_date) <> 1
        """).fetchone()
        if invalid and invalid[0]:
            raise ValueError("Invalid OOT prediction or date")
        result = db.sql("""
            WITH loans AS (
                SELECT year(as_of_date) AS yr, loan_id, count(*) AS n,
                    count(distinct as_of_date) AS dates,
                    sum(target) AS events, sum(pd_raw) AS raw,
                    sum(pd_calibrated_12m) AS calibrated,
                    sum((target-pd_raw)^2) AS b0,
                    sum((target-pd_calibrated_12m)^2) AS b1
                FROM sample GROUP BY GROUPING SETS ((yr,loan_id),(loan_id))
            ), paired AS (
                SELECT *, b1-b0 AS d,
                    sum(b1-b0) OVER w / sum(n) OVER w AS delta
                FROM loans WINDOW w AS (PARTITION BY yr)
            )
            SELECT coalesce(yr::varchar,'All') AS period, sum(n)::bigint AS snapshots,
                count(*) AS loans, sum(events)::bigint AS positives,
                sum(events)/sum(n) AS observed, sum(raw)/sum(n) AS raw_pd,
                sum(calibrated)/sum(n) AS calibrated_pd,
                sum(b0)/sum(n) AS raw_brier, sum(b1)/sum(n) AS calibrated_brier,
                max(delta) AS difference,
                sqrt(count(*)/(count(*)-1)*sum((d-n*delta)^2))/sum(n) AS se,
                sum(n-dates) AS duplicates
            FROM paired GROUP BY yr ORDER BY yr NULLS LAST
        """).df()
    if result.empty or result.duplicates.any() or (result.loans < 2).any():
        raise ValueError("Require unique snapshots and multiple loans per period")
    result["lower95"] = result.difference - 1.96 * result.se
    result["upper95"] = result.difference + 1.96 * result.se
    return result.drop(columns=["duplicates"])


def figure(table: pd.DataFrame) -> str:
    rows = table.iloc[:-1]
    top = max(2.0, 110 * rows[["observed", "raw_pd", "calibrated_pd"]].max().max())
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="400" viewBox="0 0 760 400">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" font-size="15" fill="#182e43">',
        '<text x="24" y="32" font-size="21">12-month default rates by snapshot year</text>',
    ]
    for i in range(5):
        y = 320 - 55 * i
        parts.append(f'<path d="M85 {y}H730" stroke="#d6dfe6"/>')
        parts.append(f'<text x="20" y="{y+5}">{top*i/4:.2f}%</text>')
    for j, row in enumerate(rows.itertuples()):
        x = 145 + j * 160
        parts.append(f'<text x="{x}" y="345">{row.period}</text>')
        for k, (name, color, rate) in enumerate(
            [
                ("Observed", "#213755", row.observed),
                ("Raw", "#007c79", row.raw_pd),
                ("Recalibrated", "#bd5016", row.calibrated_pd),
            ]
        ):
            if j == 0:
                parts.append(f'<text x="{90+k*180}" y="73" fill="{color}">{name}</text>')
            h = 220 * rate * 100 / top
            parts.append(
                f'<rect x="{x-24+k*29}" y="{320-h:.3f}" width="26" '
                f'height="{h:.3f}" fill="{color}"/>'
            )
    parts.append('<text x="24" y="383">Equal snapshot weights · 2025 includes March only</text>')
    return "\n".join(parts + ["</g></svg>"])


if __name__ == "__main__":
    table = evaluate(SOURCE)
    with SOURCE.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUTPUT / "results.csv", index=False, float_format="%.10f")
    (OUTPUT / "rates.svg").write_text(figure(table))
    (OUTPUT / "input.json").write_text(
        json.dumps(
            {"source": str(SOURCE), "sha256": digest, "duckdb": duckdb.__version__}, indent=2
        )
        + "\n"
    )
