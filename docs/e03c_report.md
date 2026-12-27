# E03C | Default Episode Reconstruction and Cure Probation Robustness

Retrospective Silver replay · 22 December 2026

## 1. Research question

How does counting consecutive non-default months affect episode boundaries, subsequent default, repeated terminal assignments and apparent calibration of the frozen lgd_v1_2 predictions?

## 2. Literature background

[Witzany, Rychnovský and Charamza](https://www.econstor.eu/bitstream/10419/83464/1/625128974.pdf) discuss incomplete workout information. Longer probation changes which workouts resolve before the observation cutoff. [E03](e03_report.md) documented maturity sensitivity and [E03B](e03b_report.md) traced terminal reuse. This experiment varies the cure rule while preserving the archived cash-flow conventions. Loan-level inference follows [Cameron and Miller (2015)](https://doi.org/10.3368/jhr.50.2.317).

## 3. Hypothesis

A strict third month should merge short interruptions in default, lowering episode and repeat counts. Six and twelve months assess sensitivity. Changes in recorded severity may reflect both a different resolved population and different outcomes at the same default entry. This retrospective analysis is exploratory.

## 4. Dataset and assumptions

Read 15 Freddie Mac Silver performance partitions through March 2026. The default screen independently identifies 24,171 loans with 1,799,330 monthly observations across their histories. Follow the [historical flag definition](../src/ifrs9/targets/factory.py#L86). Delinquency of at least three months, RA or zero-balance code 02, 03 or 09 triggers default. As in the archived rule, a reported row without a positive trigger counts as non-default. Missing entire months break a streak.

All splits include entries through the cutoff. OOT means a default entry from January 2022 through March 2025. Later observations remain available for resolution and redefault, including across split boundaries. No Silver, Gold or archived data are rewritten.

## 5. Experimental design

Replay each loan chronologically. The first default opens an episode. Further default months reset the clean count while keeping the episode open. Each subsequent observed non-default month increments the count. After a gap, the next clean observation starts at one. A cure closes that episode and the next default opens another. A short final streak leaves cure missing. A documented terminal can still resolve the episode.

The [LGD logic](../src/ifrs9/lgd/framework.py#L292) assigns each entry its first zero-balance record within 0–60 months. Cure wins ties. Liquidation here groups third-party sales, short sales/charge-offs and REO dispositions. Other documented exits (01, 15, 16, 96) remain separate. The original 60-month search limit applies to terminal records only.

## 6. Archived baseline and defect

In the [streak SQL](../src/ifrs9/targets/factory.py#L288), default starts a new partition. CASE displays zero for that row, but row_number still includes it. The first two clean rows receive positions two and three. Position three satisfies the configured threshold. When a gap starts the group on a clean row the offset disappears. The archived_bug_2m replay explicitly requires two clean months after contiguous default and three when the clean group begins after a gap.

All 31,685 entry keys matched the archive. The run checks cure and terminal months, resolution type, OOT membership and clipped LGD (absolute tolerance 10⁻¹², including missingness) before exporting. The baseline also reproduced 2,348 repeated terminal assignments.

## 7. Proposed methodology

The strict rules require three, six or twelve actual consecutive clean observations. Recompute exposure from default balance or previous calendar month, with positive terminal removal balance taking priority for resolved targets. Discount signed recoveries and costs using the default coupon and revised resolution duration. Retain the original zero cure fallback, clipping and post-cure terminal lookup. This isolates probation sensitivity while preserving known attribution limitations.

Join frozen predictions by loan and entry month, since episode ordinals change. Every reconstructed entry matched. Compare each rule's resolved sample and the intersection of entries resolved under all four rules. No model was fitted.

## 8. Evaluation metrics

- Report counts, shares of all episodes and shares among resolutions. Cure durations measure months from entry to cure for cure resolutions only.
- The observed 12-month redefault share divides cures followed by another entry in months 1–12 by all cures. Calendar sensitivity requires 12 months to cutoff. Observed-span sensitivity also requires the loan's last report to reach month 12. Neither removes all selection from gaps or competing exits.
- Within each scope, count extra uses of each loan–terminal month after reserving one assignment for the latest entry. Sum positive reported loss and signed recoveries on extra rows. Missing reported losses contribute no amount. The CSV also flags earlier assignments reused outside OOT.
- Bias is mean prediction minus realized LGD. O/E is the ratio of observed to predicted means. MAE and RMSE weight episodes equally. For common entries, centre each paired target change from baseline, sum by loan and divide by entry count. With G loans and scores S, pointwise 95% intervals use mean change ± 1.96 √[G/(G−1) Σ S²].

## 9. Results

![Episode counts, observed redefaults and repeated assignments](../reports/e03c/probation_robustness.svg)

|Scope and rule|Episodes|Resolved|Unresolved|Cures|Liquidations|Other exits|Cure months, median [IQR]|Redefault|
|---|---:|---:|---:|---:|---:|---:|---|---:|
|All · archived|31,685|29,313|2,372|24,567|1,272|3,474|5 [3–10]|22.31%|
|All · 3m|30,897|28,259|2,638|23,178|1,271|3,810|7 [4–12]|20.79%|
|All · 6m|28,507|25,257|3,250|18,990|1,266|5,001|10 [7–16]|14.87%|
|All · 12m|26,566|22,424|4,142|14,304|1,263|6,857|17 [14–24]|9.85%|
|OOT · archived|7,951|7,552|399|6,439|216|897|5 [2–8]|33.69%|
|OOT · 3m|7,685|7,233|452|6,057|214|962|6 [3–9]|32.10%|
|OOT · 6m|6,818|6,043|775|4,736|206|1,101|9 [6–13]|24.03%|
|OOT · 12m|5,998|4,427|1,571|3,000|200|1,227|15 [12–19]|13.37%|

Across all splits, strict three months reduced episodes by 788 and repeats by 305 (13.0%). The cure share fell from 77.54% to 75.02% and liquidation share rose from 4.01% to 4.11%. For OOT cures with at least twelve months to cutoff, redefault rates were 35.38%, 33.60%, 25.72% and 16.06% in rule order.

|Rule|All repeats|OOT repeats|All repeated positive loss ($m)|All repeated signed recoveries ($m)|
|---|---:|---:|---:|---:|
|Archived|2,348|413|8.28|−52.88|
|3m|2,043|349|7.23|−47.02|
|6m|1,203|161|3.86|−24.89|
|12m|579|55|1.81|−11.78|

The [duplication table](../reports/e03c/redefault_and_duplication_comparison.csv) distinguishes 413 repeated OOT uses within OOT from 468 when later splits are included. These are potential source-field duplications. Their sums cannot establish an ECL impact.

|OOT rule|Resolved mean LGD|Mean prediction|Bias (pp)|MAE|Common mean LGD|Common change (pp), 95% CI|
|---|---:|---:|---:|---:|---:|---|
|Archived|19.95%|38.32%|18.37|0.4207|24.77%|Reference|
|3m|21.03%|38.35%|17.32|0.4232|25.88%|+1.11 [0.81, 1.42]|
|6m|24.54%|38.47%|13.93|0.4310|29.06%|+4.29 [3.70, 4.89]|
|12m|32.33%|38.67%|6.34|0.4469|32.33%|+7.56 [6.78, 8.33]|

The [summary](../reports/e03c/probation_sensitivity_summary.csv) includes 4,427 common OOT entries with a fixed mean prediction of 38.67%. The archived-to-12m difference of 12.37 pp on changing samples includes 4.82 pp from restricting the archived sample and 7.56 pp from changing targets on common entries (rounding applies). Common-sample MAE rose from 0.4312 to 0.4469.

## 10. Limitations

Longer probation absorbs some redefaults into existing episodes and reduces available follow-up. Lower redefault shares cannot establish improved credit performance. The intersection selects entries that resolve even under strict rules. Frozen predictions reflect old episode semantics. Intervals condition on the observed history, fixed predictions and independent loans. The E03B fallback and late-cash-flow issues remain.

## 11. Conclusions

The intended three-month rule materially changes episode counts and LGD while leaving 2,043 repeated assignments. Probation alone cannot ensure unique cash-flow attribution. A separate experiment should hold strict three-month probation fixed and vary terminal ownership and missing-cost assumptions. No rule was promoted or integrated into ECL.

## 12. Reproducibility

Use Python 3.11, Poetry and the local files matching the [manifest](../reports/e03c/input.json). The [configuration](../research/configs/e03c.json) fixes horizons and dates. DuckDB uses one thread and a 512 MB limit. Python arrays use separate memory. No random sampling occurs. Runtime prints to stdout.

```bash
poetry install
poetry run python -m pytest -q
poetry run ruff check
poetry run python -m research.experiments.e03c
shasum -a 256 reports/e03c/* > /tmp/e03c-checks
poetry run python research/experiments/e03c.py
shasum -a 256 -c /tmp/e03c-checks
```
