# Twelve-week research agenda

Priority follows validity risk first, then doctoral evidence per unit of effort. Each row depends on the preceding controls relevant to its inputs. Weeks are work estimates. E01 and the retrospective [E02 calibration study](e02_report.md) are complete. The [E03 retrospective diagnostic](e03_report.md) is complete with analytical loan-clustered intervals. Upstream feature audits and independent cash-flow reconstruction remain open.

|Week|Study and effort|Question and reviewable output|
|---|---|---|
|1|E01 medium|Does calibration transfer? Paired score table and temporal figure.|
|2|E02 high|Can every feature and outcome be known at fit time? Purged fold manifest, censoring tests and loan overlap counts.|
|3|E02 high|Does recalibration survive rolling origins? Compare raw, intercept and slope updates, reliability curves, PSI and unseen loans.|
|4|E03 high|Which recovery cohorts are mature? Discounted waterfall, missing resolutions and selection bounds.|
|5|E03 high|Where does LGD fail? Cure and severity errors by vintage, bootstrap O/E and release decision.|
|6|E04 high|Does flexibility pay? Compare logistic, GAM, boosting and forest on E02 folds with runtime and memory.|
|7|E04 medium|Are explanations stable? Grouped permutation, ALE, local SHAP and segment errors across folds.|
|8|E05 high|Does survival modelling improve lifetime PD? Competing exits, time-dependent calibration and tail support.|
|9|E06 high|Do vintage-aware satellite forecasts beat Vasicek? Rolling errors, baseline, upside, downside and extreme paths.|
|10|E07 medium|Do amortisation and SICR remain stable? Horizon errors, transitions, cure and threshold sensitivities.|
|11|E08 high|Conditional on component approval, reconcile scenario losses and realized discounted losses. Use synthetic controls if blocked.|
|12|E09 medium|Can uncertainty guide review? Missingness and outlier stress, referral coverage/error curves, numerical narrative checks and replication package.|

Defer Bayesian pooling until sparse segments justify priors. Require coverage diagnostics under temporal shift before considering conformal intervals.
