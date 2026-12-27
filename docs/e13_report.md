# E13 | Survival-based LGD and cure calibration

## 1. Research question

How sensitive is observed LGD performance to incomplete follow-up and to recording zero loss when cure cash flows are unavailable?

## 2. Literature background

[E03](e03_report.md) located the largest discrepancy in cure severity. [E03C](e03c_report.md) reconstructed probation and [E03D](e03d_report.md) examined terminal ownership. The product-limit approach of Kaplan and Meier estimates survival with right censoring. Here the event is episode resolution. A separate loss amount is attached to each event.

## 3. Hypothesis

Accounting for resolution timing may reduce error against recorded targets. A credible improvement should also survive the exclusion of cure fallback zeros. Treat comparisons as retrospective diagnostics.

## 4. Dataset and assumptions

Reconstruct 30,897 strict three-month episodes from Silver through March 2026 and verify the archived two-month replay. Assign each shared terminal to its latest eligible episode across splits before selecting OOT. Match frozen lgd_v1_2 predictions by loan and entry. Maturity means at least 36 calendar months available from entry to cutoff, regardless of actual exit. OOT spans January 2022 through March 2025.

## 5. Experimental design

Reconstruct the training history separately with monthly observations and terminals strictly before January 2022. This yields 19,787 episodes. Fit within two entry balance bands split at USD 200,000, a simple diagnostic stratification. Stop observation at resolution, last servicing month or month 36. Include events in month zero and count tied censors in the risk set until after events.

Evaluate entry predictions on common resolutions through month 36. Repeat after excluding cures with no reported actual loss and no nonzero recovery or cost component. Keep unresolved outcomes out of error calculations. For early censors report expected severity conditional on subsequent resolution by month 36 separately.

## 6. Baseline methodology

Use archived predictions unchanged. All strategies face the same E03D latest-owner targets with signed flows, coupon discounting, bounded severity and flagged zero substitution. This changes the evaluation denominator and target attribution relative to E03.

## 7. Proposed methodology

For monthly risk set R and event count d, update S by multiplying by 1−d/R. Weight each event by preceding S divided by R. Sum weighted losses and divide by total event mass through 36 months. This estimates severity conditional on resolution under independent censoring within band. Restrict both sums to months after censoring for the remaining-workout diagnostic. Weighted cure events yield cumulative cure incidence.

For the two-part model use mature training resolutions. Estimate p as the cure proportion among cures and liquidations and q as the share of other documented exits. Predict (1−q)[p μ_cure + (1−p) μ_liquidation] + q μ_other. Include all cures in incidence and exclude flagged cures from μ_cure. The two bands contain 192 unflagged cures and 775 liquidations. Unflagged cure means exceed 99% in both bands, a warning of severe selection.

## 8. Evaluation metrics

Report observed divided by expected mean loss, prediction minus target bias, MAE and RMSE. [Comparison data](../reports/e13/cohort_calibration_comparison.csv) include pointwise 95% normal intervals for levels and changes from baseline using E03 loan-summed influence functions. Paired differences subtract influences within loan. [Cohort diagnostics](../reports/e13/survival_lgd_summary.csv) include cure shares and bounds assigning every fallback or unknown outcome zero or one.

## 9. Results

|Cohort with recorded zeros|Resolutions|Model|O/E|MAE|RMSE|
|---|---:|---|---:|---:|---:|
|Mature|2,331|Archived|0.553|0.424|0.436|
|Mature|2,331|Survival|0.764|0.365|0.410|
|Mature|2,331|Two-part|0.244|0.711|0.770|
|Immature|4,890|Archived|0.435|0.414|0.425|
|Immature|4,890|Survival|0.600|0.347|0.385|
|Immature|4,890|Two-part|0.193|0.744|0.792|

Survival minus archived MAE was −0.0581 [−0.0619, −0.0543] for mature and −0.0678 [−0.0702, −0.0653] for immature episodes. Removing 1,780 and 3,943 fallback zeros respectively reversed the ranking.

|Excluding fallback|n|Archived MAE|Survival MAE|Two-part MAE|Two-part O/E|
|---|---:|---:|---:|---:|---:|
|Mature|551|0.565|0.652|0.205|1.032|
|Immature|947|0.544|0.626|0.224|0.996|

Mature cumulative cure incidence was 82.96% versus 74.95% forecast. Among mature resolutions the two-part cure forecast was 64.90% versus 83.96% observed. Immature follow-up reached only 35 months. All 436 early censors had historical tail support, with conditional projected severity averaging 30.16%. The mature cohort had 16 unresolved entries and 12 resolutions after month 36.

![Recorded LGD and forecasts](../reports/e13/e13_survival_lgd.svg)

## 10. Limitations

Latest ownership can retain singleton post-cure records and discount them to cure. Recorded severity may incorporate later information. Excluding fallback changes case mix and cannot recover missing amounts. The all-entry bounds span 20.86–97.50% for mature and 15.35–97.57% for immature entries. Conditional projections omit episodes still open at horizon. Informative censoring, sparse tail support, vintage shifts and training uncertainty remain material.

## 11. Conclusions

Retain diagnostic status. The apparent winner depends on how missing cure losses enter the comparison. Reconcile dated recoveries independently before considering any model change or ECL integration.

## 12. Reproduction

Run `poetry run python -m research.experiments.e13` twice with the [config](../research/configs/e13.json) and compare SHA-256 for all four [manifest and output files](../reports/e13/input.json). DuckDB uses one thread and 512 MB. Run `poetry run ruff check` and `poetry run python -m pytest -q`. Execution took 4.193 and 3.872 seconds.
