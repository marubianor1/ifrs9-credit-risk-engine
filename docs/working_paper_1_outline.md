# Working paper 1 | When does rolling recalibration improve interpretable mortgage default forecasts?

Provisional manuscript outline for a retrospective empirical study. The central claim concerns 12-month probability accuracy under temporal shift. Monetary effects and production readiness remain outside the evidence.

## 1. Abstract and research question

Open with the practical decision facing a validator who observes excessive predicted defaults. Should the team adjust the level of an interpretable model, allow its slope to change, or retain frozen estimates? Lead with E11's paired loss reduction, residual overprediction and lower pooled discrimination. Describe the evaluation window as previously inspected.

## 2. Motivation and contribution

Separate three questions that require different comparisons.

1. Does an update improve probability forecasts for the archived scorecard? Use E01 and E02 to motivate the risk of assuming recalibration always helps.
2. Does additive curvature improve on linear log odds? Use E04 within its purged sample.
3. What does a mature rolling update add to the frozen spline? Use E11 as the primary analysis. Explain how changing only the intercept retains the shape of each additive log-odds effect.

Use the calibration literature linked in [E04](e04_report.md) to frame the distinction between ranking and probability accuracy. Verify any further references before drafting.

## 3. Data and information sets

Show the path from archived quarterly mortgage outcomes to the deterministic 3% whole-loan sample. Distinguish the 3,384,069 observations in E01 and E02 from the common 101,435 observations in E04, E09 and E11. Explain overlapping horizons, repeated loans, the March 2022 fit and evaluation through March 2025. Draw the 12-month delay from observation to label availability and the transition from historical quarterly fits to frozen forecasts.

## 4. Methods and inference

Describe logistic and additive cubic spline benchmarks, then the four calibration rules. Define the primary estimand as mean paired Brier difference for rolling intercept versus frozen spline, with equal snapshot weights. Report loan-clustered 95% intervals, both frozen references, secondary log loss and membership contrasts. Separate evaluation calibration coefficients from fitted update parameters. Explain why a time-varying intercept can change pooled AUROC.

## 5. Results and evidence map

|Study|Evidence to report|Interpretation boundary|
|---|---|---|
|[E01](methodology.md)|Validation update increased Brier by 0.00023725 [0.00022644, 0.00024807].|Adjacent label windows overlap.|
|[E02](e02_report.md)|Purged rolling intercept increased Brier by 0.00002485 [0.00002205, 0.00002765]. The direction reversed on 633,142 disjoint observations.|Loan composition warrants separate analysis.|
|[E04](e04_report.md)|Spline versus logistic reduced Brier by 0.00034714 and raised AUROC from 0.8325 to 0.8399. Spline O/E was 0.422.|Additive curvature left material overprediction.|
|[E11](e11_report.md)|Rolling intercept versus spline reduced Brier by 0.000275 and log loss by 0.003611. O/E reached 0.854 and pooled AUROC fell to 0.8357.|Brier improved in 11 of 13 quarters. Expanding Platt worsened both losses.|
|[E09](e09_report.md)|With 30% synthetic missingness, frozen spline AUROC fell to 0.7996 while Brier reached 0.006227. Clean 5% uncertainty referral captured 42.57% of squared error.|These stress and referral results concern the frozen model. Analyst effectiveness remains unmeasured.|

## 6. Robustness and interpretation

Report E11 unseen and seasoned Brier improvements separately. The difference in changes has a 95% interval spanning zero. Discuss the risk of transferring calibration parameters across historical spline fits. Use E09 to motivate monitoring feature availability and validating reporting controls. Existing generation returned all eight invalid test claims, so automated narratives require independent review.

## 7. Exhibits and supplementary material

- Figure 1 will show the first and last eligible snapshots at each origin using [fold metadata](../reports/e11/results_by_origin.csv).
- Table 1 will reconcile study populations and information cutoffs. Table 2 will reproduce [six pooled strategies](../reports/e11/results_overall.csv), reporting paired uncertainty against both references.
- Figure 2 will use the [paired loss plot](../reports/e11/e11_spline_recalibration.svg). Table 3 will show [membership contrasts](../reports/e11/loan_disjoint_sensitivity.csv).
- The appendix will document E09 stress tests, E11 historical fit dates, configuration hashes and computational cost.

## 8. Discussion and next validation

The opposite E02 and E11 directions motivate a matched study of model and update interactions. Apply identical recalibration rules to logistic and spline forecasts on the same loans and origins, then estimate the paired interaction. Freeze the design before obtaining fresh mature outcomes. Include uncertainty across calendar periods and perturb the updated model directly. Retain the [E10 governance decision](e10_synthesis_report.md) pending independent validation.
