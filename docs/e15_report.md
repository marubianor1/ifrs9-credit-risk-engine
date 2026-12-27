# E15 | Supervised macroeconomic index, predictor support diagnostics and constrained dynamic regression

## 1. Research question

Can a supervised index or a persistent default-rate forecast improve on the expanding historical mean while preserving economic ordering? Does an explicit limit on extrapolation protect against the December 2020 error identified in [E14](e14_report.md)?

## 2. Literature background

[E06](e06_report.md) established the rolling comparison and documented the gap between accuracy and scenario ordering. E14 traced the extreme forecast to a change in unemployment far outside training experience. Ridge penalisation limits coefficient magnitude, while an input range check addresses extrapolation directly. The [methodological review](adsfcr_gap_analysis.md) motivated this distinction. E15 implements the estimators independently using constrained least squares.

## 3. Hypothesis

The primary descriptive criterion is lower equal-origin RMSE than the historical mean. Examine MAE, direction, scenario response and stability by regime before interpreting any gain. The [configuration](../research/configs/e15.json) fixes the predictors, penalty and fallback before E15 scoring. E06 and E14 had already exposed these outcomes. This is a retrospective comparison without a confirmatory significance claim.

## 4. Dataset and assumptions

Reuse the E06 quarterly means of the frozen behavioural 12-month target and the archived quarterly FRED extract. At each historical row, select the latest macro quarter whose end plus 90 days is on or before that row's origin. UNRATE and MORTGAGE30US enter as quarterly changes. CSUSHPINSA and GDPC1 enter as year-over-year growth. An increase in unemployment or mortgage rates raises the risk-oriented predictor. Increases in house prices and real GDP lower it.

The single FRED extract can include revisions published after the forecast date. The assumed release delay controls calendar availability only. A real-time test needs dated releases for each series and transformations recomputed from the information then available.

## 5. Experimental design

Evaluate the same 25 quarterly origins from March 2019 through March 2025. Each expanding training window contains 25–49 rows with observation date plus 12 months no later than the forecast origin. The final outcome matures in March 2026. At every historical date join the most recent default rate whose label has matured by that date. This gives a four-quarter lag on this panel. The dynamic fit drops the first four training rows with no mature lag, leaving 21–45 observations. Estimate all means, scales, bounds and coefficients inside the corresponding training window.

Compare the first 12 origins through December 2021 with the remaining 13 beginning March 2022. No outcomes from the forecast quarter enter fitting. The E06 stress design changes unemployment, housing growth, GDP growth and mortgage rates by (−0.5, +3, +1, −0.25) for upside and (+2, −10, −3, +1.5) for downside in the original percentage-point units. Rate changes reflect the shocks with the previous quarter fixed.

## 6. Baseline methodology

Use the expanding arithmetic mean, E06's fitted Vasicek model and the E14 grid-correlation forecast with the predicted factor capped at ±2. Recompute the forecasts under each scenario. Verify all 25 base predictions per method, observed rates and latest mature reference rates against the archived series to absolute tolerance 1e−10.

## 7. Proposed methodology

**Supervised index.** Standardise predictors using training population standard deviations, orient them toward higher risk and fit logit default rates clipped to [10⁻⁶, 1−10⁻⁶] before transformation. Minimise mean squared logit error plus 0.5 times the sum of squared coefficients subject to nonnegative slopes. Centring leaves the intercept unpenalised. Solve by augmenting the design with a scaled identity matrix. The fitted linear combination forms the supervised index. Apply the inverse logit to obtain PD.

**Dynamic regression.** Add the standardised logit of the latest mature rate with a nonnegative slope under the same penalty. Hold it fixed across scenarios. This is an observable persistence term, with no recursive use of unobserved outcomes.

**Support-aware fallback.** For each variable measure distance beyond its training minimum or maximum divided by its training standard deviation. A constant feature that changes has infinite distance. Let D be the maximum distance. At D = 0 retain the index forecasts. Otherwise cap each scenario input to its training range and blend the resulting PD with the historical mean using index weight 1/(1+D). Determine the flag and weight from the base case. This preserves weak scenario ordering within each origin. It does not guarantee global monotonicity when the base state and weight change together.

## 8. Evaluation metrics

Weight each origin equally. Measure RMSE and MAE in basis points. Directional accuracy compares signs of forecast and realised changes from the latest mature PD, counting a tie only if signs agree. December share equals that quarter's squared error divided by total squared error in the applicable sample. Leave it blank for the later regime. Report the worst origin and its share separately. Weak ordering permits upside ≤ base ≤ downside. Strict ordering requires both inequalities to be strict. Stress changes are relative to the base prediction.

## 9. Results

[Comparison table](../reports/e15/macro_index_comparison.csv) and [origin-level predictions](../reports/e15/scenario_ordering_summary.csv). Each regime cell shows RMSE / MAE in bp followed by directional accuracy.

|Method|All 25|Pre-2022|2022–March 2025|December 2020 PD|December share of total squared error|
|---|---|---|---|---:|---:|
|Historical mean|134.62 / 71.94 · 64%|193.43 / 134.49 · 41.7%|17.72 / 14.20 · 84.6%|0.612%|0.052%|
|Original Vasicek|1,989.12 / 466.80 · 52%|2,871.02 / 960.98 · 50.0%|11.02 / 10.62 · 53.8%|99.992%|99.542%|
|Vasicek ±2|136.41 / 73.91 · 56%|196.56 / 142.48 · 58.3%|11.02 / 10.62 · 53.8%|1.929%|2.915%|
|Ridge index|1,984.96 / 466.56 · 40%|2,865.01 / 958.32 · 50.0%|13.78 / 12.62 · 30.8%|99.784%|99.539%|
|Dynamic|1,984.26 / 467.94 · 64%|2,863.93 / 956.15 · 75.0%|22.08 / 17.27 · 53.8%|99.755%|99.551%|
|Support fallback|134.61 / 70.75 · 52%|193.59 / 131.10 · 58.3%|15.82 / 15.03 · 46.2%|0.611%|0.052%|

![Regime-specific RMSE](../reports/e15/e15_macro_index_diagnostic.svg)

The [support audit](../reports/e15/predictor_support_audit.csv) flags 16 origins. Mortgage changes led six breaches, unemployment five, house prices four and GDP one. In December 2020 unemployment rose 9.167 points versus a training maximum of 0.067. The excess was 71.48 training standard deviations. GDP also breached its lower bound. The index received 1.38% weight and the blended PD was 0.6112% against 0.7646% observed.

March 2020 was inside the predictor ranges. The fallback predicted 0.3362% against 4.2066% observed, accounting for 33.07% of its total squared error. A range check cannot anticipate a shock absent from the available predictors.

|Method|Weakly ordered|Strictly ordered|Mean upside Δ bp|Mean downside Δ bp|
|---|---:|---:|---:|---:|
|Historical mean|25|0|0.00|0.00|
|Original Vasicek|25|25|−7.75|271.87|
|Vasicek ±2|25|22|−7.36|30.66|
|Ridge index|25|25|−5.88|106.58|
|Dynamic|25|25|−11.22|252.91|
|Support fallback|25|23|−2.68|24.71|

In December 2020 all fallback scenarios coincide. Bounding extrapolation can remove sensitivity exactly when stress testing matters most.

## 10. Limitations

The support measure detects marginal range breaches and can miss unfamiliar combinations inside the ranges. Sample extremes depend on history length. Overlapping annual outcomes, short windows and one dominant shock limit effective independent evidence. Revised FRED values, fixed shock assumptions and prior inspection preclude a prospective performance claim. The split is descriptive. The reported errors concern portfolio rates and do not measure loan-level calibration or monetary impact.

## 11. Conclusions

For Working Paper 3 the strongest finding is the difference between coefficient regularisation and limiting extrapolation. The fallback reduced pooled RMSE by just 0.0155 bp and MAE by 1.19 bp versus history while direction fell from 64% to 52%. Its earlier RMSE and later MAE were worse than history. Retain the support audit as a diagnostic. Evaluate dated releases, joint predictor support and stress response on new mature origins before considering promotion. E10 decisions remain unchanged and E08 remains blocked.

## 12. Reproduction

Use the locked environment and the [manifest](../reports/e15/input.json). DuckDB uses one thread and 512 MB. The two executions took 0.441 and 0.506 seconds. Runtime is excluded from deterministic files.

```bash
poetry run python -m research.experiments.e15
checks=$(mktemp)
shasum -a 256 reports/e15/* > "$checks"
poetry run python research/experiments/e15.py
shasum -a 256 -c "$checks"
poetry run python -m pytest -q
poetry run ruff check
```
