# E03D | Unique cash-flow attribution and LGD target reconstruction

## 1. Research question

How sensitive is recorded loss severity to ownership of a terminal record shared by multiple defaults?

## 2. Literature background

[Witzany et al.](https://www.econstor.eu/bitstream/10419/83464/1/625128974.pdf) discuss incomplete recoveries. [E03B](e03b_report.md) documented missing amounts and [E03C](e03c_report.md) isolated probation effects. Here the uncertainty concerns allocation at fixed probation.

## 3. Hypothesis

Removing later cash flows from cured entries should lower recorded LGD. Consolidation may also change the composition of the evaluation set.

## 4. Dataset and assumptions

Replay Silver through March 2026 using E03C strict three-month probation. Use 30,897 episodes and frozen forecasts linked by loan and entry month. OOT includes January 2022 through March 2025 entries. A loan and reporting month identify a terminal.

## 5. Experimental design

Assign ownership across splits before restricting to resolved OOT entries. Compare both rule-specific samples and their intersection on entry keys. Count current-period modification records from default through cure. Missing payment records preclude verification of economic loss.

## 6. Baseline

Keep the E03C removal-balance exposure basis, signed recoveries, coupon discounting, zero fallback and bounded target. The 13,710 assignments reference 11,667 terminals. Of these, 1,225 appear twice and 355 at least three times, with a maximum of seven. The 2,043 excess uses carry $7.23 million in repeated positive loss fields.

## 7. Alternative rules

Latest only removes earlier assignments, retaining the cure with zero fallback. First consolidated collapses a shared terminal group to the first default and discounts terminal flows from report month to that entry using its coupon. Singletons retain baseline treatment. Truncation removes all post-cure terminals, including singletons. Only 5,428 terminal records survive truncation. Each alternative passes the zero-repeat assertion.

## 8. Metrics

Report episode means, observed/predicted ratio, prediction minus outcome bias, MAE and RMSE. Changes use [E03 loan influence intervals](e03_report.md), subtracting baseline contributions by loan with absent contributions set to zero. Matched contrasts are paired. Full comparisons also include composition changes. Intervals are pointwise 95% conditional on the archive.

## 9. Results

|Rule|Eligible n|LGD|O/E|Bias (pp)|MAE|RMSE|Matched LGD change (pp), 95% CI|
|---|---:|---:|---:|---:|---:|---:|---|
|Duplicated|7,233|21.03%|0.548|17.32|0.423|0.436|Reference|
|Latest only|7,233|18.17%|0.474|20.18|0.417|0.429|−1.34 [−1.62, −1.07]|
|Truncated|7,233|13.83%|0.361|24.52|0.407|0.417|−4.06 [−4.55, −3.58]|
|First consolidated|6,464|16.28%|0.424|22.11|0.413|0.423|+1.94 [1.61, 2.28]|

![Eligible and matched LGD](../reports/e03d/attribution_robustness.svg)

The matched baseline is 14.34% on 6,464 entries. Among 5,483 baseline fallback cures, 2,833 show nonzero modification costs, 777 have only zero reported values and 1,873 have no value. Replacing signal-positive fallback zeros by one raises mean LGD from 21.03% to 60.20%. Replacing all fallback zeros gives 96.84%. These are extreme support bounds, not loss forecasts.

## 10. Limitations

Repeated field values need not imply repeated payments. Zero and missing monthly signals cannot establish full recovery. Consolidation changes exposure timing and eligibility. Economic ownership remains unidentified.

## 11. Conclusions

The direction of the consolidation contrast reverses on matched entries. Unique attribution alone cannot establish target validity. Preserve the existing demonstration-only decision.

## 12. Reproduction

Use Python 3.11 and Poetry with the [manifest inputs](../reports/e03d/input.json). Run the following from the root. No model is fitted.

```bash
poetry run python -m research.experiments.e03d
shasum -a 256 reports/e03d/* > /tmp/e03d.sha
poetry run python research/experiments/e03d.py
shasum -a 256 -c /tmp/e03d.sha
poetry run ruff check
poetry run python -m pytest -q
```
