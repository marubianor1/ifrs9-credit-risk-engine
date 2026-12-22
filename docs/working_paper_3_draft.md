# Forecast Robustness and Human Oversight in Credit Risk Decisions: Extrapolation Risk, Threshold Sensitivity, and Reporting Safeguards

**Mario Andres Rubiano Rojas**

Independent reproducible research portfolio, Brisbane, Australia · December 2026

## Abstract

A December 2020 mortgage default forecast reached 99.9924% against 0.7646% observed. We examine how that failure arose and which controls could have detected or contained it. In a retrospective study of 25 quarterly origins, refitting the factor regression cancels the effect of changing asset correlation. A rule that limits extrapolation restores forecast error to roughly the historical benchmark but produces identical forecasts across December stress scenarios. Separate loan-level tests show that exposure accuracy depends on horizon and that several changes to staging thresholds leave assignments unchanged. Referring 5% of scored snapshots concentrates 42.57% of squared error. A reporting control returns all eight invalid test narratives, whereas an offline template rule withholds them. The results distinguish three decisions requiring separate evidence. Can a forecast be trusted, which cases deserve review, and what claims may be released?

Keywords: credit risk, macroeconomic extrapolation, stress sensitivity, staging, selective prediction, numerical verification

## 1. Introduction and research question

A forecast can pass a scenario-ordering test while predicting near-certain default for an ordinary fraction of observed defaults. A review queue can concentrate mistakes without demonstrating that anyone corrected them. A reporting tool can issue a warning and still deliver the erroneous sentence. These failures occur at different points in the same decision process.

We ask how a lender could distinguish unreliable extrapolation from legitimate stress sensitivity, and how far historical data can validate the controls that follow a score. We retain the extreme forecast in all primary comparisons. Its removal would discard precisely the event a risk control is expected to handle.

The evidence combines quarterly macroeconomic forecasts with separate studies of exposure, staging, referral and numerical release. We trace the same question through each study. What could the decision maker observe at the time, and which additional information would be needed to judge the decision?

## 2. Theoretical framework and literature justification

Breed et al. (2023) examine the incorporation of macroeconomic information into expected credit loss (ECL). The central statistical difficulty is that a forecast is often needed where the historical response is least well estimated. A monotone model can preserve the economic direction of an input and still imply an implausible magnitude. Penalising a coefficient controls its size without necessarily controlling the product of that coefficient and a new input.

For the E06 factor model, let p be the mean mature default rate, y an observed quarterly rate and Φ the standard normal distribution function. At asset correlation ρ, the inferred systematic factor and forecast probability of default (PD) satisfy

Z = [Φ⁻¹(p) − √(1−ρ) Φ⁻¹(y)] / √ρ. Forecast PD = Φ([Φ⁻¹(p) − √ρ z] / √(1−ρ)).

For two admissible correlations the second response is an affine transformation of the first with positive slope. An unrestricted intercept absorbs the shift and multiplying all slopes by a positive constant preserves their nonnegativity. The least-squares objective scales by the square of that constant. With identical rows, features, anchor and corresponding fitted solution, inversion cancels the transformation. A fixed cap on the fitted factor breaks this equivalence. This argument concerns this specification alone.

Botha et al. (2026) examine alternative definitions of significant increases in credit risk (SICR). A threshold crossing is only one input to a staging rule. Reference availability, competing triggers and persistence determine whether it changes the decision. Similarly, exposure at default (EAD) depends on how much amortisation occurs before default. Evaluation at a known horizon cannot establish whether a lender can choose the appropriate horizon in advance.

Selective classification separates performance on accepted cases from the fraction deferred (Geifman & El-Yaniv, 2017). We extend that distinction to the share of loss routed to a reviewer. Interpretability research on large language models in credit risk motivates a separate communication audit (Golec & Alabduljalil, 2026). Even a transparent forecast requires a check that a reported number refers to the correct metric, sign and unit.

## 3. Data, forecast origins and reproducibility

E06, E14 and E15 aggregate the frozen Freddie Mac behavioural default indicator by quarterly snapshot. Expanding forecasts cover March 2019 through March 2025. Each training label must mature twelve months after observation and by the forecast date. This leaves 25 to 49 quarterly rates per fit. The last forecast matures in March 2026. Consecutive annual outcomes overlap.

For each historical row the latest eligible FRED quarter must end at least 90 days before observation. The extract contains unemployment, house prices, real GDP and mortgage rates. E06 uses unemployment and mortgage levels and changes alongside annual house price and GDP growth. E15 uses the changes and growth rates, standardises inside the training sample and orients each predictor toward risk. The dynamic version adds the most recent mature logit PD, leaving 21 to 45 training observations.

Each origin receives equal weight. Root mean squared error (RMSE) penalises large misses, while mean absolute error (MAE) measures typical absolute size in basis points (bp). Direction compares changes against the last observable mature rate. Weak ordering allows equality between upside, base and downside. Strict ordering requires a response on both sides. Scenario shocks are one-step input changes with parameters held fixed.

E07 evaluates 134,389 observable exposure rows on 6,784 loans between January 2022 and March 2025. A separate deterministic 20% loan sample yields 682,597 quarterly staging snapshots. The replay preserves non-PD triggers and checks baseline agreement before varying thresholds.

E09 uses a deterministic 3% loan sample with a twelve-month purge at the March 2022 origin. Training uses 191,062 mature rows. The evaluation contains 101,435 snapshots and 685 positives. Both models receive the same synthetic perturbations. The reporting exercise uses controlled text and mocked provider calls.

These samples answer different questions. A quarter, a loan snapshot and a narrative are separate units. The analysis does not pool them into a composite score. All tables reproduce aggregate results at the precision reported by the named experiment.

## 4. Empirical results

## 4.1. Scenario ordering misses the largest error

E06 compares the expanding historical mean, a Vasicek factor forecast and a ridge satellite on logit default rates. The factor regression imposes nonnegative slopes on economic-strength variables. The satellite retains the original predictor signs. Both use lagged economic information.

**Table 1. E06. Forecast accuracy and average scenario changes in bp**

|Method|RMSE|MAE|Direction|Upside|Downside|Ordered|
|---|---:|---:|---:|---:|---:|---:|
|Historical mean|134.62|71.94|64%|0|0|25/25|
|Vasicek|1,989.12|466.80|52%|−7.75|+271.87|25/25|
|Satellite|135.76|79.51|56%|−1.57|+7.95|8/25|

![E06 rolling forecasts against recorded annual default rates.](../reports/e06/macro_forecast_comparison.svg)

*Figure 1. E06 rolling forecasts against recorded annual default rates.*

In December 2020 Vasicek forecasts 99.9924% against 0.7646% observed. The date accounts for 99.54% of its total squared error. Yet all origins satisfy weak scenario ordering. The historical mean also passes by predicting the same rate under every scenario.

For March 2022 through March 2025 alone, Vasicek MAE is 10.62 bp against 14.20 bp for the historical mean. Choosing this period after inspecting the outcomes would reverse the assessment while leaving the reason for the extreme forecast unexplained.

## 4.2. Refitting correlation leaves raw forecasts invariant

E14 traces the December forecast to an anchor of 0.6117% based on 32 mature quarters. The unemployment change alone contributes −24.157 factor units. The fitted factor reaches −24.526 against a training range of [−3.168, 1.375]. This is a forecast far outside the variation on which the regression was estimated.

**Table 2. E14. December forecasts and pooled error after factor clipping**

|Correlation rule|December ρ|Raw factor|Raw PD|PD at ±2|RMSE at ±2 (bp)|
|---|---:|---:|---:|---:|---:|
|Grid|6.333%|−24.526|99.9924%|1.929%|136.41|
|Fixed|15.000%|−15.488|99.9924%|3.024%|141.94|
|Moments|6.314%|−24.565|99.9924%|1.926%|136.40|
|Regularised|10.657%|−18.645|99.9924%|2.501%|138.91|

![E14 sensitivity to correlation and limits on the systematic factor.](../reports/e14/e14_vasicek_diagnostic.svg)

*Figure 2. E14 sensitivity to correlation and limits on the systematic factor.*

Holding the original factor fixed and changing correlation to 15% adds 0.757 bp to December PD. Refitting cancels that change. Raw forecasts coincide across all 25 origins as predicted in Section 2. The fixed 15% value is an illustrative research benchmark.

Clipping the grid factor at ±2 changes three forecasts. The resulting 136.41 bp RMSE remains above the historical mean. A control that contains an extreme forecast has not thereby established a superior central estimate.

## 4.3. Predictor support and the cost of damping

E15 fits nonnegative ridge slopes to risk-oriented predictors with a penalty of 0.5 and an unpenalised intercept. The dynamic model adds persistence. For each predictor the support check divides the distance outside its training range by its training standard deviation. Let D be the maximum excess, zero inside every range. Outside support, scenario inputs are clipped and the index receives weight 1/(1+D). The remaining weight goes to the historical mean.

**Table 3. E15. Errors in bp, direction and strictly ordered origins**

|Method|RMSE|MAE|Direction|Strict|Downside (bp)|
|---|---:|---:|---:|---:|---:|
|Historical mean|134.62|71.94|64%|0/25|0.00|
|Original Vasicek|1,989.12|466.80|52%|25/25|271.87|
|Vasicek ±2|136.41|73.91|56%|22/25|30.66|
|Ridge index|1,984.96|466.56|40%|25/25|106.58|
|Dynamic|1,984.26|467.94|64%|25/25|252.91|
|Support fallback|134.61|70.75|52%|23/25|24.71|

![E15 forecast error before and after the beginning of 2022.](../reports/e15/e15_macro_index_diagnostic.svg)

*Figure 3. E15 forecast error before and after the beginning of 2022.*

The audit flags 16 origins. In December 2020 unemployment rises 9.167 percentage points against a training maximum of 0.067. The excess is 71.48 training standard deviations. Only 1.38% weight remains on the index. The blended PD is 0.6112%, and all scenarios coincide.

March 2020 exposes the opposite failure. Inputs lie inside the ranges but the fallback forecasts 0.3362% against 4.2066% observed. It accounts for 33.07% of fallback squared error. Univariate range checks miss shocks absent from the predictors.

## 4.4. Horizon and threshold sensitivity

E07 compares current unpaid balance, contractual amortisation at the realised horizon and an empirical balance ratio. Contractual amortisation has the lowest MAE in 15 of 25 horizon and loan-to-value cells. Current balance wins all ten cells through six months. At zero to three months the respective current and contractual errors are 126 and 786 dollars. At 25 to 60 months they are 14,688 and 2,129 dollars.

**Table 4. E07. Exposure errors in US dollars per observation**

|Method|MAE|RMSE|Signed bias|
|---|---:|---:|---:|
|Current balance|6,237|11,319|+6,180|
|Contractual|1,572|5,617|−841|
|Empirical|8,062|12,280|+4,812|

![E07 exposure errors and simulated changes to Stage 2 allocation.](../reports/e07/ead_sicr_robustness.svg)

*Figure 4. E07 exposure errors and simulated changes to Stage 2 allocation.*

**Table 5. E07. Stage 2 share and entry from Stage 1**

|PD trigger|Stage 2 share|Entry rate|Additional rows|
|---|---:|---:|---:|
|2× reference|8.055%|0.693%|0|
|1.01× reference|8.768%|0.835%|4,872|
|49 bp|8.061%|0.694%|46|
|50 or 51 bp separately|8.060%|0.694%|36|
|100 bp|8.055%|0.693%|0|

None of the tested ratios from 1.5× through 3× changes sampled assignments. Raising the absolute threshold from 49 to 50 bp removes ten flags. Rating deterioration, delinquency, persistence through two clean monthly reports and Stage 3 precedence remain fixed. The flat region describes the implemented decision rule conditional on reference availability.

## 4.5. Perturbations and referral capacity

E09 masks cells, perturbs continuous predictors with Gaussian noise measured in training standard deviations and separately increases the sampling weight of high loan-to-value rows. The area under the receiver operating characteristic curve (AUROC) measures discrimination. Brier loss averages squared probability errors.

**Table 6. E09. Common perturbations on the retrospective sample**

|Stress|Logistic AUROC|Logistic Brier|Spline AUROC|Spline Brier|
|---|---:|---:|---:|---:|
|Clean|0.8325|0.006571|0.8399|0.006223|
|10% missing|0.8197|0.006454|0.8245|0.006191|
|30% missing|0.7929|0.006386|0.7996|0.006227|
|Noise 0.1|0.8316|0.006583|0.8386|0.006230|
|Noise 0.3|0.8287|0.006651|0.8345|0.006265|
|LTV shift|0.8351|0.007941|0.8425|0.007454|

![E09 spline probability performance under controlled perturbations.](../reports/e09/e09_robustness.svg)

*Figure 5. E09 spline probability performance under controlled perturbations.*

Under 30% masking, mean spline PD falls from 1.60% to 1.07% and its standard deviation from 4.13 to 2.71 percentage points. Compression partly offsets overprediction in Brier loss even as ranking deteriorates.

**Table 7. E09. Clean spline referral at a 5% budget**

|Queue|Squared error captured|Positives captured|Retained Brier|Retained AUROC|
|---|---:|---:|---:|---:|
|Variance|42.57%|47.59%|0.003762|0.736|
|Random|4.19%|4.53%|0.006277|0.840|

Ranking by Bernoulli variance p(1−p) refers 5,071 snapshots. In a rare-event portfolio this score favours high PD. Retained AUROC falls as the case mix changes. Error captured measures review opportunity and says nothing about how an analyst would resolve it.

## 4.6. Flagging and blocking are different decisions

E09 tests whether the generator returns an invalid narrative after checking it. The synthetic context includes a coverage ratio of 0.381563 and a loss of 690,088,387.12 dollars. The valid summaries report 38.16% coverage and 690.1 million dollars of loss. Each adversarial example changes one aspect of the claim.

**Table 8. E09. Numerical narrative controls on mocked responses**

|Claim type|Existing warning|Existing return|Offline release|
|---|---:|---:|---:|
|Valid percentage|No|Yes|Yes|
|Valid currency|No|Yes|Yes|
|Fabricated amount|Yes|Yes|No|
|Rounding drift|Yes|Yes|No|
|Negative percentage|No|Yes|No|
|Negative currency|No|Yes|No|
|Unicode minus|No|Yes|No|
|Metric swap|No|Yes|No|
|Incorrect scale|Yes|Yes|No|
|Ignored integer|No|Yes|No|

The existing generator blocks 0/8 invalid cases. The offline rule blocks 8/8 and releases both valid controls. It independently renders metric-specific text with decimal half-up rounding and permits an exact unflagged match only. It was never connected to the application export path.

A numeric match alone can accept a coverage percentage labelled as a loss. Dropping a minus sign makes opposite claims look identical to the extractor. The ignored integer case shows that even a correct general rounding tolerance cannot fix a missing comparison. The audit supports testing the final release decision alongside parsing accuracy.

## 5. Discussion and model governance

For macro forecasts, record both distance from training support and the spread between scenarios. Route an extreme input or collapsed scenario spread to review with the original and bounded predictions visible. An in-range forecast still requires outcome monitoring. For EAD, evaluate a horizon chosen from information available before default. For SICR, reconcile eligible references and competing triggers before interpreting a flat response as stability.

## 5.1. Accounting and prudential boundaries

Under IFRS 9 and AASB 9, changes in lifetime default risk since initial recognition inform staging. Measurement of ECL considers discounted probability-weighted shortfalls and reasonable and supportable forecasts (Australian Accounting Standards Board, 2025; International Accounting Standards Board, 2014). Threshold stability cannot establish that deterioration was correctly identified. A scenario response of zero calls for an economic explanation.

APS 113 addresses the separate prudential IRB capital framework (Australian Prudential Regulation Authority, 2026). The correlation sensitivity exercise does not estimate a regulatory parameter for an Australian institution. No stage replay quantifies an allowance change. E08 remains BLOCKED.

## 6. Limitations

A single FRED extract can contain revisions unavailable at forecast time. The assumed reporting delay cannot reconstruct historical release vintages. The 25 origins are retrospective and their overlapping outcome windows limit independent information. The near-equal pooled errors of the fallback and historical mean provide little basis for choosing between them.

Exposure horizons are known after default. Sparse monthly servicing can interrupt staging persistence. Repeated snapshots may refer the same borrower more than once. Synthetic noise can violate joint feature constraints. There are no transaction-level analyst logs, adjudicated overrides or review costs. The narrative tests cover two templates and cannot establish safety for arbitrary prose.

## 7. Conclusions and future research

The extreme forecast survived changes to asset correlation because refitting absorbed the scale change. Restricting extrapolation addressed that failure but also removed stress variation in December. A useful forecast review must therefore examine the central prediction and the scenario response separately.

A prospective test should freeze the support rule before scoring a new release, preserve the data vintage and record when a reviewer intervenes. At a fixed capacity, compare the proposed queue with random allocation using adjudicated corrections, delay and cost. For reporting, retain the trusted values, rendered claim and final release decision together. These records would make the benefit of oversight measurable.

## References

Australian Accounting Standards Board. (2025). *AASB 9 financial instruments*. https://standards.aasb.gov.au/aasb-9-feb-2025

Australian Prudential Regulation Authority. (2026). *APS 113 capital adequacy: Internal ratings-based approach to credit risk*. https://www.apra.gov.au/standards/aps-113

Botha, A., Oberholzer, E., Larney, J., & de Jongh, R. (2026). Defining and comparing SICR-events for classifying impaired loans under IFRS 9. *Annals of Operations Research, 361*(1), 61–98. https://doi.org/10.1007/s10479-025-06546-3

Breed, D. G., Hurter, J., Marimo, M., Raletjene, M., Raubenheimer, H., Tomar, V., & Verster, T. (2023). A forward-looking IFRS 9 methodology, focussing on the incorporation of macroeconomic and macroprudential information into expected credit loss calculation. *Risks, 11*(3), Article 59. https://doi.org/10.3390/risks11030059

Geifman, Y., & El-Yaniv, R. (2017). Selective classification for deep neural networks. *Advances in Neural Information Processing Systems, 30*, 4878–4887. https://papers.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html

Golec, M., & Alabduljalil, M. (2026). Interpretable LLMs for credit risk: A systematic review and taxonomy. *Expert Systems with Applications, 306*, Article 130941. https://doi.org/10.1016/j.eswa.2025.130941

International Accounting Standards Board. (2014). *IFRS 9 financial instruments*. https://www.ifrs.org/issued-standards/list-of-standards/ifrs-9-financial-instruments/

## Appendix. Reproducibility

From the repository root, verify sources.sha256 before building. It covers the Markdown, LaTeX, bibliography, converted figures, research review, cited experiment reports, aggregate tables, original graphics and input manifests. The compiled paper is a build product. Run the following in a disposable copy to isolate auxiliary files.

~~~sh
shasum -a 256 -c papers/wp3/sources.sha256
cd papers/wp3
pdflatex -halt-on-error working_paper_3.tex
bibtex working_paper_3
pdflatex -halt-on-error working_paper_3.tex
pdflatex -halt-on-error working_paper_3.tex
~~~
