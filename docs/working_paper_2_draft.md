# Outcome Measurement in Mortgage Workouts and Competing Exits: Evidence on Censoring, Cure Probation, and Partial Identification

**Mario Andres Rubiano Rojas**

Independent reproducible research portfolio, Brisbane, Australia · December 2026

## Abstract

A recorded cure can close a default episode without establishing the amount recovered. We trace how that distinction affects mortgage loss measurement in Freddie Mac servicing histories. Of 5,805 archived cures with a zero target, 5,804 used a fallback. Correcting the probation clock still left 2,043 repeated terminal assignments. After assigning each terminal once, only 80 of 2,343 mature resolved out-of-time episodes met a strict recovery evidence rule. Under bounded severity the mean can range from 0.78% to 97.37%. Both the sign of a consolidation effect and the ranking of severity models depend on which observations enter the comparison. A separate competing-exit analysis underestimates cumulative default for the 2022 cohort. We propose a validation sequence that establishes the event, the owner of each payment and the support for its amount before interpreting forecast accuracy.

Keywords: mortgage workouts, cure probation, competing risks, partial identification, loss given default

## 1. Introduction and research question

When a mortgage returns to current status, the servicing record answers a question about payment behaviour. It may leave another question open. How much did the lender recover after expenses, and when? Treating both questions as settled at cure can make a forecast look too high even when the direction of its economic error is unknown.

We ask whether conclusions about loss given default (LGD) survive changes in outcome construction. We first hold forecasts fixed while changing resolution eligibility, cure timing and terminal ownership. We then examine model rankings and bound missing amounts. A separate probability of default (PD) study tests the related problem of borrowers leaving the risk set before default.

The common principle is to state who remains observable at each horizon. A resolved-only comparison estimates performance among recorded exits. Its relevance to the original population depends on what happened to every omitted case.

## 2. Theoretical framework and literature justification

Chiang and Tsai (2026) study mortgage recovery rates and lags jointly. Timing matters even for identical nominal proceeds because their present values differ. If slower workouts tend to be more costly, conditioning on completion by the extraction date can select low losses. A survival adjustment can recover event weights under conditional independent censoring. It cannot supply missing settlement amounts for loans already classified as cured.

Let K denote episodes with supported bounded losses, N the eligible count and M the number without supported losses. The Manski-style argument assigns each unknown value either endpoint of the unit interval. With no further restrictions the identified set for the mean is

L = sum of supported losses / N, U = L + M/N. Predicted mean p > 0 gives O/E in [L/p, U/p].

This interval measures ambiguity about missing outcomes. Sampling more observations under the same reporting mechanism need not narrow it. Its interpretation depends on the bounded target and the evidence rule.

Saavedra et al. (2024) motivate competing risks for lifetime credit loss. With monthly default and repayment hazards d and r among surviving loans, the cumulative incidence of default is

F(t) = sum over months j through t of d(j) times the product of [1 − d(k) − r(k)] over preceding months k.

Removing repayment from the product estimates net risk under a different survival process. Compounding a single annual probability also discards duration dependence. Neither operation guarantees a well-calibrated forecast.

IFRS 9 and AASB 9 require a forward-looking, probability-weighted assessment of discounted expected cash shortfalls (Australian Accounting Standards Board, 2025; International Accounting Standards Board, 2014). Twelve-month expected credit loss (ECL) includes lifetime shortfalls associated with defaults possible in the coming year. The Basel internal ratings-based (IRB) capital framework under APS 113 has a separate prudential purpose, including long-run PD and downturn LGD considerations (Australian Prudential Regulation Authority, 2026). A diagnostic probation period establishes no regulatory equivalence.

## 3. Data, episode reconstruction and reproducibility

The workout replay spans 1,799,330 monthly observations on 24,171 Freddie Mac loans that triggered default through March 2026. A loan enters default after at least three months of delinquency, an RA status or a zero-balance code of 02, 03 or 09. Out-of-time (OOT) entries run from January 2022 through March 2025. Later records can resolve earlier episodes. The experiments are retrospective.

A default opens a workout and resets the clean-month count. Further default months keep it open. A missing month breaks a clean streak. The strict rule requires three subsequent observed non-default months. After cure, a fresh default creates another entry. The original search takes the first terminal within 60 months of each entry, with cure winning ties. This permits a single terminal to appear in multiple workouts.

The audit first reproduces the archived episode keys, resolution dates and bounded targets. It then changes one convention at a time. E03D assigns a shared terminal to the latest eligible entry before partitioning the sample. E16 checks each dated service record against the interval between successive entries. Changing the attribution rule does not establish legal ownership of a payment.

Recorded severity uses positive removal balance when available and otherwise entry exposure. Signed recoveries and expenses are discounted at the monthly coupon, added to the balance and scaled by it. The result is clipped to the unit interval. For a cure the inherited discount clock stops at cure, including when a terminal appears later. Reported loss serves as evidence without being added again.

We match frozen lgd_v1_2 forecasts by loan and entry. Observed over expected (O/E) divides mean outcome by mean prediction on identical entries. Mean absolute error (MAE) and root mean squared error (RMSE) weight episodes equally. For paired contrasts, summing influences within loans before estimating variance allows repeated workouts to covary (Cameron & Miller, 2015). Intervals are conditional on the historical cohorts.

The lifetime PD sample begins instead with active loans at first report. It cannot be pooled with the workout population, which conditions on default. Each result below identifies its experiment and denominator. The appendix links the aggregate evidence through file hashes.

## 4. Empirical results

## 4.1. Maturity changes the evaluation population

In E03 the mature subset has a higher observed loss and a smaller aggregate calibration gap. Yet individual absolute errors increase. These findings are compatible because the mean gap allows positive and negative errors to offset one another.

**Table 1. E03. Archived OOT results by potential follow-up**

|Months|Resolved / eligible|Predicted|Recorded|O/E|MAE|
|---|---:|---:|---:|---:|---:|
|≥12|7,552 / 7,951|38.32%|19.95%|0.521|0.421|
|≥24|4,660 / 4,741|38.20%|22.50%|0.589|0.424|
|≥36|2,426 / 2,441|38.12%|25.10%|0.658|0.431|
|<36|5,126 / 5,510|38.42%|17.52%|0.456|0.416|

![Resolution shares and severity by cohort in E03.](../reports/e03/lgd_maturity_and_bias.svg)

*Figure 1. Resolution shares and severity by cohort in E03.*

Relative to all eligible OOT resolutions, restricting to mature cohorts raises MAE by 0.0103 (95% CI [0.0068, 0.0137]). Cure severity contributes 19.16 percentage points to the total 18.37-point forecast excess. Other components partly offset it.

If only unresolved episodes have unknown losses, mean LGD over all OOT entries lies between 18.95% and 23.97%. This narrow interval assumes the recorded amounts on resolved cases are valid. The next test examines that assumption directly.

## 4.2. A recorded zero can be a missing amount

E03B traces 634 positive-loss cures. Terminal records coincide with cure for 24 and occur later for 610, with a median lag of 14 months. Subsequent dates alone cannot identify a delayed accounting adjustment or a new economic loss.

Among 5,805 zero-target cures, one reported a gain clipped to zero. The other 5,804 used the fallback. None reported explicit zero actual loss. Current-period modification costs were nonzero for 2,929 fallback cases. Such charges warrant reconciliation without establishing net loss.

**Table 2. E03B. Target sensitivity by comparison unit**

|Unit|Target|Recorded LGD|MAE|Bias (pp)|
|---|---:|---:|---:|---:|
|7,552 episodes|Archived|19.95%|0.42074|18.37|
|7,552 episodes|Cut at cure|12.51%|0.40439|25.82|
|3,856 chains|Archived|26.36%|0.43418|12.36|
|3,856 chains|Cut at cure|18.48%|0.41770|20.24|
|3,856 chains|Consolidated|21.76%|0.42210|16.96|

![Post-cure timing and alternative target definitions in E03B.](../reports/e03b/cure_lgd_integrity.svg)

*Figure 2. Post-cure timing and alternative target definitions in E03B.*

Bias denotes prediction minus recorded loss in percentage points (pp). Cutting the record at cure reduces MAE while widening the aggregate gap. The matched chains in this exercise use the archived episode clock. They differ from the strict-clock comparison in Section 4.4.

## 4.3. The probation clock changes the event

The archived off-by-one error counted the default row toward a three-row threshold on contiguous histories. Two subsequent clean months could therefore close the workout. E03C excludes the default month from the clean streak. A return to default before the third clean month now continues the existing episode.

**Table 3. E03C. All splits and observed OOT redefault among cures**

|Probation|Entries|Resolved|All repeats|OOT redefault|
|---|---:|---:|---:|---:|
|Archived|31,685|29,313|2,348|33.69%|
|Strict 3 months|30,897|28,259|2,043|32.10%|
|Strict 6 months|28,507|25,257|1,203|24.03%|
|Strict 12 months|26,566|22,424|579|13.37%|

![Probation length, recurrence and terminal reuse in E03C.](../reports/e03c/probation_robustness.svg)

*Figure 3. Probation length, recurrence and terminal reuse in E03C.*

Longer probation mechanically absorbs short relapses. The observed decline in redefault cannot be interpreted as better borrower behaviour. A longer clock also leaves more cases unresolved at cutoff.

On 4,427 common OOT entries, recorded LGD rises from 24.77% under the archive to 32.33% under twelve clean months. The forecast stays at 38.67%. Even a fixed evaluation sample therefore retains substantial target sensitivity.

## 4.4. Terminal ownership reverses the consolidation contrast

E03D changes attribution after imposing strict three-month probation. Eligible means use the entries each rule retains. The matched contrast compares each rule with duplicated attribution on the same 6,464 entries.

**Table 4. E03D. Eligible outcomes and matched LGD change**

|Rule|Eligible|LGD|MAE|Matched change (pp), 95% CI|
|---|---:|---:|---:|---:|
|Duplicated|7,233|21.03%|0.423|Reference|
|Latest only|7,233|18.17%|0.417|−1.34 [−1.62, −1.07]|
|Cut at cure|7,233|13.83%|0.407|−4.06 [−4.55, −3.58]|
|First consolidated|6,464|16.28%|0.413|+1.94 [1.61, 2.28]|

![Eligible and common-entry outcomes in E03D.](../reports/e03d/attribution_robustness.svg)

*Figure 4. Eligible and common-entry outcomes in E03D.*

Consolidation appears to lower mean severity from 21.03% to 16.28%. Removing entries absent under consolidation first lowers the duplicated baseline to 14.34%. Against that baseline consolidation raises severity. The population change dominates the within-entry effect.

Latest ownership avoids counting the same terminal twice while retaining separate cured episodes. That feature makes it useful for an audit. Whether earlier cures incurred costs remains an empirical question.

## 4.5. Borrowers can exit before default

E05 selects a deterministic 8% loan sample. Training uses 23,462 loans mature by December 2020. The 2021 and 2022 cohorts contain 4,043 and 3,972 entrants. A reporting gap stops follow-up. Code 01 combines prepayment with maturity. Other non-default terminal exits censor observation.

The naive forecast compounds the training default fraction. Binary logistic hazards censor paid loans. Multinomial hazards allow competing paid exits. Inverse censor-survival weights recover observed incidence under the censoring assumptions. Paid exits fix subsequent default at zero.

**Table 5. E05. Pooled cumulative default and competing-model Brier score**

|Month|Observed|Naive|Net hazard|Competing|Brier|
|---|---:|---:|---:|---:|---:|
|12|0.525%|0.226%|0.233%|0.222%|0.005219|
|24|1.289%|0.451%|0.635%|0.585%|0.012653|
|36|2.165%|0.676%|1.417%|1.207%|0.020926|

![Cumulative incidence by horizon in E05.](../reports/e05/survival_curves.svg)

*Figure 5. Cumulative incidence by horizon in E05.*

At month 36 the competing model predicts 1.02% against 1.09% observed in 2021 and 1.39% against 3.26% in 2022. Predicted paid exits in 2022 reach 25.34% against 14.00% observed. Excess predicted exits deplete the risk set, although this comparison cannot separate that mechanism from default hazard error.

## 4.6. Model rankings depend on the evaluated labels

E13 reconstructs 19,787 historical workouts before January 2022. Within entry balance bands, the survival estimator weights each resolved severity by preceding survival divided by the risk set, then normalises by event mass through month 36. The two-part specification separates other exits and combines cure and liquidation severities. It excludes fallback cures from cure severity but retains them for incidence.

**Table 6. E13. MAE through month 36 by evaluation sample**

|Cohort|Fallback|Resolved|Archived|Survival|Two-part|
|---|---:|---:|---:|---:|---:|
|Mature|Included|2,331|0.424|0.365|0.711|
|Mature|Excluded|551|0.565|0.652|0.205|
|Immature|Included|4,890|0.414|0.347|0.744|
|Immature|Excluded|947|0.544|0.626|0.224|

![E13 recorded targets and forecasts including fallback zeros.](../reports/e13/e13_survival_lgd.svg)

*Figure 6. E13 recorded targets and forecasts including fallback zeros.*

On mature recorded outcomes, survival minus archived MAE is −0.0581 (95% CI [−0.0619, −0.0543]). Removing 1,780 fallback cures reverses that ordering and places the two-part model first. The exclusion selects a different mix of exits. Unflagged training cure means exceed 99% in both bands, a warning against extrapolating the selected model to all cures.

## 4.7. Identification after enforcing unique ownership

E16 retains 11,667 terminal assignments without a duplicate. It separately counts 22 loss records beyond month 60, all outside OOT. Evidence requires reported actual loss and numeric sale, mortgage insurance and other recovery amounts. A zero recovery differs from zero loss. An absent cost still follows the archived cost convention.

**Table 7. E16. Resolved entries and unrestricted missing-outcome bounds**

|OOT group|Supported / total|Recorded|LGD bounds|O/E bounds|
|---|---:|---:|---:|---:|
|All|248 / 7,233|18.17%|0.78–97.36%|0.020–2.538|
|Mature|80 / 2,343|21.22%|0.78–97.37%|0.021–2.553|
|Immature|168 / 4,890|16.71%|0.79–97.35%|0.020–2.532|

![E16 identification limits and truncated recorded outcomes.](../reports/e16/e16_lgd_identification.svg)

*Figure 7. E16 identification limits and truncated recorded outcomes.*

Mature coverage is 3.41%. The supported mean of 22.93% is identified under the recorded convention for those 80 episodes. For the entire mature resolved sample, both overprediction and underprediction remain compatible with the evidence.

The mature denominator includes 12 resolutions after month 36 excluded from E13. Another 16 episodes remained open. Requiring 36 surviving monthly observations would remove early exits and change the question again.

## 4.8. Artificial truncation on fixed mature entries

E16 masks reports after each landmark, recalculates cure and severity and compares against full histories on 2,343 resolved entries across 2,205 loans. The recorded scenario assigns zero to cases still open at the landmark. Only 26 supported outcomes were visible at month 12 and 56 at month 24.

**Table 8. E16. Landmark minus full outcome with loan-clustered 95% intervals**

|Measure|12 months|24 months|
|---|---:|---:|
|Mean LGD (pp)|−8.94 [−10.07, −7.81]|−4.31 [−5.12, −3.50]|
|O/E|−0.234 [−0.264, −0.205]|−0.113 [−0.134, −0.092]|
|MAE (pp)|−1.56 [−1.85, −1.28]|−0.76 [−0.97, −0.55]|
|RMSE (pp)|−2.03 [−2.34, −1.72]|−0.99 [−1.21, −0.76]|

At month 24, assigning zero to all unsupported outcomes at both dates instead yields an MAE change of +0.17 points [0.09, 0.26]. Assigning one yields +0.42 points [0.25, 0.60]. These are sensitivity scenarios. They do not bound nonlinear errors. A narrow sampling interval around the recorded contrast cannot resolve the change in sign.

## 5. Discussion and model governance

E03 and E16 illustrate how a convincing calibration diagnosis can rest on a fragile assumption. E03 varies missing resolutions alone. E16 also challenges amounts on closed cases and changes the episode clock and attribution. The wider set cannot be attributed solely to censoring.

A validation team should retain separate fields for status, terminal owner, presence of each recovery component and the distinction between a reported and substituted zero. Reconcile signed amounts against dated settlements before setting tolerances for calibration. For PD, check both exit curves by cohort before extending the forecast horizon.

E08 remains BLOCKED. None of these comparisons justifies changing production targets, replacing the archived forecasts or transferring an estimated severity difference into ECL.

## 6. Limitations

Servicing months proxy availability. A terminal report may incorporate later revisions and aggregate receipts received at different dates. Without a transaction ledger, the audit cannot recover true payment dates or determine incremental costs after cure. Attribution to the latest episode is a reproducible convention that can still misallocate an earlier expense.

The unit interval applies to clipped severity. Uncapped economic losses could fall outside it. The support screen may exclude valid administrative closures and still miss expenses on supported cases. Missingness may depend on the resolution path, so observed-only averages cannot be transported without assumptions.

The lifetime analysis spans two evaluated cohorts and ends at month 36. A pooled score can hide concentrated underprediction in a later cohort. Dependence within macroeconomic periods remains outside loan-level intervals. US servicing evidence provides no estimate of Australian portfolio performance.

## 7. Conclusions and future research

The practical result is a change in the order of validation. First establish which event closed the workout. Next trace amounts to that event. Only then assess whether the forecast missed its target. Here, resolving duplicates was feasible, but only a small share of mature entries had the evidence needed for a supported target.

A useful next study would reconcile a stratified sample of cures and liquidations to settlement records, retaining the sampling probabilities. Separate adjudicated zeros from incomplete reports and compare the resulting bounds with the unrestricted interval. Repeating the truncation exercise on that sample would isolate the effect of late information more convincingly.

For lifetime PD, hold one hazard fixed while recalibrating the other on earlier cohorts. Evaluate both predicted exit shares on newly observed cohorts. That design could distinguish a depleted risk set from a default intensity error without assuming that the two mechanisms transfer together.

## References

Australian Accounting Standards Board. (2025). *AASB 9 financial instruments*. https://standards.aasb.gov.au/aasb-9-feb-2025

Australian Prudential Regulation Authority. (2026). *APS 113 capital adequacy: Internal ratings-based approach to credit risk*. https://www.apra.gov.au/standards/aps-113

Cameron, A. C., & Miller, D. L. (2015). A practitioner’s guide to cluster-robust inference. *Journal of Human Resources, 50*(2), 317–372. https://doi.org/10.3368/jhr.50.2.317

Chiang, S. L., & Tsai, M. S. (2026). Analyzing foreclosure recovery rates and lags in defaulted mortgages: Insights from the threshold model. *The Quarterly Review of Economics and Finance, 106*, Article 102117. https://doi.org/10.1016/j.qref.2026.102117

International Accounting Standards Board. (2014). *IFRS 9 financial instruments*. https://www.ifrs.org/issued-standards/list-of-standards/ifrs-9-financial-instruments/

Saavedra, C. A. P. B., Fachini-Gomes, J. B., de Castro Gomes, E. M., & Kimura, H. (2024). Probability of default for lifetime credit loss for IFRS 9 using machine learning competing risks survival analysis models. *Expert Systems with Applications, 249*, Article 123607. https://doi.org/10.1016/j.eswa.2024.123607

## Appendix. Reproducibility

From the repository root, verify sources.sha256 before building. It covers the Markdown, LaTeX, bibliography, converted figures, research review, cited experiment reports, aggregate tables, original graphics and input manifests. The compiled paper is a build product. Run the following in a disposable copy to isolate auxiliary files.

~~~sh
shasum -a 256 -c papers/wp2/sources.sha256
cd papers/wp2
pdflatex -halt-on-error working_paper_2.tex
bibtex working_paper_2
pdflatex -halt-on-error working_paper_2.tex
pdflatex -halt-on-error working_paper_2.tex
~~~
