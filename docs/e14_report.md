# E14 | Vasicek asset correlation and extreme forecast error

## 1. Research question

What drove the December 2020 forecast collapse in E06, and how sensitive are rolling forecasts to asset correlation and factor tail treatment?

## 2. Literature background

The Gaussian one-factor framework links conditional default probability to a common factor and a long-run anchor. [E06](e06_report.md) applied that mapping with an expanding estimation window. The [methodological review](adsfcr_gap_analysis.md) proposed separating uncertainty in asset correlation from instability in the factor forecast.

## 3. Hypothesis

Changing correlation may affect the mapping at fixed factor. Re-estimation can offset this effect. Bounding extreme forecasts may reduce concentration of squared errors while introducing bias elsewhere. The focal observation was known before this retrospective diagnostic.

## 4. Dataset and assumptions

Use E06's frozen behavioural target series, transformed macro extract and 25 quarterly origins from March 2019 through March 2025. At each origin require 12-month label maturity and assume a 90-day macro publication delay. E06 has one revised extract. Historical release versions remain unavailable.

## 5. Experimental design

Verify parent inputs and reproduce every original Vasicek forecast, observed rate and correlation within 1e−10. At each origin refit four correlation specifications with four forecast treatments each. Preserve all 400 rows. Hold the anchor, dates and six economic-strength predictors constant across alternatives. The December analysis separates changes from substituting correlation, refitting and restricting the factor, in that order.

## 6. Baseline methodology

E06 uses the equal-quarter historical mean p. Its grid selects the correlation ρ giving sample factor volatility closest to one. For observed rate y and standard normal CDF Φ, infer Z = [Φ⁻¹(p) − √(1−ρ) Φ⁻¹(y)] / √ρ after clipping historical rates. Fit nonnegative least squares with a free intercept on economic-strength features. Transform forecast z into Φ([Φ⁻¹(p) − √ρ z]/√(1−ρ)).

## 7. Proposed methodology

Compare the original grid, a fixed 15% illustrative Basel-style mortgage benchmark, the continuous moment solution v/(1+v) where v is sample variance of historical probit rates, and a 50% shrinkage of that solution toward 15% bounded to [3%, 20%]. These are research assumptions without regulatory or production approval.

Use raw forecasts, symmetric caps at two and three factor units, or winsorization at the training factors' 5th and 95th percentiles. Only the predicted factor is restricted. Training outcomes never use future labels.

**Why the raw forecast is invariant.** For any two admissible correlations, inferred factors are related by Z₂ = a + b Z₁ with b positive. Scaling slopes by b preserves nonnegativity and shifting the free intercept absorbs a. Squared residuals scale by b², leaving the fitted solution equivalent. The inverse mapping cancels the transformation. Empirical quantiles also transform affinely. Fixed caps break this invariance. This reasoning depends on the same sample, anchor and regression specification.

## 8. Evaluation metrics

[Rolling results](../reports/e14/vasicek_rho_sensitivity.csv) include equal-origin RMSE, MAE, signed bias, worst origin, share of squared error, number of changed forecasts and RMSE excluding December 2020. The [December decomposition](../reports/e14/extreme_origin_decomposition.csv) adds the three successive PD changes to original signed error. Each predictor contributes its coefficient times deviation from its training mean to z. Feature values and ranges in that file follow the economic-strength sign convention. Contributions explain fitted arithmetic and have no causal interpretation.

## 9. Results

The December anchor was 0.6117% from 32 mature quarters. With ρ = 6.3333%, the model forecast 99.9924% against 0.7646% observed. This single date contributed 99.5419% of total squared error.

The June 2020 macro quarter was assumed available on 28 September. Unemployment rose by 9.167 percentage points compared with a training range of −0.467 to +0.067. Its sign-reversed change contributed −24.157 factor units. GDP growth contributed −1.124, mortgage level +0.615 and house prices −0.003. Adding the training mean +0.143 gives −24.526, far outside the earlier factor range [−3.168, 1.375].

|Correlation rule|December ρ|Raw z|Raw PD|PD capped at ±2|25-origin RMSE at ±2, bp|
|---|---:|---:|---:|---:|---:|
|E06 grid|6.333%|−24.526|99.9924%|1.929%|136.41|
|Fixed|15.000%|−15.488|99.9924%|3.024%|141.94|
|Moments|6.314%|−24.565|99.9924%|1.926%|136.40|
|Regularized|10.657%|−18.645|99.9924%|2.501%|138.91|

At fixed E06 z, changing ρ to 15% added 0.757 bp to December PD. Refitting subtracted the same amount. The raw predictions coincide across all 25 origins.

|Grid factor rule|Changed origins|December PD|RMSE, bp|MAE, bp|Other 24 RMSE, bp|
|---|---:|---:|---:|---:|---:|
|Raw|0|99.9924%|1,989.12|466.80|137.41|
|Cap ±2|3|1.9292%|136.41|73.91|137.18|
|Cap ±3|3|3.5260%|145.45|80.72|137.33|
|Winsorize|4|2.5972%|138.77|74.22|136.60|

![Forecast and error sensitivity](../reports/e14/e14_vasicek_diagnostic.svg)

The best observed RMSE of 136.40 bp still exceeds E06's historical mean benchmark of 134.62 bp. For the grid with either fixed cap or winsorization, March 2020 becomes the largest absolute error.

## 10. Limitations

The tail rules were evaluated after observing the failure. Overlapping labels and a short series limit independent evidence. Restricting z can suppress genuine stress. Excluding December is a concentration diagnostic only. Raw forecast invariance does not establish that asset correlation is well estimated or irrelevant under other models.

## 11. Conclusions

The principal failure mechanism was extreme linear extrapolation of the unemployment change. Retain the historical mean as a benchmark. Test predictor support warnings and bounded responses prospectively using as-released data before revisiting E10. No calibration change is approved for ECL.

## 12. Reproduction

Run `poetry run python -m research.experiments.e14` and `poetry run python research/experiments/e14.py` from the project root with the [versioned config](../research/configs/e14.json). Compare all four SHA-256 hashes including the [manifest](../reports/e14/input.json). DuckDB runs with one thread and 512 MB. Runtimes were 0.424 and 0.409 seconds. Run `poetry run ruff check` and `poetry run python -m pytest -q`.
