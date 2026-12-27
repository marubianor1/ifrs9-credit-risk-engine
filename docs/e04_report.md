# E04 | Statistical learning and explanation stability for behavioural PD

## 1. Research question

Do nonlinear additive effects or boosted interactions improve 12-month probability forecasts, and how stable are their feature rankings across periods?

## 2. Literature background

[Friedman (2001)](https://doi.org/10.1214/aos/1013203451) motivates gradient boosting and partial dependence. [Van Calster et al. (2019)](https://doi.org/10.1186/s12916-019-1466-7) distinguish calibration from discrimination. [E02](e02_report.md) found that ranking alone missed substantial drift.

## 3. Hypothesis

Allowing additive curvature may lower paired Brier score and log loss relative to linear log odds. Evaluate boosting on the same contrasts. Treat ranking stability as a separate diagnostic.

## 4. Dataset and assumptions

Sample whole loans by DuckDB hash(loan_id, 20261222) modulo 100 below 3. The nominal 3% sample contains 311,706 quarterly snapshots. Join only target and split metadata from the behavioural archive to static and monthly Gold records by loan, date and vintage. Check join counts and uniqueness. Ten origination and as-of predictors in the [config](../research/configs/e04.json) cover credit score, DTI, LTV, current balance, rate, delinquency, maximum and accumulated delinquency, age and balance ratio. No archived probabilities enter fitting.

## 5. Experimental design

At 1 March 2022 pool earlier TRAIN and VALIDATION snapshots whose observation date plus 12 months is at or before origin. Purge 19,209 immature snapshots. Fit once on 191,062 snapshots from 13,789 loans with 1,937 positives through March 2021. Evaluate 101,435 snapshots from 10,917 loans with 685 positives through March 2025, matured by March 2026. Year counts are 26,817, 30,850, 34,619 and 9,149 respectively. Earlier studies inspected OOT. This is retrospective. Servicing loans can recur across periods.

## 6. Baseline methodology

Median imputation and standardisation fitted only on training rows precede L2 logistic regression. No class weighting, external calibration or OOT tuning.

## 7. Proposed methodology

Compare additive cubic B-splines with five uniform knots per feature and L2 logistic regression against histogram boosting with 70 iterations, 12 leaves, rate 0.06 and minimum leaf size 150. Use train medians for both. Fixed seeds and single-thread numerical pools constrain variation.

## 8. Evaluation metrics

Report AUROC, average precision, Gini, Brier, natural log loss, joint calibration intercept and slope, observed/expected ratio and score PSI relative to each model's training distribution with half-count smoothing. [E02](e02_report.md) gives the paired loan-cluster variance. Apply it to both losses overall and by year. Compare permutation increases in log loss over three repeats between 2022–23 and 2024–March 2025. Spearman correlation uses all ten ranks. SHAP and ALE packages were absent. Export brute-force partial dependence endpoints on each window's grid.

## 9. Results

|Model|AUROC|AP|Brier|Log loss|O/E|PSI|Rank correlation|
|---|---:|---:|---:|---:|---:|---:|---:|
|Logistic|0.8325|0.1988|0.006571|0.038174|0.341|0.316|0.891|
|Spline logistic|0.8399|0.1997|0.006223|0.034983|0.422|0.180|0.927|
|Histogram boosting|0.8293|0.1747|0.006862|0.039984|0.320|0.254|0.952|

![Model and explanation comparison](../reports/e04/e04_performance_and_xai.svg)

Spline Brier changed by −0.000347 (95% CI −0.000461 to −0.000234), log loss by −0.003191 (−0.003744 to −0.002639). Boosting increased Brier by 0.000292 (0.000144 to 0.000439) and log loss by 0.001810 (0.001189 to 0.002432). Both nonlinear models ranked current delinquency first in both windows. Boosting had the most stable ranks despite the largest loss. The spline predicted 1.599% versus 0.675% observed.

|Seconds on this host|Fit runs 1 / 2|OOT prediction runs 1 / 2|
|---|---|---|
|Logistic|0.1329 / 0.1191|0.0049 / 0.0042|
|Spline logistic|0.3125 / 0.3184|0.0729 / 0.0726|
|Histogram boosting|0.7170 / 0.7158|0.1155 / 0.1134|

## 10. Limitations

One loan sample and one origin limit generalisation. Intervals condition on fits and ignore shared shocks. Correlated delinquency measures complicate independent permutation and partial dependence. Window-specific grid endpoints differ. Model ranks depend on the fixed hyperparameters. The local host emitted a physical-core detection warning and fell back to logical core detection.

## 11. Conclusions

Spline logistic merits additional rolling evaluation. Its remaining aggregate overprediction precludes promotion. Explanation stability alone would have favoured a less accurate model.

## 12. Reproduction

Use Python 3.11, Poetry and [hashed local inputs](../reports/e04/input.json). DuckDB uses one thread and 512 MB. Timing prints separately.

```bash
poetry run python -m research.experiments.e04
shasum -a 256 reports/e04/* > /tmp/e04.sha
poetry run python research/experiments/e04.py
shasum -a 256 -c /tmp/e04.sha
poetry run ruff check
poetry run python -m pytest -q
```
