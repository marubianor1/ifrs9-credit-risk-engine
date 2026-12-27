# E12 | Multi-period PD backtesting, temporal dependence, and statistical equivalence

## 1. Research question

Does E11's improvement in 12-month default forecasts persist when uncertainty is estimated across consecutive calendar quarters? Is a one-parameter spline update practically equivalent to fitting both an intercept and a slope?

## 2. Literature background

The [methodological review](adsfcr_gap_analysis.md) highlights the difference between testing long-run average rates and validating forecast losses over overlapping periods. This study applies the Bartlett covariance estimator of Newey and West (1987), the moving block principle of Künsch (1989) and the two one-sided tests approach of Schuirmann (1987) to paired losses. The implementation uses local E11 methods and independent statistical calculations.

## 3. Hypothesis

The primary [E11](e11_report.md) contrast is rolling intercept minus frozen spline on Brier loss. Negative differences favour the update. We examine whether the 95% intervals remain below zero across three block lengths. Other comparisons are pointwise sensitivities.

For intercept minus rolling Platt, the equivalence null is Δ ≤ −m or Δ ≥ m. The [local protocol](../research/configs/e12.json) fixed m at 0.000060 Brier and 0.000350 natural log loss before E12 calculation. These are rounded tolerances near 1% of the frozen spline losses of 0.0062234 and 0.0349829. E11 estimates were already visible. These research margins have no validated monetary interpretation.

## 4. Dataset and assumptions

Replay E11's deterministic 3% whole-loan sample with 101,435 snapshots, 10,917 loans and 685 positive snapshots. The 13 quarterly origins span March 2022 through March 2025. Each calibration label matures 12 months after observation and must mature by its origin. Evaluation labels mature by March 2026. All forecasts were previously inspected. Inference conditions on the fitted models and observed portfolio.

## 5. Experimental design

Verify E11 source and artifact hashes, rebuild the purged predictions in memory and match all six strategies' quarterly Brier and log losses to the archive within 1e−12. Check pooled means and loan intervals against E11 for all three frozen-reference comparisons. Compute the direct intercept–Platt difference row by row. No loan-level predictions are exported.

For each contrast let dᵢₜ be paired loss, dₜ the quarter mean and nₜ its count. The principal estimate is Δ = Σ nₜ dₜ / Σ nₜ. Equal-quarter means are a separate sensitivity. Identical resampling indices apply across losses and strategies.

## 6. Baseline methodology

The E11 variance sums squared loan totals of centred snapshot differences, divides by squared sample size and applies G/(G−1) for G loans. This allows arbitrary dependence within a loan. Common shocks across different loans remain outside that calculation. For the new direct contrast the same formula supplies the comparator interval.

## 7. Proposed methodology

**Temporal covariance.** Set uₜ = nₜ(dₜ−Δ)/Σnₜ. For T quarters use

V(L) = T/(T−1) × [Σuₜ² + 2 Σₖ₌₁…ᴸ (1−k/(L+1)) Σₜ₌ₖ₊₁…ᵀ uₜuₜ₋ₖ].

Use L = 3 since quarterly 12-month targets overlap at lags one through three. The diagnostic also reports lag four. Standard errors are √V. Effective origins equal T V(0)/V(3), relative to independent quarterly contributions with the same weighting. The separate snapshot equivalent is the sample variance of individual loss differences divided by V(3). These variance ratios are diagnostic and can exceed nominal counts when estimated dependence reduces variance.

**Moving blocks.** For b = 2, 3, 4, draw starts uniformly with replacement from 1 through T−b+1. Concatenate ceil(T/b) blocks of consecutive quarters and trim to T without wrapping. Recompute the weighted ratio including repeated counts in its denominator. Use 20,000 draws per length with seed 20261222 and block length as the second seed component. Report the 2.5th and 97.5th percentiles.

**Equivalence.** With s = √V(3), use upper-tail probability at (Δ+m)/s and lower-tail probability at (Δ−m)/s under an approximate t distribution with 12 degrees of freedom. Reject both one-sided nulls at 5% only when their larger p-value is below 0.05. Equivalently the 90% interval must lie strictly inside the margins. Joint equivalence requires both losses to pass.

## 8. Evaluation metrics

[Dependence diagnostics](../reports/e12/temporal_dependence_diagnostics.csv) report quarterly autocovariance ratios using the full centred sum of squares as denominator. Same-loan correlations pool Pearson pairs aligned by loan ID at each lag. The within-quarter cross-sectional measure sums products of distinct loans' globally centred differences over ordered pairs and divides by the corresponding sum of first-member squares. This intraclass measure includes portfolio composition shifts. None of these correlations identifies a causal macroeconomic effect.

[Interval comparisons](../reports/e12/block_bootstrap_cis.csv) include width relative to loan clustering, the bootstrap mean to expose endpoint effects and zero exclusion. [TOST results](../reports/e12/tost_equivalence.csv) retain both one-sided p-values.

## 9. Results

All 18 block intervals for the three frozen-reference comparisons excluded zero in favour of recalibration. The following intervals use **loss units multiplied by 10,000**. I denotes rolling intercept, P rolling Platt, S frozen spline and L frozen logistic.

|Contrast|Loss|Δ|Loan 95%|Two quarters|Three quarters|Four quarters|
|---|---|---:|---:|---:|---:|---:|
|I − S|Brier|−2.75|[−3.93, −1.56]|[−4.34, −1.02]|[−4.11, −0.79]|[−4.05, −0.63]|
|I − S|Log|−36.11|[−43.50, −28.72]|[−50.15, −20.73]|[−50.04, −18.65]|[−49.37, −17.85]|
|P − S|Brier|−2.75|[−3.70, −1.79]|[−4.24, −1.15]|[−4.07, −0.95]|[−4.01, −0.82]|
|P − S|Log|−36.28|[−43.56, −28.99]|[−50.36, −20.78]|[−50.38, −18.66]|[−49.67, −17.69]|
|I − L|Brier|−6.22|[−7.95, −4.49]|[−10.56, −1.46]|[−10.32, −0.74]|[−10.10, −0.47]|
|I − L|Log|−68.02|[−78.14, −57.91]|[−102.75, −28.53]|[−104.73, −22.59]|[−103.29, −20.34]|

![Loan and temporal intervals](../reports/e12/e12_inference_comparison.svg)

For I − S, the four-quarter intervals were 1.45 and 2.13 times as wide as the loan intervals for Brier and log loss. Equal-quarter differences were −0.000250 and −0.003372 in original units. Across 90,518 adjacent same-loan pairs, correlations were 0.466 and 0.761. At lag four they fell to 0.027 and 0.038. Cross-sectional correlations within quarters were 0.000316 and 0.001080.

|I − S loss|Quarter ACF 1|ACF 2|ACF 3|ACF 4|Effective origins|Snapshot equivalent|
|---|---:|---:|---:|---:|---:|---:|
|Brier|0.580|0.283|0.228|0.050|5.99|12,060|
|Log loss|0.644|0.407|0.226|0.057|5.31|3,995|

The direct parsimony comparison uses original loss units. Platt had slightly lower point losses. Both approximate 90% intervals lie inside their prespecified tolerances.

|I − P loss|Δ|HAC 90% interval|Larger one-sided p|Equivalent|
|---|---:|---:|---:|---|
|Brier|0.000000331|[−0.000016261, 0.000016923]|0.0000168|Yes|
|Log loss|0.000016801|[−0.000038533, 0.000072136]|0.0000000830|Yes|

## 10. Limitations

Thirteen quarters offer few independent blocks. The HAC t reference is approximate and small p-values may overstate precision. Moving blocks assume sufficiently stable local dependence, underweight endpoints and can break longer loan histories. Trends and shared calibration windows may induce dependence beyond three lags. The two interval methods condition on different sampling units. Their width ratio cannot isolate omitted macro risk. Neither refits models within draws. The direct contrast even gives snapshot equivalents above the observed count, illustrating instability of short-series variance ratios. No claims extend to future cycles, monetary equivalence or population-wide coverage.

## 11. Conclusions

For Working Paper 1, retain the one-parameter update as a parsimonious research challenger. Its pooled benefit survives all three temporal interval specifications. Equivalence is conditional on the chosen tolerances and inference model. Validate coverage in simulated panels with overlapping outcomes and repeated loans, then test on fresh mature quarters. E10 gates and the E08 block remain unchanged.

## 12. Reproduction

From the repository root with E11 inputs available, run the following commands. The parent loader uses one DuckDB thread and 512 MB. Both runs recorded identical hashes for all five artifacts. Runtime was 7.870 and 6.913 seconds, recorded separately from the [manifest](../reports/e12/input.json).

```bash
poetry run python -m research.experiments.e12
checks=$(mktemp)
shasum -a 256 reports/e12/* > "$checks"
poetry run python research/experiments/e12.py
shasum -a 256 -c "$checks"
poetry run python -m pytest -q
poetry run ruff check
```
