# Probability Calibration and Interpretable Learning Under Temporal Shift: Evidence from US Mortgage Portfolios

**Mario Andres Rubiano Rojas**

Independent reproducible research portfolio, Brisbane, Australia

December 2026

## Abstract

A mortgage portfolio can move closer to its observed default rate while individual probability forecasts become less accurate. We examine this discrepancy across 13 quarterly forecast origins from March 2022 through March 2025 using Freddie Mac loan histories. On 3,384,069 servicing snapshots, a rolling intercept update to an archived scorecard improved aggregate agreement but increased mean Brier loss. In a separate deterministic 3% loan sample, a frozen additive spline outperformed linear logistic regression and histogram gradient boosting on both probability scores. Updating only its intercept with the latest 12 months of mature outcomes reduced Brier loss by 4.41% and log loss by 10.32% relative to the frozen spline. Observed divided by expected defaults rose from 0.422 to 0.854. Paired intervals remained below zero when resampling consecutive quarters, although dependence reduced the estimated information for Brier loss to roughly six independent origins. The intercept update and a two-parameter alternative met retrospective equivalence tolerances. Synthetic stresses and referral experiments expose separate risks in model inputs and reporting. These results support prospective testing of a transparent update while leaving unresolved its transfer across economic cycles and its monetary value.

*Keywords:* mortgage default, probability calibration, additive splines, temporal dependence, selective prediction

## 1. Introduction and research question

A lender observing fewer defaults than forecast must decide whether to adjust the forecast level, change the spread of risks or revisit the model itself. A portfolio total gives little guidance on which borrowers would benefit from a change. Annual default labels also arrive slowly. An update that tracks yesterday’s risk can amplify today’s error.

We ask when a rolling level adjustment improves individual 12-month mortgage probabilities and whether estimating a second coefficient offers a practically meaningful gain. We connect six retrospective experiments through a common loss-based decision rule. The main comparison holds the underlying spline and evaluation rows fixed. The earlier scorecard analysis supplies a counterexample to the general claim that recalibration helps. We then examine how much evidence survives when calendar quarters replace individual loans as the units of resampling.

## 2. Theoretical framework and literature justification

### 2.1 Probability accuracy and aggregate agreement

Let $Y$ denote default within a year, $q$ its conditional probability and $p$ the forecast. For a binary event the expected Brier score decomposes as

$$E[(Y-p)^2\mid X]=q(1-q)+(p-q)^2.$$

The expected excess natural log loss over the forecast $q$ is

$$q\log(q/p)+(1-q)\log[(1-q)/(1-p)]\geq 0.$$

Both expressions attain their unique minimum at the true probability. The second is a Bernoulli relative entropy and penalises confident errors heavily. In contrast, aggregate observed-to-expected defaults (O/E) can equal one when positive and negative biases cancel. Van Calster et al. (2019) distinguish average calibration from agreement across risk levels. Here O/E summarises aggregate agreement. A calibration-in-the-large update estimates an intercept while fixing the logit slope to one.

A common probability shift $c$ changes expected Brier loss by $2cE[p-Y]+c^2$. A logit adjustment produces a different shift for each borrower. The cross-product then depends on where the forecast errors occur. This distinction makes an empirical comparison of paired losses essential even when aggregate bias falls.

### 2.2 What the update preserves

An additive logistic model represents the log odds as

$$\eta(x)=\beta_0+\sum_j f_j(x_j),\qquad \operatorname{logit}(p_t)=a_t+b_t\eta(x).$$

Linear terms give a conventional logistic benchmark. Cubic spline bases allow the marginal log-odds contribution of a feature to curve while retaining an inspectable sum. A bank can examine each contribution over its observed range and distinguish a change in portfolio level from a change in the response to delinquency. With $b_t=1$, all within-quarter log-odds differences are invariant. Time-specific intercepts can still reorder pairs drawn from different quarters.

Gradient boosting constructs successive improvements to a loss function (Friedman, 2001). Trees can capture interactions without specifying them in advance. That flexibility makes it harder to attribute a change to a single feature. We therefore evaluate the stability of permutation rankings separately from the accuracy of probabilities. An additive model still requires scrutiny for shape, correlated inputs and proxy effects.

### 2.3 Temporal shift and information availability

A change in the mix of borrowers can move the aggregate default rate even with a stable conditional model. A change in conditional risk can instead require recalibration. Neither mechanism follows from a change in O/E alone. Restricting every historical fit to labels already mature at its forecast date separates adaptation to available information from leakage through overlapping target windows.

### 2.4 Dependence, equivalence and oversight

For paired loss differences $d_{it}$, let $N$ be the number of snapshots, $G$ the number of loans and $\Delta$ the pooled mean. Following the cluster principle of Cameron and Miller (2015), the conditional loan variance is

$$\widehat V_{loan}=\frac{G}{G-1}\sum_i\left[\frac{\sum_t(d_{it}-\Delta)}{N}\right]^2.$$

This allows repeated observations on a mortgage to move together. Different mortgages may share a shock. With quarterly means $d_t$, counts $n_t$ and $T=13$, define $u_t=n_t(d_t-\Delta)/N$. We apply Bartlett weights through lag three because adjacent annual targets overlap for three quarterly lags (Newey & West, 1987).

$$V(L)=\frac{T}{T-1}\left[\sum_t u_t^2+2\sum_{k=1}^{L}\left(1-\frac{k}{L+1}\right)\sum_{t=k+1}^{T}u_tu_{t-k}\right].$$

The diagnostic effective count is $T V(0)/V(3)$. It measures information relative to independent quarterly contributions under the same weighting. A moving block bootstrap retains neighbouring quarters and their entire cross-sections (Künsch, 1989). For each block length of two, three and four quarters, E12 draws 20,000 replicates from overlapping blocks with replacement, without wrapping, truncates to 13 quarters and recomputes the ratio of total paired loss to total observations. Percentiles 2.5 and 97.5 give pointwise intervals.

For parsimony we test intercept minus rolling Platt loss. Failure to establish a difference would leave open the possibility of a material penalty. The two one-sided tests procedure (TOST) instead rejects both $\Delta\leq-m$ and $\Delta\geq m$ at 5% (Schuirmann, 1987). E12 uses $\sqrt{V(3)}$ and an approximate Student reference with 12 degrees of freedom. Its 90% interval must lie inside both bounds for each loss. The margins approximate 1% of each frozen spline loss. They were set before E12 calculations with E11 results already known.

Selective prediction trades coverage for retained performance (Geifman & El-Yaniv, 2017). A fixed referral budget makes the cost of abstention visible. Ranking by $p(1-p)$ concentrates review on higher probabilities when most predictions fall below one half. It measures Bernoulli outcome variance. It cannot separate model uncertainty from intrinsically variable outcomes. We evaluate which errors a reviewer would see and keep claims about reviewer effectiveness outside the estimand.

## 3. Data, purged temporal protocol and reproducibility

### 3.1 Two evaluation populations

The Freddie Mac Single-Family Loan-Level Dataset supplies US mortgage histories. One observation is a servicing snapshot with a binary indicator for default in the next 12 months. Several positive labels may refer to one default. The unit of interest is a snapshot drawn from the servicing portfolio. Loans observed more often receive more weight. No exposure weighting is applied.

E01 and E02 evaluate an archived behavioural weight-of-evidence logistic scorecard trained on 2012–2018 snapshots. The full out-of-time (OOT) panel contains 3,384,069 observations on 362,695 loans with 20,527 positive labels. E01 uses the stored 2019–2021 recalibration. Its adjacent label windows can overlap. E02 reconstructs the information available to the calibrator at each date. Its purge cannot establish the quality of every upstream feature or training label.

E04, E09, E11 and E12 use a deterministic sample of whole loans. The DuckDB hash of loan identifier and seed 20261222 modulo 100 must be below three. Of 311,706 snapshots, 191,062 entered the March 2022 base fit and 19,209 were excluded for immature outcomes. The held-out panel comprises 101,435 observations on 10,917 loans with 685 positive labels. The target prevalence of 0.6753% differs from the full panel’s 0.6066%. We compare models within each panel.

### 3.2 Forecast clock

At each quarterly origin from March 2022 to March 2025, a label from observation month s becomes eligible only when s plus 12 calendar months is at or before the origin. Rolling fits retain maturities strictly after the lower boundary. The first annual update thus uses June 2020 through March 2021 observations. The last evaluation labels mature by March 2026.

E11 generates early calibration scores from 12 historical quarterly spline fits, one per quarter from March 2019 to December 2021. Each fit uses only labels mature at its scoring date. From March 2022 the frozen spline supplies the scores. Earlier OOT labels can enter later updates only after maturity. The weighted expanding variant halves weight every 12 months of maturity age.

### 3.3 Scope of inference

All experiments reused a previously inspected period. The local E11 protocol specified the primary paired Brier comparison before E11 evaluation. E12 replays those forecasts and checks quarterly losses against E11. Both exercises are retrospective. Secondary intervals are pointwise. Numerical tables round archived estimates only at presentation. The appendix identifies the source snapshots and reproduction commands.

## 4. Empirical results

### 4.1 A static update overshoots the observed rate

E01 applied the stored validation-period calibration to the clipped log odds of the raw scorecard. Its intercept was −0.38511 and its slope 0.61988. At a sufficiently low starting probability, shrinking a negative logit toward zero more than offsets the negative intercept. In this portfolio the average probability rose almost fourfold.

**Table 1**

*E01. Recorded outcomes and predictions by snapshot year*

|Year|Snapshots|Observed|Raw PD|Updated PD|Raw Brier|Updated Brier|
|---|---:|---:|---:|---:|---:|---:|
|2022|897,736|0.0049402|0.0046047|0.0180302|0.0048431|0.0051464|
|2023|1,028,003|0.0058259|0.0047547|0.0183145|0.0056632|0.0059240|
|2024|1,153,870|0.0069653|0.0047504|0.0182131|0.0067152|0.0068932|
|2025|304,460|0.0067858|0.0047862|0.0182341|0.0065416|0.0067294|
|All|3,384,069|0.0060658|0.0047163|0.0181973|0.0058834|0.0061206|

Rates are proportions. The 2025 row covers March only. The pooled Brier increase was 0.00023725, with a loan-clustered 95% interval of [0.00022644, 0.00024807]. All four annual differences were positive.

**Figure 1**

*Observed and forecast annual default rates by snapshot year (E01)*

![Observed and forecast annual default rates by snapshot year (E01)](../reports/e01/rates.svg)

The area under the receiver operating characteristic curve (AUROC) remained 0.7988. A positive monotone update preserves ranking, so this statistic could not reveal the deterioration in probability accuracy. Both portfolio agreement and individual scores deteriorated in E01. The next experiment asks whether timely recalibration can repair that failure.

### 4.2 Better aggregate agreement with higher individual loss

E02 freezes the static challenger at the first mature subset and updates the rolling challengers quarterly. The static fit therefore differs from E01. A Platt fit estimates a level and slope. An intercept fit retains a unit slope.

**Table 2**

*E02. Purged comparisons on the full portfolio*

|Strategy|Mean PD|O/E|AUROC|Brier|Log loss|
|---|---:|---:|---:|---:|---:|
|Frozen raw|0.004716|1.286|0.7988|0.00588337|0.03237777|
|Purged static|0.021972|0.276|0.7988|0.00630514|0.04080712|
|Intercept 12m|0.005811|1.044|0.7924|0.00590821|0.03243802|
|Intercept 24m|0.009277|0.654|0.7642|0.00627101|0.03455271|
|Platt 12m|0.005809|1.044|0.7931|0.00591445|0.03226356|
|Platt 24m|0.009357|0.648|0.7566|0.00601519|0.03435506|
|Expanding Platt|0.015998|0.379|0.7810|0.00606702|0.03673499|
|Weighted Platt|0.010537|0.576|0.7671|0.00596124|0.03386246|

The annual rolling intercept brought O/E from 1.286 to 1.044. Brier loss still rose 0.00002485 [0.00002205, 0.00002765]. Annual rolling Platt reduced log loss by 0.00011422 while increasing Brier loss by 0.00003109. The losses place different costs on probability errors, particularly near the tails.

**Figure 2**

*Observed and predicted default rates at each origin (E02)*

![Observed and predicted default rates at each origin (E02)](../reports/e02/calibration_drift.svg)

On the 633,142 snapshots absent from all mature calibration history, annual intercept Brier was 0.008712 versus 0.008723 raw. This descriptive reversal concerns a different borrower mix. A loan absent from calibration could still have entered the original scorecard fit.

### 4.3 Additive curvature and stability of explanations

E04 compares linear logistic regression, additive spline logistic regression and HistGradientBoosting on the smaller purged panel. Ten features describe origination credit score, debt-to-income and loan-to-value ratios, balance, rate, current, maximum and accumulated delinquency, age and remaining balance relative to original principal. All preprocessing uses training data.

The logistic models use a squared-coefficient penalty. The spline uses five uniformly spaced knots per predictor. The boosting model uses 70 iterations, 12 leaves, a learning rate of 0.06 and a minimum of 150 observations per leaf.

**Table 3**

*E04. Frozen models on 101,435 common snapshots*

|Model|AUROC|AP|Brier|Log loss|O/E|Rank r|
|---|---:|---:|---:|---:|---:|---:|
|Logistic|0.8325|0.1988|0.00657054|0.03817406|0.341|0.8909|
|Spline|0.8399|0.1997|0.00622340|0.03498289|0.422|0.9273|
|Boosting|0.8293|0.1747|0.00686225|0.03998438|0.320|0.9515|

AP denotes average precision. Rank r is the Spearman correlation of the ten permutation importance ranks between 2022–2023 and 2024–March 2025. Each importance averages three increases in log loss after permutation.

**Figure 3**

*Probability loss and stability of feature rankings (E04)*

![Probability loss and stability of feature rankings (E04)](../reports/e04/e04_performance_and_xai.svg)

The spline reduced Brier by 0.00034714 [0.00023359, 0.00046069] relative to linear logistic regression. Its mean prediction of 1.599% still exceeded the observed 0.675%. Boosting produced the most stable importance ranks and the largest Brier and log losses. Rank stability answers a narrower question than whether the probabilities remain useful. Correlated inputs also limit interpretation of individual permutations.

### 4.4 Input quality, selective referral and narrative controls

E09 perturbs the frozen models. Independent masking removes predictor cells. Gaussian noise affects six continuous inputs in units of training standard deviations. A separate shift gives loans with original loan-to-value (LTV) of at least 90% four times the sampling weight. Intact outcomes travel with resampled rows.

**Table 4**

*E09. Discrimination and loss under paired input stresses*

|Condition|Logistic AUC|Spline AUC|Logistic Brier|Spline Brier|
|---|---:|---:|---:|---:|
|Clean|0.8325|0.8399|0.0065705|0.0062234|
|10% missing|0.8197|0.8245|0.0064538|0.0061910|
|30% missing|0.7929|0.7996|0.0063861|0.0062269|
|Noise 0.1 SD|0.8316|0.8386|0.0065834|0.0062298|
|Noise 0.3 SD|0.8287|0.8345|0.0066507|0.0062646|
|LTV shift|0.8351|0.8425|0.0079405|0.0074536|

AUC denotes AUROC. At 30% masking, mean spline PD fell from 1.60% to 1.07%. Compression offset some overprediction even as discrimination fell. LTV reweighting raised the positive count from 685 to 828, changing the evaluation population.

**Figure 4**

*Spline discrimination and probability dispersion under stress (E09)*

![Spline discrimination and probability dispersion under stress (E09)](../reports/e09/e09_robustness.svg)

At 5% capacity the variance rule referred 5,071 clean spline snapshots containing 42.57% of squared error and 47.59% of positives. Random referral captured 4.19% and 4.53%. Retained Brier fell from 0.006277 under random selection to 0.003762, but retained AUROC fell from 0.840 to 0.736. Selection changes the case mix. No analyst corrected a prediction in this experiment.

In ten mocked narrative cases the existing generator flagged three of eight invalid statements and returned all eight. Sign changes and a metric swap escaped warning. A separate offline two-template check withheld all eight and released both valid controls. These controlled examples provide no estimate of real-world error prevalence.

### 4.5 Updating only the spline intercept

E11 asks whether a mature rolling update can correct the level error left by E04. The base spline, observations and feature transformations remain fixed across the recalibration comparisons.

**Table 5**

*E11. Pooled performance on the deterministic loan sample*

|Strategy|Mean PD|O/E|AUROC|Brier|Log loss|
|---|---:|---:|---:|---:|---:|
|Frozen logistic|0.019806|0.341|0.8325|0.00657054|0.03817406|
|Frozen spline|0.015989|0.422|0.8399|0.00622340|0.03498289|
|Intercept 12m|0.007906|0.854|0.8357|0.00594883|0.03137179|
|Platt 12m|0.007974|0.847|0.8353|0.00594850|0.03135499|
|Expanding Platt|0.024220|0.279|0.8384|0.00644867|0.04308775|
|Weighted Platt|0.014732|0.458|0.8302|0.00607755|0.03527777|

Against the frozen spline, the rolling intercept reduced Brier by 4.41% and log loss by 10.32%. O/E rose from 0.422 to 0.854. Pooled AUROC fell from 0.8399 to 0.8357 despite unchanged rankings within quarters. The joint calibration intercept and slope after updating were 0.013 and 1.049.

**Figure 5**

*Paired loss changes relative to the frozen spline (E11)*

![Paired loss changes relative to the frozen spline (E11)](../reports/e11/e11_spline_recalibration.svg)

Brier improved at 11 of 13 origins. March and December 2022 were exceptions. O/E ranged from 0.433 to 1.444. Expanding Platt increased both losses, suggesting that additional historical observations did not guarantee a more useful calibration mapping.

Brier reductions averaged 0.000468 on 18,888 unseen snapshots and 0.000230 on 82,547 seasoned snapshots. The signed difference in changes was −0.000238 [−0.000509, 0.000034]. Loans could change group over time. Clustering their contributions across both groups leaves the differential benefit uncertain.

### 4.6 How much independent information is available?

E12 reproduced the E11 quarterly losses and paired loan intervals. The lag-one correlations of quarterly mean changes for the primary comparison were 0.580 for Brier and 0.644 for log loss. Across 90,518 adjacent same-loan pairs the corresponding correlations were 0.466 and 0.761. The estimated effective quarterly counts were 5.99 and 5.31.

**Table 6**

*E12. Rolling intercept minus frozen spline, 95% intervals*

|Sampling unit|Brier difference|Log loss difference|
|---|---:|---:|
|Loan|[−0.000393, −0.000156]|[−0.004350, −0.002872]|
|Two quarters|[−0.000434, −0.000102]|[−0.005015, −0.002073]|
|Three quarters|[−0.000411, −0.000079]|[−0.005004, −0.001865]|
|Four quarters|[−0.000405, −0.000063]|[−0.004937, −0.001785]|

The four-quarter intervals were 1.45 and 2.13 times the widths of the respective loan intervals. Giving each quarter equal weight instead yielded differences of −0.000250 and −0.003372. The principal estimates weight snapshots equally.

**Figure 6**

*Loan and moving block intervals for four paired contrasts (E12)*

![Loan and moving block intervals for four paired contrasts (E12)](../reports/e12/e12_inference_comparison.svg)

All 18 temporal intervals against frozen references excluded zero. They are dependent sensitivity calculations on the same panel. The direct intercept versus Platt contrast requires a different decision rule because the question is whether a material difference can be ruled out.

### 4.7 Equivalence and the cost of an extra parameter

Rolling Platt had slightly lower point losses. The observed disadvantage of fixing the slope was smaller than the chosen tolerances even after allowing for temporal uncertainty.

**Table 7**

*E12. Intercept minus Platt, approximate 90% intervals and TOST*

|Loss|Difference|Margin|Lower limit|Upper limit|Larger p|
|---|---:|---:|---:|---:|---:|
|Brier|0.000000331|0.000060|−0.000016261|0.000016923|0.0000167717|
|Log loss|0.000016801|0.000350|−0.000038533|0.000072136|0.0000000830|

Each margin applies symmetrically. Both one-sided tests passed for each outcome. Equivalence holds for average forecast losses under these research tolerances. A narrower margin, a different cycle or a monetary objective could lead to another choice.

## 5. Discussion, model governance and practical implications

The simplest successful change in E11 was an adjustment to the level of risk. It left a documented set of nonlinear feature contributions intact. The practical attraction is that a reviewer can trace a quarter’s change in log odds to one number and reproduce the historical information used to estimate it. Platt scaling offers more flexibility, but the additional parameter delivered little average benefit on these two losses.

The E02 result prevents a general prescription. The archived scorecard initially underpredicted, while the E04 spline substantially overpredicted. Training periods, sample composition, score granularity and historical prediction procedures differed. Comparing the signs of the two updates cannot identify an interaction between curvature and recalibration. An appropriate next test would apply both updates to linear and spline forecasts trained on identical histories.

For a validation committee, three decisions remain distinct. First, audit label availability and compare paired losses with an unchanged benchmark. Second, monitor calibration by quarter and tenure alongside discrimination, missingness and the magnitude of each update. A level correction may be unsuitable if slope instability dominates. Third, record the outcome of every escalated review and verify numerical statements independently before release. A warning that accompanies an invalid number is an incomplete control.

**E08 remains BLOCKED.** No production promotion occurred. The estimates do not authorise replacement of an existing PD model, changes to staging or integration into expected credit loss (ECL) calculations. The rolling intercept remains a candidate for prospective validation.

## 6. Limitations

**Retrospective selection.** The same March 2022–March 2025 outcomes informed several linked investigations. The primary E11 comparison was specified locally after earlier studies had inspected the period. The equivalence thresholds were fixed with E11 estimates already known. The six experiments therefore share information and cannot be counted as independent replications.

**Calendar dependence.** Thirteen quarters offer few distinct sequences of four adjacent observations. The ordinary moving block procedure underweights endpoints and assumes enough local stability for blocks to be informative. Persistent macroeconomic shocks and overlapping update histories may induce dependence beyond three lags. The approximate Student reference and effective counts need simulation-based coverage checks. Neither loan clustering nor block resampling propagates the uncertainty of refitting the full pipeline.

**Data and transfer.** A single deterministic US mortgage sample provides limited evidence about other lenders, underwriting practices and jurisdictions. The full scorecard and sampled spline comparisons have different base rates. Historical calibration scores initially came from successive spline fits. Calendar maturity does not establish all operational reporting delays. These six experiments do not incorporate macroeconomic forecasts. The lack of point-in-time FRED vintages precludes a real-time attribution of changing performance to specific economic releases.

**Decision outcomes.** Synthetic feature errors may violate joint borrower constraints. The referral exercise does not measure analyst skill, capacity costs or fairness. Ten artificial narrative cases cannot establish reliable behaviour on unrestricted text. The loss comparisons give equal weight to snapshots. No result translates a probability improvement into a discounted monetary loss, capital impact or provision.

## 7. Conclusions and future research

The strongest evidence concerns a narrow decision. For a frozen additive mortgage spline in this period, one rolling level parameter improved both probability scores and preserved the fitted feature shapes. The paired improvement survived several temporal resampling schemes. Portfolio agreement alone would have led to an unreliable decision for the earlier scorecard.

A prospective replication should freeze the candidate set and practical margins before new outcomes mature. It should compare the update effect across matched linear and nonlinear fits, simulate coverage under repeated borrowing and common shocks, and evaluate the updated forecasts directly under missingness. A separate controlled review study could measure error correction per analyst hour at fixed capacity. Finally, any proposal to use these estimates for ECL would need a separately validated connection to exposure, recovery, timing and scenario uncertainty.

## References

Cameron, A. C., & Miller, D. L. (2015). A practitioner’s guide to cluster-robust inference. *Journal of Human Resources, 50*(2), 317–372. https://doi.org/10.3368/jhr.50.2.317

Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *The Annals of Statistics, 29*(5), 1189–1232. https://doi.org/10.1214/aos/1013203451

Geifman, Y., & El-Yaniv, R. (2017). Selective classification for deep neural networks. *Advances in Neural Information Processing Systems, 30*, 4878–4887. https://papers.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html

Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *The Annals of Statistics, 17*(3), 1217–1241. https://doi.org/10.1214/aos/1176347265

Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica, 55*(3), 703–708. https://doi.org/10.2307/1913610

Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics, 15*(6), 657–680. https://doi.org/10.1007/BF01068419

Van Calster, B., McLernon, D. J., van Smeden, M., Wynants, L., Steyerberg, E. W., & Topic Group ‘Evaluating diagnostic tests and prediction models’ of the STRATOS initiative. (2019). Calibration: The Achilles heel of predictive analytics. *BMC Medicine, 17*(1), Article 230. https://doi.org/10.1186/s12916-019-1466-7

## Appendix. Reproducibility manifest

The evidence snapshot is commit 28b2641 on research/temporal-validation. Experiment identifiers locate the original commits. For a combined replay use the evidence snapshot with its locked dependencies. The archive contains aggregate outputs. Individual Freddie Mac records and model inputs require separate authorised access.

**Table 8**

*Source experiments and deterministic controls*

|Study|Commit|Seed|Scope|
|---|---:|---:|---:|
|E01|f4be08d|No draws|Static comparison|
|E02|63f7ea0|20261222|Purged scorecard|
|E04|263ae9b|20261222|Model comparison|
|E09|06544c6|20261222|Stress and referral|
|E11|f26a7f3|20261222|Spline updates|
|E12|62e1b9d|20261222|Temporal inference|

E01 is documented in docs/methodology.md. Other reports use docs/eNN_report.md. Tables 1–6 draw on results.csv, results_overall.csv, model_comparison.csv with explanation_stability.csv, perturbation_robustness.csv, results_overall.csv and block_bootstrap_cis.csv in their respective experiment directories. Table 7 uses tost_equivalence.csv. The broader checksum list includes annual and quarterly tables, overlap, referral, narrative, membership and dependence diagnostics.

E01 and E02 record input provenance without output digests. Their shared prediction file has SHA-256

```
480b989fd0fd7b1e515d1fc4f1a5219eda11afb710be7881d8457e7826c423cb
```

For E04, E09, E11 and E12, compare archived outputs with their manifest digests. The paper’s sources.sha256 separately pins all six sets of CSV, SVG and JSON files. The six PDF illustrations are vector conversions of the originals. Run the checksum command at the repository root. For empirical replay use a separate working copy with the necessary inputs.

```bash
shasum -a 256 -c papers/wp1/sources.sha256
for id in e01 e02 e04 e09 e11 e12; do
  poetry run python -m research.experiments.$id
done
poetry run python -m pytest -q
poetry run ruff check
```

To rebuild the paper from papers/wp1, run pdflatex working_paper_1.tex, bibtex working_paper_1 and then pdflatex twice. The article supplies its bibliography style at compile time. The source checksum file verifies the archived inputs independently of PDF rendering metadata.
