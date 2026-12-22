# E07 | EAD horizon robustness and SICR staging sensitivity

## 1. Research question

Does contractual amortization dominate across segments and how sensitive are Stage 2 allocations and transitions to alternative PD triggers?

## 2. Literature background

[Hyndman and Athanasopoulos](https://otexts.com/fpp3/accuracy.html) distinguish absolute and squared forecast errors. The [research audit](research_audit.md) identified horizon mix and staging thresholds as separate sources of model risk. [E02](e02_report.md) documents calibration drift relevant to absolute thresholds.

## 3. Hypothesis

Amortization should matter more at long horizons. Relative thresholds may show flat regions when other triggers already capture the same loans.

## 4. Dataset and assumptions

Use all 134,389 observable OOT EAD rows on 6,784 loans from January 2022 to March 2025. Evaluate five months-to-default bands crossed with five current LTV groups including unknown. For staging sample 20% of loans by seeded DuckDB hash (20261222), retaining history from July 2021. Evaluate 682,597 quarterly loan snapshots during the OOT interval. Non-quarter months have sparse coverage.

## 5. Experimental design

Hold archived predictions, reference PD availability, rating and delinquency flags, other deterioration and active default fixed. Replay on every sampled record before extracting March, June, September and December. Assert baseline agreement with every evaluated archived stage. Compare consecutive calendar quarters including December 2021 to March 2022.

## 6. Baseline methodology

The [EAD framework](../src/ifrs9/ead/framework.py) compares current unpaid balance, contractual amortization at the observed horizon and a clipped empirical exposure ratio times balance. The [staging baseline](../src/ifrs9/sicr/framework.py) uses PD doubling, three rating notches or one delinquent month. Stage 3 overrides. A trigger persists through two subsequent clean monthly reports. A gap or active default resets persistence.

## 7. Alternative methodology

Replace only the PD trigger with ratios of 1.01, 1.5, 1.9, 2.1 or 3, absolute increases of 49, 50, 51 or 100 basis points, or doubling OR 50 bp. All comparisons are inclusive. Preserve the existing reference eligibility check.

## 8. Evaluation metrics

Measure signed prediction minus actual bias, MAE and RMSE in dollars. Count cell minima with equal snapshot weights. Stage 2 share uses all stages. Entry and return rates divide by paired observations previously in Stage 1 or 2 respectively, retaining subsequent Stage 3 in denominators. Changes against the archived allocation measure threshold sensitivity. Stability uses the sample standard deviation of 13 quarterly shares.

## 9. Results

|Model|MAE|RMSE|Bias|
|---|---:|---:|---:|
|Current balance|6,237|11,319|+6,180|
|Contractual|1,572|5,617|−841|
|Empirical|8,062|12,280|+4,812|

Current balance had lowest MAE in all ten cells through six months. Contractual won the other 15 cells. At 0–3 months MAE was $126 versus $786 contractual. At 25–60 months it was $14,688 versus $2,129 contractual. See [joint strata](../reports/e07/ead_segment_horizon_eval.csv).

|PD rule|Stage 2 share|1→2|Additional Stage 2 rows|
|---|---:|---:|---:|
|2×|8.055%|0.693%|0|
|1.01×|8.768%|0.835%|4,872|
|49 bp|8.061%|0.694%|46|
|50 or 51 bp separately|8.060%|0.694%|36|
|100 bp|8.055%|0.693%|0|

The baseline 2→1 rate was 0.341% and quarterly share standard deviation 0.389 percentage points. No sampled assignments changed at the tested ratios from 1.5× through 3×. Moving 49 to 50 bp removed ten flags. The combined rule matched 50 bp. See [quarterly results](../reports/e07/sicr_threshold_sensitivity.csv).

![Exposure and staging](../reports/e07/ead_sicr_robustness.svg)

## 10. Limitations

EAD is conditional on realized defaults and known horizons. Repeated observations and sparse high-LTV cells limit inference. Sparse monthly records interrupt probation. Quarter-to-quarter rates describe observed survivors. Pooled EAD sums repeat exposures over time. Threshold stability cannot validate credit deterioration or measure provision impact.

## 11. Conclusions

Validate a horizon-specific challenger on fresh defaults before selection. Reconstruct continuous monthly staging and verify reference PD quality before interpreting threshold cliffs. No allocation was written back.

## 12. Reproduction

Use Python 3.11, Poetry and [hashed inputs](../reports/e07/input.json). DuckDB runs with one thread and 512 MB. Runtime prints separately.

```bash
poetry run python -m research.experiments.e07
shasum -a 256 reports/e07/* > /tmp/e07.sha
poetry run python research/experiments/e07.py
shasum -a 256 -c /tmp/e07.sha
poetry run ruff check
poetry run python -m pytest -q
```
