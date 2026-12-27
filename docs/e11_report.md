# E11 | Rolling recalibration of interpretable nonlinear PD models under temporal shift

## 1. Research question

Can a quarterly update to the level of a frozen additive spline improve 12-month mortgage default probabilities as portfolio risk changes? Does the improvement extend to loans absent from the calibration history?

## 2. Literature background

[Van Calster et al. (2019)](https://doi.org/10.1186/s12916-019-1466-7) distinguish probability calibration from ranking. [E02](e02_report.md) found higher Brier loss after updating the archived scorecard. [E04](e04_report.md) found lower losses from additive curvature alongside persistent overprediction. E11 tests the combination on the E04 panel.

## 3. Hypothesis

The [local protocol](../research/configs/e11.json) was fixed before E11 evaluation at base commit 04b6b04. The primary comparison requires a negative upper loan-clustered 95% confidence limit for pooled rolling-intercept Brier minus frozen spline Brier. Other contrasts are secondary and pointwise. Registration was local, without independent timestamping. E01, E02, E04 and E09 had already examined the period.

## 4. Dataset and assumptions

E04 selects whole loans with DuckDB hash(loan_id, 20261222) modulo 100 below three. Its 311,706 quarterly snapshots join archived split and outcome metadata to Gold origination and servicing data. The ten predictors cover credit, leverage, balance, rates, delinquency and age. Assume labels become available exactly 12 calendar months after observation. Positive counts refer to snapshots, which may share an eventual default.

## 5. Experimental design

At 1 March 2022, 191,062 training and validation snapshots had mature labels. E04 excluded 19,209 immature rows from that fit. Each strategy scores the same 101,435 observations on 10,917 loans with 685 positives across 13 quarters from March 2022 through March 2025. All evaluation labels mature by March 2026. This is a retrospective rolling-origin analysis.

For each historical quarter from March 2019 through December 2021, refit the E04 spline using only labels mature by that quarter and score that quarter out of time. This avoids producing early calibration scores from a model trained on their outcomes. From March 2022 onward use the frozen spline. The [manifest](../reports/e11/input.json) records the 12 historical fit cutoffs.

## 6. Baseline methodology

Refit E04 logistic and additive cubic spline logistic models once at the first origin, retaining training-only preprocessing, L2 regularisation and five uniform spline knots per predictor. Both frozen forecasts reproduce E04 pooled AUROC, average precision, Brier, log loss, O/E and PSI within 1e-10.

## 7. Proposed methodology

At origin t a snapshot dated s enters calibration only if m = s + 12 months ≤ t. Rolling updates also require m > t − 12 months. Thus the first rolling fit uses June 2020 through March 2021 snapshots. Eligible historical forecasts enter with their observed outcomes. Earlier OOT labels enter only after maturity.

Fit logit(updated PD) = a + b logit(frozen PD) by unpenalised logistic likelihood on historical scores. The rolling intercept fixes b at one, preserving additive feature effects on log odds. Rolling Platt estimates both parameters. Expanding Platt uses all eligible scores since March 2019. Weighted Platt uses the expanding history with weights halving every 12 months of maturity age. Clip probabilities at 1e-10 and its complement.

## 8. Evaluation metrics

Weight snapshots equally. Report AUROC, average precision for PR-AUC, Gini (twice AUROC less one), Brier, natural log loss, joint logistic calibration intercept and slope, observed divided by expected defaults (O/E), and population stability index (PSI). Use E04 bins with 0.5 added per cell and the corresponding frozen training distribution. Spline PSI therefore includes movement caused by the update.

For each loss and frozen comparator, centre paired differences, sum by loan and divide by sample size. With G loans, multiply the sum of squared contributions by G/(G−1) for the variance and use a 1.96 normal critical value. For subgroup differences subtract contributions within loan before squaring. A loan can move from unseen to seasoned. Unseen means absent at that origin from all mature calibration history. A second definition also excludes base training loans.

## 9. Results

[Overall estimates](../reports/e11/results_overall.csv) and [paired intervals](../reports/e11/e11_spline_recalibration.svg) support the primary hypothesis. Observed PD was 0.6753%. The rolling intercept reduced mean predicted PD from 1.5989% to 0.7906%.

|Strategy|AUROC|PR-AUC|Brier|Log loss|O/E|PSI|
|---|---:|---:|---:|---:|---:|---:|
|Frozen logistic|0.8325|0.1988|0.006571|0.038174|0.341|0.316|
|Frozen spline|0.8399|0.1997|0.006223|0.034983|0.422|0.180|
|Rolling intercept|0.8357|0.1974|0.005949|0.031372|0.854|0.385|
|Rolling Platt|0.8353|0.1973|0.005948|0.031355|0.847|0.580|
|Expanding Platt|0.8384|0.1944|0.006449|0.043088|0.279|4.859|
|Weighted Platt|0.8302|0.1951|0.006078|0.035278|0.458|0.557|

|Rolling intercept minus comparator|Brier difference [95% CI]|Log loss difference [95% CI]|
|---|---:|---:|
|Frozen spline|−0.000275 [−0.000393, −0.000156]|−0.003611 [−0.004350, −0.002872]|
|Frozen logistic|−0.000622 [−0.000795, −0.000449]|−0.006802 [−0.007814, −0.005791]|

The rolling intercept lowered Brier in 11 of [13 quarters](../reports/e11/results_by_origin.csv). March and December 2022 worsened. Quarterly O/E ranged from 0.433 to 1.444. Pooled calibration intercept and slope were 0.013 and 1.049. Quarter-specific level changes preserve within-quarter ordering but can change pooled ranking. Rolling Platt had a slightly lower point estimate. No direct superiority test was registered. Expanding Platt increased both losses against the frozen spline.

Both [membership definitions](../reports/e11/loan_disjoint_sensitivity.csv) gave identical groups. Against frozen spline, unseen Brier fell by 0.000468 (18,888 rows) and seasoned Brier by 0.000230 (82,547 rows). The unseen-minus-seasoned signed change was −0.000238 [−0.000509, 0.000034]. Evidence for differential Brier benefit is inconclusive. The secondary log loss contrast was −0.001973 [−0.003850, −0.000097].

## 10. Limitations

Loan clustering allows dependence across observations of the same loan. It omits common calendar shocks and uncertainty in model fitting. The sample has only 13 origins. Early scores come from successive fits with different training histories, which may affect transfer of calibration parameters, especially for expanding windows. Unseen loans can differ in age and risk. E02 and E11 use different base models and samples. Their contrast cannot isolate a causal effect of nonlinearity.

## 11. Conclusions

A level update improved both pooled losses while leaving residual overprediction and substantial quarter-to-quarter instability. Retain this combination as a research challenger for prospective evaluation. E10 gates remain unchanged and E08 remains blocked.

## 12. Reproduction

From the repository root run `poetry run python -m research.experiments.e11` twice and compare SHA-256 for all five files under `reports/e11/`. Use the locked environment, DuckDB with one thread and 512 MB, and single-thread numerical fitting. Run `poetry run python -m pytest -q` and `poetry run ruff check`. The CLI prints runtime separately from deterministic artifacts.

The two runs took 8.672 and 8.106 seconds. In the first run, frozen logistic and spline fitting plus scoring took 0.149 and 0.547 seconds. Historical scoring took 2.603 seconds. Incremental update and scoring times were 0.056, 0.059, 0.192 and 0.173 seconds for rolling intercept, rolling Platt, expanding Platt and weighted Platt respectively. Total time includes data access, evaluation and hashing.
