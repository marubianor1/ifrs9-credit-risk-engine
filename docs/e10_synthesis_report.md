# E10 | Integrated model risk, validation gates and research synthesis

22 December 2026 · Evidence through 06544c6 · **E08 remains conditional and blocked**

## 1. Research question

**How can statistical learning and trustworthy artificial intelligence improve the accuracy, robustness, interpretability and reliability of IFRS 9 credit risk models under changing economic conditions?**

The strongest evidence supports additive nonlinear models as PD challengers, explicit treatment of competing events and independent tests of target construction. A lower prediction error on one test set does not establish reliable portfolio losses. Across 11 studies, the principal risks arose from changing base rates, uncertain outcome attribution, incomplete follow-up and failure to withhold unsupported narratives.

## 2. Literature and evidence base

This synthesis uses the literature already reviewed in [E01](methodology.md), [E04](e04_report.md), [E05](e05_report.md) and [E09](e09_report.md). Their respective distinctions between calibration and ranking, flexibility and interpretability, competing events and censoring, and selective risk and coverage motivate separate checks. The empirical evidence comes exclusively from repository outputs. No external endorsement, publication or regulatory acceptance is implied.

## 3. Working hypotheses

1. Additive curvature can improve probability scores without sacrificing stable feature rankings.
2. Episode boundaries, event definitions and observation windows can materially change apparent calibration with frozen forecasts.
3. Accurate average predictions, plausible stress ordering and safe reporting are separate properties requiring separate evidence.

These hypotheses organize already inspected results. They require prospective confirmation.

## 4. Data and scope

The [synthesis matrix](../reports/e10/experiment_synthesis_matrix.csv) covers E01, E02, E03, E03B–D, E04–E07 and E09. E01 uses its actual report path, docs/methodology.md. E08 has no completed experiment or manifest and receives no invented row. Freddie Mac mortgage observations recur across studies. E06 also uses a single transformed FRED extract. Individual loans, quarterly snapshots, default episodes, matched chains and forecast origins are distinct units. Sample sizes must never be summed across studies.

## 5. Design and provenance

E10 reads the reports, checks all 11 manifest fingerprints and verifies the outputs listed by nine upstream manifests. E01 and E02 recorded input hashes only. Their four aggregate CSVs are pinned at the E10 snapshot, so their original output provenance is weaker. The [E10 manifest](../reports/e10/input.json) records every input read and both output hashes. This is aggregate replication. It does not re-estimate any model or independently reconstruct underlying loan data.

Each matrix row identifies a primary contrast and evidence file. Research questions and numerical results come from reports and CSVs. Sample descriptions, limitations and governance labels are editorial judgments tied to this revision. Confidence limits apply to the change where supplied. Blank limits mean the contrast is descriptive.

## 6. Baselines and decision vocabulary

The baseline changes with the estimand. E01–02 compare recalibration to frozen raw PD. E04 refits a logistic model on a different sample. E03 variants change the recorded outcome itself. E05 compares incidence curves and E06 compares portfolio time series. Comparing raw Brier magnitudes across those populations would be misleading.

- **REJECTED** applies to the tested promotion claim, including the primary E02 update and full-period E06 forecast superiority.
- **DIAGNOSTIC_ONLY** indicates an alternative construction or sensitivity with unresolved economic meaning.
- **CHALLENGER_PROMISING** warrants further validation. E07 applies this label to contractual EAD, not to SICR approval.
- **BLOCKED** identifies a material unresolved reliability or safety issue.

## 7. Proposed validation policy

The [versioned policy](../research/configs/e10_gates.json) proposes 25 quantitative research checks after seeing the data. They are provisional tolerances, not accounting requirements or independently validated cutoffs. The [gate register](../reports/e10/validation_gates.csv) gives the operator, threshold, observed statistic, source, evidence type and verdict for each check.

A component passes only when every listed check passes. Any failing component blocks E08. All passes would trigger independent review, never automatic financial approval. This conservative policy evaluates both existing macro approaches. If a candidate is retired, version the scope before collecting new evidence. Preserve this snapshot.

The PD and LGD O/E band of 0.90–1.10 limits aggregate relative discrepancy. The lifetime screen allows 20% deviation at each cohort checkpoint given smaller counts. The 0.02 AUROC drop and 0.005 SICR flip-share limits are proposed stress budgets. EAD requires no MAE regression across the defined cells to support a universal rule. Duplicate use and unverified narrative release have zero tolerance. A modification signal requires reconciliation before a zero fallback can be accepted. Thresholds must be tied to materiality, sampling uncertainty and review capacity before future confirmatory use.

## 8. Metrics and inference

Changes are challenger minus baseline. O/E means observed divided by predicted. Bias uses prediction minus outcome. Lower Brier, log loss, MAE and RMSE are preferable. E01–04 intervals account for loan clustering where available. They do not incorporate every refit, common shock or multiple comparison. The paired Brier gate requires the upper 95% limit below zero. Other gates generally use point estimates or exact counts.

SI03 and MA05 assess evidence coverage. Thirteen quarter-end results cover only 13 of 39 requested reporting endpoints and cannot establish monthly migration validity. Zero of 25 origins carry as-released vintage identifiers. Neither finding estimates unobserved model errors. Missing files or changed evidence hashes halt generation.

## 9. Integrated results

**10 checks passed and 15 failed. All seven components remain blocked.** Two failures concern coverage. The remaining 13 concern measured criteria. Software test success and financial readiness are separate decisions.

|Component|Pass / total|Main evidence and required action|
|---|---:|---|
|PD|2/4|Spline O/E 0.422 and AUROC loss 0.0403 at 30% masking. Recalibrate on mature rolling folds and test fresh vintages.|
|Lifetime PD|1/3|Competing Brier beat naive at all checkpoints, but worst O/E was 2.849 and maximum prepayment error 11.55 pp. Validate both causes and tail support.|
|LGD|1/4|Archived O/E 0.521, 2,043 repeated uses after strict probation and 2,929 fallback cures with cost signals. Reconcile dated cash flows.|
|EAD|2/3|Contractual MAE and RMSE ratios were 0.252 and 0.496 versus balance. It matched or won 15/25 cells. Test a short-horizon challenger.|
|SICR|2/3|Exact quarterly replay and no near-doubling flips. Obtain complete monthly migration histories and independent trigger validation.|
|Macroeconomics|1/5|Vasicek and satellite RMSE ratios were 14.776 and 1.008. Ordered scenarios at 25 and 8 origins respectively. Replay release vintages with extrapolation controls.|
|AI reporting|1/3|Both valid controls passed. Only 3/8 invalid claims were flagged and all eight returned. Require signed, metric-specific blocking before display and export.|

### What the contrasts reveal

**Calibration and model choice.** [E01](methodology.md) and [E02](e02_report.md) found Brier increases of 0.000237 and 0.00002485 from two different recalibration protocols. E02 reduced mean error while worsening individual scores. [E04](e04_report.md) found a spline Brier reduction of 0.000347 (95% CI −0.000461 to −0.000234). Its slope of 1.059 passed despite aggregate overprediction. Boosting had the most stable importance ranks (0.952) and the highest Brier. Stable explanations cannot certify probability accuracy.

**Measurement and selection.** [E03](e03_report.md) found 5.35 pp less overprediction after restricting follow-up to at least 36 months. [E03B](e03b_report.md) linked 277 of 610 later positive cure assignments to shared redefault terminals. [E03C](e03c_report.md) raised matched LGD by 1.11 pp under strict three-month counting. [E03D](e03d_report.md) eliminated repeated assignments under each alternative. First consolidation reduced full-sample mean LGD by 4.75 pp yet increased matched LGD by 1.94 pp. The sign reversal makes denominator choice consequential. E03B links by probation window and E03D by terminal identity, so their effects cannot be pooled.

**Economic change and decision support.** [E05](e05_report.md) predicted 1.39% competing incidence against 3.26% observed at 36 months for 2022 entrants. One December 2020 forecast contributed 99.54% of [E06](e06_report.md) Vasicek squared error. [E07](e07_report.md) found balance superior in all ten short-horizon MAE cells. [E09](e09_report.md) concentrated 42.57% of squared error in a 5% spline review queue, but did not measure analyst improvements. The offline two-template rule withheld eight invalid cases. It has no authority over deployed reports.

## 10. Limitations and unresolved dependencies

These retrospective studies reuse overlapping histories and selected test periods. The tests are neither independent votes nor a composite measure of expected financial impact. No study validates the entire discounted loss path. The [original audit](research_audit.md) also identified curve/reporting date alignment and unrestricted episode lookup concerns. No amount of component success alone establishes ledger reconciliation, appropriate scenario weights or Stage 3 cash-flow timing.

## 11. Conclusions and three provisional working paper directions

The following are proposed research directions. They are not publication claims.

|Provisional paper|Verified foundation|Next study needed|
|---|---|---|
|1. Probability calibration and interpretable learning under temporal shift|E01, E02, E04 and E09 masking. Better spline scores coexist with poor aggregate calibration.|Freeze candidate selection and compare recalibration, paired losses and explanation stability across new origins and missingness regimes.|
|2. Outcome measurement in mortgage workouts and competing exits|E03, E03B–D and E05. Matched target changes and prepayment errors expose sensitivity to event definitions.|Use independently dated transaction evidence, identical entry keys and explicit competing exits to separate measurement effects from selection.|
|3. Forecast robustness and human oversight in credit risk decisions|E06, E07 and E09. Extreme macro extrapolation, flat staging regions and missed narrative errors identify control weaknesses.|Test vintage-aware stress rules, continuous monthly staging, review costs and signed numerical controls in a blinded analyst study.|

Before E08, freeze one coherent candidate stack and revised economic tolerances, resolve the failed controls, rerun on independent evidence and obtain documented review. Then evaluate reporting-date alignment, stage reconciliation, discounted realized losses and scenario aggregation under a separate authorization. No model or output was promoted.

## 12. Reproduction

Use Python 3.11, the Poetry lockfile and the tracked evidence snapshot. The deterministic generator performs no random draws. It needs no raw loan files, network calls or model training.

```bash
poetry run python -m research.experiments.e10
shasum -a 256 reports/e10/* > /tmp/e10.sha
poetry run python research/experiments/e10.py
shasum -a 256 -c /tmp/e10.sha
poetry run python -m pytest -q
poetry run ruff check
```
