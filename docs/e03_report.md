# E03 | LGD Recovery Maturity, Resolution Selection Bias, and Model Robustness

Retrospective diagnostic of frozen lgd_v1_2 · 22 December 2026

## 1. Research question

How much of the out-of-time overprediction survives longer follow-up, and which part of the cure and severity model accounts for the residual gap?

## 2. Literature background

[Witzany, Rychnovský and Charamza](https://www.econstor.eu/bitstream/10419/83464/1/625128974.pdf) discuss incomplete recovery observations in LGD estimation. A resolved-only mean can vary with the time available to observe slow workouts. We therefore compare follow-up restrictions and bound the missing targets. [Cameron and Miller (2015)](https://doi.org/10.3368/jhr.50.2.317) motivate clustering repeated episodes by loan.

## 3. Hypothesis

If short follow-up selects disproportionately low-loss resolutions, restricting evaluation to older defaults should increase observed/expected LGD (O/E) and reduce signed overprediction. A stronger test asks whether any assignment of missing bounded targets can eliminate the aggregate gap. E01's audit already disclosed the overall gap. These tests are exploratory.

## 4. Dataset and assumptions

The archived Freddie Mac episode file contains 31,685 unique loan–episode pairs. Keep TRAIN, VALIDATION, OOT and OUT_OF_TIME separate. The primary OOT cohort covers January 2022 through March 2025. March 2026 is the administrative cutoff. Equal episode weights apply throughout.

The [historical framework](../src/ifrs9/lgd/framework.py) links default entries to the first zero-balance record within 60 months. A cure on or before that record takes precedence. Other documented terminals include exits outside foreclosure. Cure timing can exceed 60 months (17 earlier-split episodes). The exposure basis uses positive removal UPB when available, otherwise default exposure. The model adds discounted signed sale and insurance recoveries, expenses, accrued interest, bankruptcy and modification costs to exposure and divides by exposure. Discounting uses months to resolution and a monthly interest-rate proxy. Cures with no recorded cash flows and missing actual loss receive a zero fallback. The realized measure here is the archived target clipped to [0,1]. It is a proxy for economic loss.

## 5. Experimental design

Calendar follow-up equals months from default to cutoff, regardless of outcome. Actual workout duration runs from default to recorded cure or terminal event. Unresolved observations remain right-censored, with missing target. The [cohort table](../reports/e03/cohort_maturity_summary.csv) reports resolved-only duration quantiles and fixed-horizon resolution shares among episodes old enough to reach each horizon. Blank cells indicate no support.

The primary comparison uses at least 36 months of calendar follow-up versus all resolved OOT. This includes early 2023. Restricting to entire eligible default years leaves 2022 alone. Also evaluate 12, 24 and 60 months. Compare final archived outcomes available at cutoff without truncating later resolutions at each threshold. Stratify separately by observed workout duration, default year, origination vintage, terminal type, target sign and cash-flow timing.

## 6. Baseline methodology

Reconcile all resolved OOT predictions to backtesting_split.csv before export, including counts, means, O/E, MAE and RMSE. Of 7,951 defaults, 7,552 resolved across 6,037 loans and 399 remain unresolved. Mean predicted LGD on resolved episodes was 38.32% versus 19.95% realized.

## 7. Diagnostic methodology

Let p be predicted cure probability, z the observed cure indicator, c and s predicted cure and non-cure severities, y the target and P final predicted LGD. For m = pc + (1−p)s, replace predicted branch weights first, then conditional severities. The exact identity is

    P − y = (p−z)(c−s) + (1−z)(s−y) + z(c−y) + (P−m).

The first term measures the probability contribution. The next two measure conditional severity contributions on their realized branches. The last captures scaling and clipping. Both the stored prediction and identity are checked episode by episode. The [decomposition](../reports/e03/lgd_decomposition.csv) also reports unweighted within-branch errors and the cure-rate gap separately. Only the four contributions sum to total bias.

For bounds, keep resolved outcomes fixed and assign every unresolved target zero or one. Compare against predictions on **all** episodes. These are support bounds conditional on recorded targets.

## 8. Evaluation metrics

Bias is mean predicted minus realized LGD. O/E is the ratio of means. For a sample of n episodes use centred paired errors divided by n as influence contributions for bias, absolute errors for MAE and squared errors divided after centring by 2 × n × RMSE for RMSE. O/E uses (y − O/E × P) divided by the sum of P. Aggregate contributions by loan. For a subset change subtract full-sample loan contributions, filling absent loans with zero to retain covariance. With G loans and contributions S, use estimate ± 1.96 √[G/(G−1) Σ S²]. Component means use the same clustered mean procedure. Intervals are pointwise.

## 9. Results

|Available follow-up|Resolved / eligible|Predicted|Realized|O/E|Bias (pp)|MAE|RMSE|
|---|---:|---:|---:|---:|---:|---:|---:|
|All OOT, ≥12 months|7,552 / 7,951|38.32%|19.95%|0.521|18.37|0.421|0.433|
|≥24 months|4,660 / 4,741|38.20%|22.50%|0.589|15.70|0.424|0.438|
|≥36 months|2,426 / 2,441|38.12%|25.10%|0.658|13.02|0.431|0.445|
|<36 months|5,126 / 5,510|38.42%|17.52%|0.456|20.90|0.416|0.427|
|2022 only|1,889 / 1,899|38.14%|26.60%|0.698|11.54|0.435|0.450|

At 36 months the paired change in O/E was +0.138 (95% CI +0.103 to +0.173). Bias fell 5.35 percentage points (change −6.68 to −4.02 pp), while MAE increased 0.0103 (0.0068 to 0.0137) and RMSE increased 0.0124 (0.0088 to 0.0161). No OOT episode reached 60 months.

![Resolution and realized severity](../reports/e03/lgd_maturity_and_bias.svg)

Resolved shares fell from 99.47% in 2022 to 86.14% in January–March 2025. Median resolved duration was five months in 2022–24 and four in 2025. Realized LGD rose from 19.42% for durations under 12 months to 22.02%, 29.56% and 53.99% in successive workout bands. Only nine resolutions took 36 months or longer. See [all strata and confidence intervals](../reports/e03/resolution_selection_diagnostics.csv).

Across **all** OOT episodes mean predicted LGD was 38.33%. Even extreme assignments to unresolved cases bound mean LGD at 18.95–23.97%. Missing resolutions alone cannot account for at least 14.36 percentage points of overprediction.

|Contribution to resolved bias|Percentage points|95% CI (pp)|
|---|---:|---:|
|Cure probability|−1.93|−2.39 to −1.47|
|Non-cure severity|+0.68|+0.38 to +0.98|
|Cure severity|+19.16|+18.39 to +19.93|
|Final calibration|+0.46|+0.455 to +0.457|
|Total|+18.37|+17.34 to +19.40|

The cure probability was 3.07 pp too high, partially offsetting severity bias. Among 1,113 non-cures, conditional severity was 4.62 pp too high. Among 6,439 cures, conditional severity was 22.47 pp too high. The cure contribution remained +14.12 pp at ≥36 months.

The unconditional prediction averaged 38.21% for cures versus 9.08% realized. Of 5,805 zero-loss cures, 5,804 used the fallback. Of 634 positive-loss cures, 610 had terminal dates after cure. Other documented terminals averaged 38.98% predicted versus 94.37% realized. REO averaged 38.23% versus 52.92%, third-party sales 39.03% versus 19.70%, and short sales or charge-offs 41.74% versus 46.73%. These conditional comparisons describe observed outcomes after default.

## 10. Limitations

The frozen target can include terminal information dated after cure while discounting to cure. Resolution date alone cannot establish cash-flow availability. In total, 1,161 OOT cures had later terminals. Independent ledger reconciliation and duplicate terminal attribution across redefaults remain open. Follow-up varies with vintage and economic conditions, preventing causal identification of selection effects. Administrative age may exceed actual servicing observation. Normal intervals assume independent loans, condition on fitted models and are fragile for sparse groups. Decomposition depends on substitution order.

## 11. Conclusions

Longer follow-up reduces aggregate overprediction while individual error increases. Cure severity dominates the remaining gap. Retain the demonstration-only decision. Prioritise a dated reconciliation of cure fallbacks, terminal attribution and non-credit exits before testing model changes. No replacement was trained or integrated into ECL.

## 12. Reproducibility

Use Python 3.11, Poetry, the [versioned configuration](../research/configs/e03.json) and local artifacts matching the [manifest](../reports/e03/input.json). DuckDB runs with one thread and a 512 MB limit. The analysis uses no random sampling. Runtime prints separately.

```bash
poetry install
poetry run python -m pytest -q
poetry run ruff check
poetry run python -m research.experiments.e03
shasum -a 256 reports/e03/* > /tmp/e03-hashes
poetry run python research/experiments/e03.py
shasum -a 256 -c /tmp/e03-hashes
```
