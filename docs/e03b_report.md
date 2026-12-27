# E03B | Cure LGD Target Integrity and Cash-Flow Attribution

Retrospective audit of frozen lgd_v1_2 · 22 December 2026

## 1. Research question

Which positive cure targets use later terminal records, how often do defaults share those records, and how sensitive are apparent forecast errors to attribution rules?

## 2. Literature background

[Witzany, Rychnovský and Charamza](https://www.econstor.eu/bitstream/10419/83464/1/625128974.pdf) discuss incomplete workout information. [E03](e03_report.md) bounded missing outcomes while holding recorded targets fixed. Here the uncertainty concerns those recorded targets themselves. The [Silver dictionary](../config/schemas/silver/freddie_performance_silver.yaml) distinguishes actual loss for selected exit codes from modification costs.

## 3. Hypothesis

Removing terminal evidence after cure should reduce mean recorded LGD. Consolidating closely spaced redefaults may restore some of that loss. The first direction follows mechanically from replacing bounded positive outcomes with zero. Magnitude and attribution are the empirical questions.

## 4. Dataset and assumptions

Use 31,685 archived episodes across all splits for linkage through March 2026. The focal sample contains 7,552 resolved OOT episodes including 6,439 cures. Join monthly Silver performance by loan and vintage. Check terminal uniqueness, month, code, reported actual loss and cumulative modification costs against the archive. A terminal key is the loan and reporting month. A shared key is evidence of reuse. Economic ownership requires further records.

## 5. Experimental design

The [default event SQL](../src/ifrs9/targets/factory.py#L288) starts a streak group on a default or calendar break. Its row number includes the default even though the CASE returns zero on that row. With [probation set to three](../config/default_definition.yaml), two subsequent non-default rows can therefore satisfy the threshold. The first later qualifying month becomes cure_date. A default after that cure can start another episode. Across all 6,439 OOT cures Silver shows two months classified as non-default in the three-month window ending at cure, using the archived delinquency and credit-event rules. This finding warrants a separate replay of episode construction. This audit preserves the dates.

The [LGD join](../src/ifrs9/lgd/framework.py#L292) takes the first nonempty zero-balance code from default through month 60 without stopping at cure or the next default. An earlier or simultaneous cure wins resolution status, while terminal fields remain on the episode. Compare terminal and effective months with cure and the next default across split boundaries. Give shared redefault evidence priority over timing and reported amounts. Inspect monthly expense, delinquent interest and modification fields from default through cure inclusive.

## 6. Baseline methodology

[Cash-flow construction](../src/ifrs9/lgd/framework.py#L414) adds discounted signed recoveries and model costs to removal balance or default exposure, divides by that basis and clips to [0,1]. Discount time ends at resolution even if terminal data arrive later. A cure falls back to zero if the absolute sum of sale, insurance, expense, delinquent interest, cramdown and cumulative modification inputs is zero after filling missing values and actual loss is missing. We reproduced the fallback flags. A nonzero modification amount alone can disable fallback while missing proceeds contribute zero, leaving a target near one.

## 7. Counterfactual methodology

- **Archived** retains the stored target.
- **Truncated** removes strictly later terminal inputs for cures. Under the archived terminal-only rule this activates zero fallback. Same-month records stay. This isolates the attribution change without adding monthly costs.
- **Consolidated** links consecutive same-loan defaults one to twelve calendar months after cure, inclusive, transitively. Use the first forecast once. For merged chains multiply the final truncated target by its exposure basis, discount back from last default to first at the first monthly coupon proxy, divide by first default EAD and clip to [0,1]. Singletons retain their truncated target. This endpoint proxy avoids summing repeated terminal amounts. It omits intermediate costs and uses already bounded severity.

Start chains across all splits. Require a resolved OOT first episode, an observed final target and twelve months of calendar follow-up after a final cure. Of 5,543 candidate anchors, 3,856 qualify, including 468 merged chains and 35 ending outside OOT. Compare all definitions on those same anchors. Separately compare archived and truncated on every resolved OOT episode.

## 8. Evaluation metrics

Report calendar-month lags, episode and distinct loan counts, frozen mean prediction, mean LGD, MAE and mean prediction minus target. For each paired change, centre row differences, sum within loan and divide by sample size. With G loans and resulting scores S, the 95% interval is the mean change ± 1.96 √[G/(G−1) Σ S²], following [clustered inference](https://doi.org/10.3368/jhr.50.2.317). These intervals condition on target conventions. Repeated amounts count earlier assignments once per extra use and retain the latest episode for bookkeeping.

## 9. Results

![Lag distribution and matched-chain LGD](../reports/e03b/cure_lgd_integrity.svg)

### Terminal attribution

Of 634 positive cures, 24 had simultaneous terminals. The remaining 610 episodes on 490 loans had lags of 1–46 months, median 14, mean 15.66 and 90th percentile 30. All 610 effective months fell after cure. None preceded its reporting month. These dates offer no evidence of a delayed pre-cure exit. Accounting revisions remain unobservable.

|Exclusive evidence among later positive cures|Episodes|Interpretation|
|---|---:|---|
|Subsequent default shares terminal|277|205 terminal events, 56 episode rows with positive reported loss|
|No intervening default, modification costs and missing actual loss|331|Mean archived target 99.96%. Economic loss unverified.|
|No intervening default, positive reported loss|2|Whole-loan sales one month later. Attribution to the earlier default remains uncertain.|

Of the 610, 428 were prepaid or matured and 118 were reperforming securitization exits. All 546 carried modification costs and lacked reported actual loss. See [reconciliation](../reports/e03b/post_cure_reconciliation.csv).

Across all splits, 14,023 terminal assignments map to 11,675 keys, leaving 2,348 extra uses. OOT alone has 413 extra uses. Allowing later splits, 468 OOT assignments recur on later episodes. These earlier rows contain $1,189,829 of repeated positive reported loss and $9,958,409 of absolute net signed recoveries. These amounts measure potential duplication of source fields. They cannot be interpreted as overstated ECL or summed together. See [duplication diagnostics](../reports/e03b/redefault_duplication_diagnostics.csv).

### Zero targets

Of 5,805 zero cures, one had a reported gain and a clipped zero target. None had an explicit zero actual loss. The 5,804 fallbacks include 5,208 without a terminal and 596 with zero or partially missing terminal inputs. All lack reported actual loss. Monthly records show nonzero current-period modification costs for 2,929 and cumulative cost signals for 2,958. These sets overlap. Cumulative balances may predate default. Neither signal identifies net incremental loss.

No fallback episode had a populated miscellaneous expense or delinquent accrued interest field during default through cure. Administrative fees and missed coupon value cannot be recovered from these missing fields. The fallback contains no contractual-versus-paid cash-flow calculation. No zero target can be certified as a true zero economic loss from this evidence.

### Target sensitivity

|Population|Target|Mean LGD|MAE|Bias (pp)|
|---|---|---:|---:|---:|
|7,552 episodes|Archived|19.95%|0.42074|18.37|
|7,552 episodes|Truncated|12.51%|0.40439|25.82|
|3,856 chains|Archived|26.36%|0.43418|12.36|
|3,856 chains|Truncated|18.48%|0.41770|20.24|
|3,856 chains|Consolidated|21.76%|0.42210|16.96|

Truncation changed 610 full-sample targets and reduced mean LGD by 7.45 pp (95% change interval −8.16 to −6.73). On matched chains consolidation reduced mean LGD by 4.60 pp versus archived (−5.49 to −3.70). MAE declined by 0.01208 while bias increased. The [paired table](../reports/e03b/target_sensitivity_comparison.csv) includes all changes and intervals.

## 10. Limitations

The retrospective extract lacks revision histories, complete payment ledgers and authoritative episode allocations. Later defaults may reflect the cure-counting issue. Calendar eligibility cannot guarantee continuous servicing. Chain selection changes portfolio composition. The strict proxy assumes missing terminal inputs trigger zero loss. Changing the target changes the measured error even with identical predictions.

## 11. Conclusions

Recorded cure LGD depends materially on terminal reuse, modification fields and missing-data rules. Preserve the demonstration-only decision. Replay cure probation with explicit consecutive non-default counts and reconcile cash-flow dates before considering recalibration. No model or ECL change follows.

## 12. Reproducibility

Use Python 3.11, Poetry, the [configuration](../research/configs/e03b.json) and local Parquet files matching the [manifest](../reports/e03b/input.json). The deterministic audit uses one DuckDB thread, a 512 MB DuckDB limit and no sampling. Elapsed time goes to stdout.

```bash
poetry install
poetry run python -m pytest -q
poetry run ruff check
poetry run python -m research.experiments.e03b
shasum -a 256 reports/e03b/* > /tmp/e03b-hashes
poetry run python research/experiments/e03b.py
shasum -a 256 -c /tmp/e03b-hashes
```
