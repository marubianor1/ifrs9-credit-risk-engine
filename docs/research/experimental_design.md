# Experimental designs and acceptance rules

These are prospective specifications for the [roadmap](research_roadmap.md). No estimation or approval is implied. The rules below apply to every design unless a more specific rule follows. Thresholds are suggested research screens, not requirements of a standard. Freeze economically material tolerances and one primary contrast before scoring. If required data, support or precision are absent, record an inconclusive result and the missing evidence.

## Common protocol

**Time and unit.** Use loan identifier plus as-of date for servicing observations and loan plus default entry for workouts. Keep related episodes in the same resampling cluster. Distinguish event date, date first reported and date usable. At origin t, require observation date plus outcome horizon ≤ t for ordinary fixed-horizon training labels and require the source to have arrived by t. Survival fits may use only observed person-time to t. Fit preprocessing, imputation, bins, variable selection, hyperparameters, censoring weights and calibration inside each time split. Use out-of-fold historical scores for updating. Record recurrence across folds and report a disjoint-loan sensitivity.

|Clock|Development and validation|Retrospective test and restrictions|
|---|---|---|
|A · annual PD and monitoring|2012–2018 training observations, 2019–2021 rolling validation, each purged by its own forecast date. Refit on mature data at 1 March 2022.|13 quarterly origins March 2022–March 2025, outcomes through March 2026. Annual update uses label maturities in (t−12 months, t].|
|B · workouts|Through December 2018 entries for development, January 2019–December 2021 entries for short-horizon temporal checks. For 36-month selection use earlier rolling cutoffs and only entries mature by December 2021. If validation is unsupported freeze the rule without tuning.|January 2022–March 2025 entries with March 2026 administrative cutoff. Split at 36 months of potential follow-up. Preserve open cases and actual last service separately.|
|C · lifetime|Use the E05 deterministic 8% loan sample. For proposed challengers develop through December 2017, validate 2018–2020 with as-of censoring and refit through December 2020. Reproduce the archived E05 baseline independently.|2021 and 2022 cohorts, evaluate 12, 24 and 36 months through March 2026. Truncate at observed support. No empirical inference to 360 months.|
|D · macro|Quarterly rates from March 2012. Begin inner expanding validation in March 2017 using then-mature observations. No use of outer errors for selection.|25 expanding origins March 2019–March 2025 with 12-month maturity. Compare archived 90-day assumed release delay with actual vintages when available. Split at January 2022.|

All of these dates have been inspected. Prospective confirmation starts only with outcomes sealed before inspection in a later authorised release. Record the release and actual dates before fitting. Do not label an already available but unscored month as prospective without documenting custody.

**Metrics and inference.** Use equal snapshot weights for annual PD, equal episodes for LGD, and equal origins for macro. Report exposure weighting as a separate estimand. Show origin, vintage, tenure and risk-band sizes, defaults, censoring and prevalence. Keep natural prevalence in evaluation. Compare ROC AUC, Gini = 2 AUC − 1, PR-AUC as average precision, Brier, natural log loss, O/E, logistic calibration intercept and slope, and expected calibration error (ECE) using fixed validation bins. Supplement ECE with bin counts and curves. For rare events use pooling specified in advance and withhold unstable estimates.

For each proposed predictive improvement define Δ as challenger minus baseline loss on identical rows. Report paired 95% intervals from loan-clustered influence scores or paired loan resampling and, separately, rolling-origin moving blocks of 2, 3 and 4 quarters. Preserve row counts within sampled origins. Use 20,000 seeded draws for aggregate block comparisons and Bartlett HAC lag three for quarterly annual losses. Adapt bandwidth to the forecast horizon and check non-overlapping origins. A short panel can invalidate asymptotic tests. With only two cohort years report conditional loan intervals and withhold across-cycle significance.

**Decision rule P.** Require negative upper 95% limits for the primary loss difference under both loan and calendar analyses where supported. For purely aggregate series use only temporal inference. Require directionally consistent results in both prespecified regimes and no breach of applicable [E10 gates](../../reports/e10/validation_gates.csv). Report descriptive gains separately when a criterion fails. Fold comparisons are dependent. Apply Holm adjustment to any family of confirmatory secondary contrasts. For equivalence require two one-sided tests at 5% and a 90% interval inside a preregistered margin. Do not derive economic tolerances from test performance.

**Resources and reproducibility.** Proposed budgets are S for stored summaries or one CPU replay, M for a deterministic loan sample with sequential CPU folds and H for repeated state panels, simulation or licensed spatial joins. Profile memory and runtime before scaling. Use DuckDB with one thread and 512 MB for reads, monthly partitions, bounded arrays and single-thread numerical routines where available. This DuckDB limit does not cap Python memory. Do not install model libraries without a separate implementation decision. Pin data rights, versions, code hash, config, seed 20261222, denominators and feature timestamps. Export only aggregate tables, audit exclusions and a SHA-256 manifest in a new experiment directory. Store runtime separately. Repeat twice, compare hashes, run pytest and Ruff, then record decisions in the research log. Never overwrite an archived run.

## R1 · Can adjudicated cure evidence change the survival ranking?

**Hypothesis and comparators.** Missing amounts drive the ranking reversal. Compare E03D latest ownership and E13 marked resolution with strict truncation at cure, a competing cure/liquidation model and bounds for missing loss. Use the original lgd_v1_2 forecast only on matched episode keys.

**Clock B, H.** Require entry exposure, servicing states, dated receipts and expenses, modification flags, cure and subsequent default. At entry use only characteristics known then. Landmark predictions at months 12 and 24 may use intervening reported flows. Hide the remaining history of mature episodes at each landmark, including later redefaults. Reconstruct ownership independently per cutoff. Model cure before liquidation using cumulative incidence. Evaluate discounted loss at month 36 with an explicit open state. Right-censor at actual last service. Separate absent evidence from confirmed zero amounts and delayed postings.

**Decision.** Check cash signs, terminal uniqueness, matched balances and plausible bounds first. Calibrate cure incidence against Aalen–Johansen estimates and use held-out severity means by cause. Assess paired MAE as primary, RMSE, O/E, cure Brier and interval coverage. Compare rankings under zero-to-one bounds for unknown amounts. Require zero repeated assignments and complete provenance for any amount called observed. Apply P only if rankings survive plausible missingness assumptions. Otherwise report identification limits and do not train a replacement.

## R2 · Can modelling competing exits correct lifetime underprediction?

**Hypothesis and comparators.** Joint calibration of default and prepayment reduces integrated Brier error relative to E05 competing hazards. Compare a multinomial discrete hazard with cause-specific Cox models, then a duration-dependent multi-state extension. Retain the rating hazard and net-risk E05 fit as context.

**Clock C, H.** Use as-of age, delinquency, balance, rate and origination terms. Build first-default and prepayment times from dated servicing records, with unknown exits separately censored and stressed as alternative causes. No future path may enter baseline covariates. Calibrate each cause in validation using horizon-specific cumulative incidence and reconcile probabilities without losing mass.

**Decision.** Estimate integrated Brier score over common supported months with inverse censoring weights. Check positivity, weight truncation, time-dependent AUC, concordance index with declared cause and risk set, O/E and prepayment errors at each horizon. Use paired loan bootstrap by vintage. Require survival plus cumulative incidence of all exits to sum to one within 1e−10 and improve both cohort integrated scores. Apply E10 LT01–LT03 and defer P across cycles until further cohorts mature.

## R3 · Can monthly warnings improve lead time at a fixed review capacity?

**Hypothesis and comparators.** A remaining-life risk comparison and persistence rule can warn earlier than the archived relative threshold without excessive reversals. Compare 2× baseline, absolute increases, combined rules, transition probabilities and a logistic early-warning challenger.

**Clock A, H.** Reconstruct monthly states for all 39 endpoints January 2022–March 2025. Use only observed arrears, original underwriting and PD histories then known. Reconcile the origination reference and remaining term. Exclude or separately report late proxies. Define a research event as two consecutive months at 30+ days past due or default in the next 12 months. Keep accounting stage assignments independent of that proxy. Track prepayment as a competing exit and censor unknown histories. Calibrate the warning score on mature validation rows and freeze a threshold at the baseline validation review share.

**Decision.** Primary loss is the missed-event rate at that capacity. Apply P with monthly blocks spanning annual overlap. Compare paired lead time, precision, transition matrices, stage shares, cure delay, churn and threshold cliffs. Require 39/39 auditable endpoints, unchanged baseline replay, no increase in validation-defined churn limits and independent accounting review of any proposed trigger.

## R4 · Do exposure improvements survive translation to ECL?

**Hypothesis and comparators.** Current balance up to six months and contractual amortisation later may reduce default-date exposure MAE versus contractual alone. Compare the existing empirical model and a behavioural curtailment model. For ECL retain ecl_v1 and design a synthetic independent cash-flow calculation.

**Clock A with horizon-specific maturity, H.** Use remaining term, current principal, contractual rate and known modifications. Use a horizon rule to select a forecast in each projected month, never the realised future default month as an input. Estimate exposure conditional on default, censor incomplete future balances, record competing prepayments and calibrate residual ratios on mature validation defaults. For historical ECL use matched reporting dates and fully observed discounted cash shortfalls. Otherwise use synthetic fixtures only.

**Decision.** Check P on exposure MAE, RMSE, bias and all 25 horizon × LTV cells. For stages 1 and 2 sum scenario-weighted marginal default mass times conditional exposure, severity and discount factor. Compare Stage 3 separately to contractual less expected cash flows. Check weights sum to one, zero-shock identity, no double discounting and reconciliation to one cent on controlled fixtures. Report portfolio signed and absolute ECL error, scenario sensitivity and paired component contributions. Validate exposure, timing and effective rates before any monetary claim. E08 requires independent clearance of every unresolved gate regardless of predictive gains.

## R5 · Can real-time macro forecasts retain stress response under extrapolation?

**Hypothesis and comparators.** A parsimonious dynamic model with release-aware inputs improves RMSE over expanding history without suppressing adverse responses. Compare E14 capped Vasicek, E15 ridge and fallback, principal-component regression, AR-error regression and filtered state space. Include Bayesian VAR or regime switching only after checking parameter support in simulation.

**Clock D, M.** Use historical releases of employment, house prices, GDP and mortgage rates. Freeze transformations, vintage identifiers and previous releases within each fold. Fit on mature annual default rates with common servicing eligibility. Report attrition and endpoint truncation. Estimate the PIT anchor and any level correction within training. Use filtering, never retrospective smoothing, for current states.

**Decision.** Apply P to quarterly RMSE using calendar blocks. Recompute each RMSE inside the resample before differencing. Report MAE, direction, interval coverage, extreme squared-error shares and results by regime. Require dated releases at 25/25 origins, upside ≤ base ≤ downside throughout, and disclose ties and sensitivity magnitude under fixed shocks. A flat path cannot establish responsiveness. Reject a claim of improved stress usefulness if performance relies on one date or scenario effects collapse at the crisis origin.

## R6 · Can interval forecasts remain informative under drift?

**Hypothesis and comparators.** Partial pooling across grades or time-weighted conformal residual quantiles improve interval score against a rolling historical interval. Compare the E11 rolling intercept, slope update and a Bayesian grade-level calibration model. Keep a distributionally robust fit as a stress sensitivity with radius fixed on validation.

**Clock A, M.** Inputs are historical predictions and grade counts then observable. Target the next mature 12-month default rate by reporting cohort. Separate unknown exits and run attrition bounds. Fit logistic calibration only on purged scores. Reserve a chronological calibration segment before each evaluation window for predictive quantiles. Simulate rare events, covariate shifts and abrupt conditional shifts separately.

**Decision.** Use the 90% interval score, width plus 20 times the distance outside the nearer endpoint when missed. Compare P, calibration slope, ECE and realised coverage by vintage. Use 2,000 independent synthetic panels per drift regime and a 95% Wilson interval for the proportion covered at a preselected endpoint. Require a simulation coverage interval containing 90%, lower bound at least 87% and no deterioration in held-out log loss. Do not declare reliable conditional coverage from 13 quarters.

## R7 · How often does temporal inference give false confidence?

**Hypothesis and comparators.** Resampling calendar blocks will improve coverage relative to loan-only inference under shared shocks. Compare E12 loan sandwich, HAC, overlapping blocks and non-overlapping annual subsets.

**Clock A, S for aggregate replay and H for simulation.** Estimate prevalence, recurrence and vintage composition only on development data. Tune simulation settings on validation. Generate at least 2,000 independent synthetic panels per design with common latent shocks, overlapping annual labels, prepayment and observed attrition. Force known null, positive and negative mean loss differences. Keep E11 predictions frozen in archival replay. No recalibration on test outcomes.

**Decision.** Primary endpoint is empirical 95% confidence interval coverage. Report type I error, power, interval length and Monte Carlo binomial intervals. Require coverage of 93–97% and false rejection at most 7% in each prespecified null regime before using a procedure for confirmation. Test E12 equivalence at both margin boundaries. Failure leads to descriptive reporting and a longer observation plan.

## R8 · Do interactions add value beyond interpretable curvature?

**Hypothesis and comparators.** Constrained interactions improve Brier over the E11 spline at matched calibration cost. Compare linear logistic, spline, EBM and a single constrained tree family selected in validation. Assess a Gaussian spatial effect only after geographic controls.

**Clock A, M.** Freeze E04 loan selection and ten inputs. Rebuild historical out-of-fold scores by date. Give every candidate frozen and rolling-intercept arms. Apply the same censoring and eligibility rules, retain missingness indicators available at prediction and report disjoint borrowers. Hold the SHAP background sample to training and test changes under alternate backgrounds.

**Decision.** Apply P to paired Brier and report the interaction between model family and updating. Check log loss, AUC, Gini, average precision, ECE, subgroup calibration and permutation rank changes. Require zero violations of prespecified monotonic directions over supported profiles, no loss of E10 calibration controls and a recorded latency and memory budget. Prefer the simpler model when equivalence is established.

## R9 · Is geographic information sufficient to identify an insurance channel?

**Hypothesis and comparators.** Hazard intensity and coverage gaps improve regional loss forecasts beyond regional house prices. Start with a data feasibility audit and synthetic stress scenarios. Compare observable location effects, a spatial hierarchical model and bounded uninsured collateral shocks.

**Clock A for PD and B for recovery, H.** Require lawful geocoding, historical hazard maps, insurance terms, event dates and collateral valuations as released. Do not infer homeowner coverage from mortgage insurance. Keep entire regions and disaster events out of training. Predict 12-month default and separately 36-month severity. Treat interrupted servicing as potential informative censoring. Calibrate regional intercepts on earlier unaffected data and evaluate event-specific residuals.

**Decision.** Require a documented resolution and rights assessment for every link. Use paired regional-event blocks and P on PD Brier if independent events suffice. Report linkage bias, severity MAE, concentration and double counting against house-price stresses. Without verified coverage or event support, retain scenarios as illustrative ranges only.

## R10 · Can new architectures and reporting controls justify their operational cost?

**Hypothesis and comparators.** Separate safety from accuracy. Compare the E09 generator with deterministic metric rendering and release checks. Independently compare TabPFN on a common small sample and a dated graph model against E04 logistic and spline plus simple seller and region effects.

**Clock A, S for text controls and H for architectures.** For reporting, develop templates on synthetic trusted values, validate on independent formats and lock a new adversarial set before testing. Fixtures have no censoring. For PD, construct dated edges, prevent future neighbours, check weight provenance and pretraining overlap, and exclude restricted text. Use mature labels, track unknown exits and calibrate each candidate on validation only.

**Decision.** Require zero invalid releases and zero blocked valid controls on the frozen safety suite. Report exact binomial uncertainty and paired discordance counts with McNemar’s test when supported. Require independent analyst adjudication before claims of human benefit. Apply P to architecture Brier, report PR-AUC, calibration, subgroup impact and inference cost. Missing permissions, untraceable weights or future edges stop the corresponding comparison.
