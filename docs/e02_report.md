# E02 | Temporal Robustness of Probability of Default Calibration Under Distribution Shift

## 1. Research question

Can mature, recently observed outcomes improve quarterly mortgage PD forecasts relative to the frozen scorecard?

## 2. Literature background

[Van Calster et al. (2019)](https://doi.org/10.1186/s12916-019-1466-7) motivate evaluating probability agreement separately from discrimination. [Cameron and Miller (2015)](https://doi.org/10.3368/jhr.50.2.317) motivate clustering repeated observations within loans.

## 3. Hypothesis

The primary contrast is 12-month rolling intercept minus frozen raw on pooled Brier score. A negative difference favours updating. Log loss assesses sensitivity to confident errors. Other contrasts and pointwise intervals are exploratory.

## 4. Dataset and assumptions

Use the E01 behavioural Parquet, with 2019–21 validation history and quarterly March 2022–March 2025 OOT snapshots. E01 already inspected these outcomes. E02 is a retrospective purged rolling-origin study. A blind confirmatory test requires fresh data. Assume complete label availability exactly 12 months after observation and outcome coverage through March 2026.

## 5. Experimental design

At each origin t (the forecast as-of date), label_maturity_date = observation date + 12 calendar months. Require label_maturity_date ≤ t. A rolling window of W months uses maturities in (t−W, t]. Static calibration freezes the first eligible validation subset at March 2022. Expanding fits may use earlier OOT labels only after maturity. Score the same complete snapshot for every strategy. Report overlap with each fit and compare scores on the common subset absent from all mature history at t. This subset can include loans present in original scorecard training.

## 6. Baseline

Use pd_raw unchanged. Ignore archived recalibrated probabilities. The original scorecard remains frozen.

## 7. Proposed methodology

Fit unpenalised binomial likelihood on raw log odds. Fix slope at one for intercept updates. Estimate both parameters for static, rolling, expanding and weighted Platt fits. Compare 12 and 24 months for both rolling methods. Weight expanding observations by 2 raised to minus months since maturity divided by 12 for weighted Platt. Use exact counts by raw score and target.

## 8. Evaluation metrics

Weight each snapshot equally. Compute AUROC, average precision (stepwise PR-AUC), Gini = 2 AUROC − 1, Brier, natural-log loss, observed/expected count ratio and joint logistic calibration intercept and slope. Pooled ranks include cross-quarter pairs. PSI compares each PD distribution to raw scores in the first mature calibration window using fixed probability bins from the [configuration](../research/experiments/e02.json). Add half an observation per bin before normalising. Sum (current share − reference share) × log(current share / reference share). With 12 raw PD levels, moving a level across a bin boundary can produce large PSI even without population change.

For either loss let D be the mean paired difference from raw. Sum differences centred at D within loan g to get Sg. With G distinct loans and N snapshots, use D ± 1.96 √[G/(G−1) × Σ Sg²] / N. Recombine repeated loans across origins for pooled inference. Each origin has one row per loan. Timings use elapsed wall seconds.

## 9. Results

The [13 origins](../reports/e02/results_by_origin.csv) contain 3,384,069 snapshots with 20,527 positives (0.6066%). March 2022 used 2,273,327 mature validation rows through March 2021 for static fitting. This excludes the last three quarters used in E01's archived recalibration.

|Method|Mean PD (%)|O/E|Brier|Log loss|
|---|---:|---:|---:|---:|
|Frozen raw|0.472|1.286|0.005883|0.032378|
|Static|2.197|0.276|0.006305|0.040807|
|Intercept 12m|0.581|1.044|0.005908|0.032438|
|Intercept 24m|0.928|0.654|0.006271|0.034553|
|Platt 12m|0.581|1.044|0.005914|0.032264|
|Platt 24m|0.936|0.648|0.006015|0.034355|
|Expanding|1.600|0.379|0.006067|0.036735|
|Weighted|1.054|0.576|0.005961|0.033862|

![Quarterly calibration drift](../reports/e02/calibration_drift.svg)

The primary update reduced mean underprediction from 13.50 to 2.54 basis points. It improved Brier at seven origins but increased pooled Brier by 0.00002485 (95% CI 0.00002205 to 0.00002765) and log loss by 0.00006024 (0.00002736 to 0.00009313). Platt 12m reduced log loss by 0.00011422 (difference interval −0.00016419 to −0.00006425) while increasing Brier by 0.00003109. AUROC was identical across strategies within origins. Time-varying transformations changed pooled ranking. See [all estimates](../reports/e02/results_overall.csv).

**Sensitivity.** Expanding calibration shared 77.09–84.14% of evaluation loans per quarter. Static overlap fell as low as 42.35%. Weighting the [common disjoint rows](../reports/e02/loan_overlap_diagnostics.csv) by snapshot count gives 633,142 observations. Intercept 12m Brier was 0.008712 versus 0.008723 raw, reversing the pooled direction. Its log loss was 0.048107 versus 0.048666. Platt 12m retained the trade-off (0.008761 and 0.047698). These are descriptive subgroup comparisons. Raw overlap is zero by construction because E02 fits no baseline parameters.

## 10. Limitations

Purging governs recalibration only. Archived scores cannot establish original feature availability, training label maturity or censoring quality. The disjoint cohort changes portfolio composition and can contain repeat observations across origins. Intervals condition on fitted forecasts, assume independent loans and omit shared macro shocks, refit uncertainty and multiplicity corrections. Mean PD errors alone cannot quantify monetary impact.

## 11. Conclusions

The primary hypothesis lacks support on the full portfolio. Improved mean agreement did not guarantee better individual risk estimates. Retain raw as a research benchmark. No model promotion or ECL change follows. A prospective replication should freeze the decision metric, training cutoffs and loan tenure strata before new outcomes arrive.

## 12. Reproducibility

Use Python 3.11, Poetry and the local Parquet matching [the manifest](../reports/e02/input.json). DuckDB uses one thread and a 512 MB limit. This setting excludes Python arrays. Grouped fits involve no sampling. Seed 20261222 is fixed.

```bash
poetry install
poetry run python -m pytest -q tests/unit/test_research_e02.py
poetry run python -m research.experiments.e02
shasum -a 256 reports/e02/* > /tmp/e02checks
poetry run python research/experiments/e02.py
shasum -a 256 -c /tmp/e02checks
```

Both runs matched across five files. Elapsed times were 4.486 and 4.620 seconds. Per-strategy times including evaluation ranged from 0.148 to 0.203 seconds across runs. The CLI prints variable timings separately to preserve deterministic files. Use --output for an alternative directory and --config for a versioned JSON path.
