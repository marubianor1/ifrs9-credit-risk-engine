# E06 | Rolling macroeconomic forecasts and stress sensitivity

## 1. Research question

Do lagged macroeconomic variables improve forecasts of portfolio 12-month default rates relative to a historical mean?

## 2. Literature background

[Hyndman and Athanasopoulos](https://otexts.com/fpp3/tscv.html) describe rolling forecast origins. The [repository audit](research_audit.md) identified shared estimation and evaluation periods in the historical macro diagnostics. E06 replaces that comparison with forecasts generated separately at each origin.

## 3. Hypothesis

Refitted factor or satellite models may reduce rolling RMSE and MAE. An economically ordered response should place upside PD at or below base and downside PD at or above base.

## 4. Dataset and assumptions

Aggregate frozen behavioural target indicators by quarterly snapshot month, beginning March 2012. Use the archived FRED transformation for UNRATE, CSUSHPINSA, GDPC1 and MORTGAGE30US. The six predictors are unemployment and mortgage rate levels and changes, plus annual house price and real GDP growth. The [existing transformation](../src/ifrs9/macro/data.py) forward-fills its quarterly merge. The single extract has no historical release vintages.

## 5. Experimental design

Use 25 expanding origins from March 2019 through March 2025. At each date t include only earlier snapshots with observation date plus 12 months ≤ t. Training expands from 25 to 49 quarterly rates. Pair every training and forecast row with the latest quarter ending at least 90 days before its own observation date. This assumed release delay generally supplies quarter t−2. No contemporaneous or future macro quarter enters. Outcomes through March 2026 permit final scoring. Refit before using the held-out rate. The [origin table](../reports/e06/macro_rolling_eval.csv) records the boundaries.

## 6. Baseline methodology

The historical mean weights each mature snapshot quarter equally. It also supplies the fold-specific through-the-cycle anchor. No archived full-sample PD anchor, factor series or fitted coefficients are reused.

## 7. Proposed methodology

Reuse the [Vasicek transformations](../src/ifrs9/macro/forward_looking.py) to estimate asset correlation on a 100-point grid from 0.01 to 0.25 by matching inferred factor volatility to one. Fit nonnegative linear regression on economic-strength features, reversing unemployment and mortgage signs. Transform the forecast factor back to PD. Fit the satellite by ridge regression (penalty 1) on logit rates using the original feature signs.

At each origin hold fitted parameters fixed. Apply the [existing shocks](../config/forward_looking.yaml) to lagged feature levels. Upside shifts unemployment, HPI growth, GDP growth and mortgage rates by −0.5, +3, +1 and −0.25 percentage points. Downside shifts them by +2, −10, −3 and +1.5. Recompute rate changes holding the preceding quarter fixed. These are one-step input sensitivities.

## 8. Evaluation metrics

Compute equal-origin RMSE and MAE in probability units and directional accuracy as agreement between forecast and realized change signs relative to the latest mature rate. This reference is observable at forecast time. Summary columns repeat for each model's origin rows. Report mean scenario differences in basis points and the share of origins satisfying weak ordering.

## 9. Results

|Model|RMSE (bp)|MAE (bp)|Direction|Upside Δ (bp)|Downside Δ (bp)|Ordered|
|---|---:|---:|---:|---:|---:|---:|
|Historical mean|134.62|71.94|64%|0|0|25/25|
|Vasicek|1,989.12|466.80|52%|−7.75|+271.87|25/25|
|Satellite|135.76|79.51|56%|−1.57|+7.95|8/25|

![Rolling comparison](../reports/e06/macro_forecast_comparison.svg)

In December 2020 Vasicek predicted 99.9924% versus 0.7646% observed. This single forecast accounts for 99.54% of its squared error. The June 2020 macro input contained a 9.17 pp unemployment increase versus a training maximum of 0.067 pp. GDP growth was −7.40% versus a training minimum of +0.94%. This is extreme extrapolation. The error remains in the primary results.

Over March 2022–March 2025 only, descriptive MAE was 10.62 bp for Vasicek, 14.20 bp for the historical mean and 21.87 bp for the satellite. The reversal shows sensitivity to period choice. The historical mean satisfies ordering through equality and has no stress response. See [scenario results](../reports/e06/scenario_sensitivity.csv).

## 10. Limitations

Forecast outcomes are held out by construction. Revised FRED histories may contain information unavailable at the origin. The uniform lag is a proxy, not verified release timing. Overlapping horizons, few quarters and changing borrower composition limit inference. Differences are descriptive. The later-period comparison is exploratory. No scenario probabilities or financial impacts are inferred.

## 11. Conclusions

Neither macro model reduced full-period errors. Ordered Vasicek stresses coexist with severe extrapolation risk. The satellite reverses the expected ordering at 17 origins. Future evaluation should use release vintages and a prespecified extrapolation safeguard tested on new data. Keep these diagnostics outside ECL.

## 12. Reproduction

Run from the repository root with Python 3.11, Poetry and [the hashed inputs](../reports/e06/input.json). The CLI normalizes timestamp units before the as-of join. DuckDB uses one thread and 512 MB. No sampling occurs. Runtime prints separately.

```bash
poetry run python -m research.experiments.e06
shasum -a 256 reports/e06/* > /tmp/e06.sha
poetry run python research/experiments/e06.py
shasum -a 256 -c /tmp/e06.sha
poetry run ruff check
poetry run python -m pytest -q
```
