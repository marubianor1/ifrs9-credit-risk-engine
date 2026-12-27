# E05 | Survival analysis, competing risks and lifetime PD

## 1. Research question

How does modelling prepayment change default incidence and calibration through month 36?

## 2. Literature background

The [BMJ competing-risk validation guide](https://www.bmj.com/content/377/bmj-2021-069249.long) motivates cumulative incidence and censoring-adjusted Brier scores. The [existing PD framework](../src/ifrs9/pd/framework.py) smooths rating hazards, reduces survival by defaults and reconciles year one. Its transitions join ratings at fixed offsets and use the future target for default. This diagnostic uses first events.

## 3. Hypothesis

Modelling departures explicitly should reduce cumulative default forecasts relative to net default risk. Whether this improves observed calibration is empirical.

## 4. Dataset and assumptions

Hash loan IDs with seed 20261222 and keep buckets 0–7 modulo 100. Enter at the first Silver report if active. Join Gold origination score, LTV and DTI. Default takes priority for 3+ months delinquency, RA or codes 02, 03, 09. Code 01 combines prepayment and maturity. Other terminal codes end follow-up as censoring.

## 5. Experimental design

Fit on 23,462 loans whose entry plus 36 months falls by December 2020. Evaluate 4,043 entrants in 2021 and 3,972 in 2022, all administratively mature by March 2026. Stop at first event, last continuous month before a reporting gap, end of reporting or month 36. No post-gap re-entry. Events at month t contribute exposure through t. Censoring occurs after that month's observation.

## 6. Baseline

Use the crude training fraction defaulting within 12 months over all entrants and compound as 1 − (1 − PD)^(t/12). This deliberately ignores censoring and prepayment.

## 7. Proposed methodology

Fit grouped logistic person-month likelihoods with training-median imputation, linear score bands of 25 points, LTV and DTI bands of ten and duration indicators ending at months 3, 6, 12, 18, 24, 30 and 36. Binary logistic removes prepayers after their last observed month. Multinomial logistic models active, default and paid outcomes. Accumulate default hazard times prior survival, subtracting both causes from survival only in the competing model. Verify total probability conservation.

## 8. Evaluation metrics

Within cohort, update censor survival after each month's events by the fraction remaining among non-events. Weight known defaults and prepayments by inverse censor survival just before their event, survivors by the corresponding horizon weight and earlier censored rows by zero. Prepayment fixes default outcome at zero. Report weighted observed incidence and Brier, mean prediction across entrants, prediction minus observed bias and O/E. Pool cohorts by entry count.

## 9. Results

|Months|Observed|Naive PD|Net hazard PD|Competing PD|Brier, naive / net / competing|
|---|---:|---:|---:|---:|---|
|12|0.525%|0.226%|0.233%|0.222%|0.005232 / 0.005218 / 0.005219|
|24|1.289%|0.451%|0.635%|0.585%|0.012789 / 0.012638 / 0.012653|
|36|2.165%|0.676%|1.417%|1.207%|0.021403 / 0.020854 / 0.020926|

![Cumulative incidence](../reports/e05/survival_curves.svg)

At month 36 the competing model predicted 1.02% against 1.09% in 2021 and 1.39% against 3.26% in 2022. Predicted prepayment was 25.00% and 25.34% versus 13.45% and 14.00% observed. The cohorts recorded 44 and 129 defaults, respectively, with 6 and 16 censored before month 36.

## 10. Limitations

Marginal censor weighting assumes independent censoring within cohort. Entry is first observation, potentially after origination. The net hazard addresses a different estimand. Only two test cohorts and 36 months are supported. Small Brier differences are descriptive. No extrapolation to contractual lifetime is justified.

## 11. Conclusions

The net hazard had the lowest pooled Brier at the three checkpoints. Both fitted models understated 2022 risk. Validate prepayment and default jointly over additional mature vintages before E08.

## 12. Reproduction

Use Python 3.11, Poetry and [manifest inputs](../reports/e05/input.json). DuckDB uses one thread and 512 MB. Timing prints separately.

```bash
poetry run python -m research.experiments.e05
shasum -a 256 reports/e05/* > /tmp/e05.sha
poetry run python research/experiments/e05.py
shasum -a 256 -c /tmp/e05.sha
poetry run ruff check
poetry run python -m pytest -q
```
