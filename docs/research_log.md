# Research log

## 2026-12-22

- Inspected local history through 1c00903, pipeline and stored runs. Separated application sample metadata from behavioural predictions. Reconciled stage and scenario totals. Recorded open date, maturity and LGD issues in the audit.
- Completed E01 using frozen OOT scores. Selected a paired loan-cluster variance estimator to accommodate repeated quarterly snapshots without resampling millions of rows. Brier increased by 0.00023725. Withheld promotion. No financial model or deployment artifact changed.
- Repeated E01 and matched checksums for all three outputs. Ran the full suite (162 passed). Added the weekly agenda and thematic alignment matrix. E02–E09 remain proposed. No new model fit is in progress.

### E02 | Retrospective rolling origins

- Verified clean research branch at f4be08d, E01 source hash, 162 baseline tests and research lint. Defined the primary contrast before running the rolling analysis.
- Compared eight strategies at 13 quarterly origins with a 12-month maturity rule. The rolling 12-month intercept raised pooled Brier by 0.00002485 versus raw despite closer mean agreement. Its direction reversed on 633,142 calibration-disjoint snapshots. No promotion. See the [study](e02_report.md).
- Matched SHA-256 checksums on all five outputs across two executions. Full suite passed (166 tests, 14 warnings) and repository Ruff passed. Upstream training chronology and prospective validation remain open.

### E03 | Recovery maturity and resolution selection

- Started from clean 63f7ea0. Inspected the episode SQL, signed cash flows, cure fallback, archived LGD mixture and demonstration decision. Reconciled frozen OOT counts and loss metrics.
- Completed the [E03 retrospective diagnostic](e03_report.md). A 36-month follow-up restriction reduced bias by 5.35 pp while MAE and RMSE rose. No OOT default reached 60 months. Cure severity contributed +19.16 pp to full resolved bias. The all-episode upper bound was 23.97% against 38.33% predicted.
- Flagged later terminals on 610 of 634 positive-loss cures for source reconciliation. No model fit, promotion or ECL integration.
- Two executions took 0.189 and 0.182 seconds and matched SHA-256 checksums for all five exports. Ruff passed and the full suite passed (170 tests, 14 warnings).

### E03B | Cure target integrity and cash-flow attribution

- Verified clean ff62352 and traced cure streaks, terminal selection, cash-flow attribution and fallback. Reconciled the episode archive with 15 Silver performance partitions. Across 6,439 OOT cures only two of the three months ending at cure met non-default criteria. The historical row number includes the default row.
- Of 610 later positive cure assignments, 277 share a terminal with a subsequent default. None of the 5,804 fallback zeros had an explicit reported loss amount. Monthly modification costs occurred in 2,929. See [E03B](e03b_report.md) for attribution limits.
- Truncation lowered resolved OOT mean LGD by 7.45 pp. The 12-month consolidation proxy lowered matched-chain LGD by 4.60 pp versus archived. No target overwrite, model change or ECL integration. Recommend an isolated probation replay.
- Runs took 1.139 and 1.151 seconds. Five SHA-256 checksums matched. Ruff passed. Full suite passed with 174 tests and 14 warnings.

### E03C | Default episode reconstruction and cure probation

- Started from clean 074d1ce. Traced the default-row offset in the historical SQL and independently replayed 15 Silver partitions. Verified all 31,685 archived entries, cure and terminal dates, resolution types, OOT membership and bounded targets.
- [Strict three-month probation](e03c_report.md) reduced episodes by 788 and repeated terminal assignments by 305 across all splits. Mean LGD rose 1.11 pp on 4,427 common OOT entries (loan-clustered 95% CI 0.81 to 1.42 pp). Longer rules reduced observed redefaults while increasing censoring.
- Two runs took 3.464 and 3.306 seconds. All four SHA-256 checksums matched. Verified the SVG, manifest hashes and count identities. Ruff passed and the full suite passed with 178 tests and 14 warnings. No model, archived data or ECL change.

### E03D | Unique terminal attribution

- Replayed 30,897 strict three-month episodes. All three alternatives removed 2,043 excess uses. First consolidation changed mean LGD by +1.94 pp on 6,464 common entries. See [E03D](e03d_report.md).
- Five file hashes matched (3.563 and 3.590 seconds). Ruff passed, 180 tests passed with 16 warnings. No production integration.

### E04 | Statistical learning and explanation stability

- Trained three diagnostic models on 191,062 mature observations. Spline logistic reduced Brier by 0.000347 on 101,435 retrospective OOT snapshots but still overpredicted. Boosting had the highest rank stability. See [E04](e04_report.md).
- Five hashes matched (21.188 and 20.620 seconds). Ruff passed. 183 tests passed with 16 warnings. No model promotion.

### E06 | Expanding macro forecasts

- Refit the mean, Vasicek and satellite models at 25 origins using mature targets and a 90-day macro delay proxy. Normalized timestamp units before as-of alignment. The mean had lowest RMSE. December 2020 accounted for 99.54% of Vasicek squared error. [E06](e06_report.md) documents revision and extrapolation risk.
- Four checksums matched (0.341 and 0.312 seconds). Ruff passed. 186 tests passed with 16 warnings including two pandas future warnings from synthetic E03D fixtures. No model or ECL changes.

### E05 | Competing risks

- Compared three curves through 36 months on 8,015 mature entrants. Competing incidence was 1.207% versus 2.165% observed. [E05](e05_report.md) documents the 2022 shortfall.
- Four hashes matched (1.775 and 2.103 seconds). Ruff passed. 189 tests passed with 16 warnings. No lifetime extrapolation or ECL integration.

### E07 | EAD and SICR robustness

- Contractual MAE won 15 of 25 horizon–LTV cells. Current balance won all ten through six months. Replayed archived stages exactly on 682,597 sampled quarter-end rows. See [E07](e07_report.md).
- Four checksums matched (1.225 and 1.211 seconds). Ruff passed, 192 tests passed with 16 warnings. No staging or exposure changes.

### E09 | Perturbations, review and narrative safeguards

- Reproduced both clean E04 baselines. Spline AUROC fell to 0.7996 under 30% masking. At 5% clean referral the variance proxy captured 42.57% of squared error. No analyst performance was assumed.
- Existing generation warned on three of eight invalid claims and returned all eight. A research-only two-template rule withheld all eight. [E09](e09_report.md) records the unresolved display and export risk.
- Five hashes matched (8.363 and 7.503 seconds). Ruff passed. 195 tests passed with 16 warnings. No production or ECL changes.

### E10 | Integrated validation gates and research synthesis

- Read 11 studies through 06544c6, using methodology.md for E01. E08 remains conditional. Verified nine output manifests and pinned the four E01/E02 CSVs separately. Created a [research synthesis](e10_synthesis_report.md) and three provisional paper directions.
- Proposed 25 retrospective checks. Ten passed and 15 failed, including two evidence coverage gaps. Every component has an open issue. E08 remains blocked for approval review.
- A draft comparison crossed a formatting and label edit. After freezing code and config, both CLI runs and two isolated replays produced identical hashes for all three outputs. Ruff passed and 199 tests passed with 16 warnings. No financial or data artifacts were changed.

### E11 | Rolling recalibration of interpretable nonlinear PD models

- Fixed the local protocol before evaluation on 04b6b04. Reproduced E04 frozen baselines and used maturity-purged historical scores across 13 retrospective origins.
- Rolling intercept versus frozen spline reduced Brier by 0.000275 and log loss by 0.003611. Both membership groups improved. The Brier contrast between groups remained inconclusive. See the [study](e11_report.md) and [working paper outline](working_paper_1_outline.md).
- After a Ruff generator-expression fix, both runs matched all five SHA-256 hashes (8.672 and 8.106 seconds). Ruff passed and 203 tests passed with 16 warnings. E08 remains blocked.

### E12 | Multi-period PD backtesting, temporal dependence and equivalence

- Replayed E11 at f26a7f3 and matched quarterly losses and archived paired intervals. Recorded the existing [methodological review](adsfcr_gap_analysis.md) alongside an independent [E12 implementation and report](e12_report.md).
- All 18 moving-block intervals against frozen references excluded zero. For rolling intercept versus frozen spline the HAC estimates correspond to 5.99 effective Brier origins and 5.31 log loss origins. Both approximate TOST checks supported equivalence to rolling Platt under research margins. Only 13 retrospective quarters were available.
- Two runs matched all five SHA-256 hashes (7.870 and 6.913 seconds). Ruff passed. 211 tests passed with 16 warnings. E08 remains blocked.

### E13 | Survival-based LGD and cure calibration

- [E13](e13_report.md) replayed strict probation and latest terminal ownership. Survival MAE improved by 0.0581 and 0.0678 against recorded mature and immature targets. Excluding fallback zeros reversed both comparisons. Diagnostic only.
- All four hashes matched across 4.193 and 3.872 second runs. Ruff passed and 215 tests passed with 16 warnings.

### E14 | Vasicek asset correlation and extreme forecast error

- [E14](e14_report.md) matched E06 across 25 origins. Unemployment change contributed −24.157 of the December 2020 forecast factor of −24.526. Changing correlation with full refitting left raw forecasts invariant. Best capped RMSE was 136.40 bp versus 134.62 bp for the historical mean.
- Four hashes matched across 0.424 and 0.409 second runs. Ruff passed and 219 tests passed with 16 warnings. E08 remains blocked.

### E15 | Supervised macro index and predictor support

- [E15](e15_report.md) reproduced 75 E06/E14 base forecasts. Ridge and dynamic forecasts exceeded 99% in December 2020. The fallback flagged 16 of 25 origins and forecast 0.6112% that December. Pooled RMSE was 134.6054 bp versus 134.6209 bp for history. Directional accuracy fell from 64% to 52%.
- All six methods satisfied weak ordering. The fallback had 23 strictly ordered quarters. Retain diagnostic status given limited history, revised FRED data and mixed regime results.
- All five hashes matched across 0.441 and 0.506 second runs. Ruff passed and 224 tests passed with 16 warnings. No integration into ECL.

### Working Paper 1 | Probability calibration and interpretable learning under temporal shift

- Prepared the [manuscript](working_paper_1_draft.md), [LaTeX source](../papers/wp1/working_paper_1.tex), APA references and [14-page article](../papers/wp1/working_paper_1.pdf) from E01, E02, E04, E09, E11 and E12 at 28b2641. E01 uses methodology.md. E08 remains blocked.
- Checked 28 aggregate source files against the new checksum list. E04, E09, E11 and E12 also matched their archived output digests. E01 and E02 have input provenance only. No empirical reruns or model changes.
- Verified a clean pdfLaTeX and BibTeX build with six vector figures. Ruff passed and 224 tests passed with 16 warnings.

## E16 — Recovery cash-flow identification and LGD target reconstruction

[Report](e16_report.md) · [Evidence](../reports/e16/input.json). Strict three-month replay retained 11,667 unique terminal assignments. Only 80 of 2,343 mature resolved OOT entries had reported loss and complete recovery fields. Mean LGD bounds were 0.78–97.37%. The month-24 MAE change reversed from −0.76 percentage points under recorded targets with open cases set to zero to +0.17 under uniform zero completion of unsupported amounts. Seek settlement evidence before model replacement. No ECL integration. Two runs matched across five files, 228 tests passed and Ruff passed.

## Working Paper 2 · December 2026

[Draft](working_paper_2_draft.md) and [PDF](../papers/wp2/working_paper_2.pdf). E03 through E03D, E05, E13 and E16 connect cure timing and competing exits to the limits of recovery evidence. Only 80 of 2,343 mature resolved entries meet the support rule. E08 remains blocked. Clean pdfLaTeX and BibTeX builds matched byte for byte with no final warnings. Source checksums verified, 228 tests passed with 16 warnings and Ruff passed.

## Working Paper 3 · December 2026

[Draft](working_paper_3_draft.md) and [PDF](../papers/wp3/working_paper_3.pdf). E06, E07, E09, E14 and E15 examine extrapolation, scenario sensitivity, staging and human review. E08 remains blocked. Replaced literal Phi and plus-minus symbols with LaTeX math commands and updated only the TeX digest. All 38 entries passed `shasum -a 256 -c papers/wp3/sources.sha256`. Two clean pdfLaTeX and BibTeX builds yielded identical 11-page PDFs with zero final warnings. All 228 tests passed with 16 warnings and Ruff passed.

## Phase 2 · Axis 4 simulated delegation and doctoral research briefs

The [protocol](../research/axis_04_human_ai/protocol.md) was fixed at cdb1beb. The [simulation](../research/axis_04_human_ai/run_simulation.py) used E12's verified E11 replay of 101,435 mature snapshots on 10,917 loans across 13 quarters, with 200 paired draws per scenario. Policies saw only current forecasts and seeded random inputs. No participant observations were collected. Reviewer bias, noise and reliance are simulated assumptions. Ethics approval is required before any human-participant study.

[Quarterly and pooled results](../reports/axis_04_human_ai/policy_comparison.csv) and [figure](../reports/axis_04_human_ai/axis_04_delegation_tradeoffs.svg). At a 5% quarterly limit, missed positives cost 20 units, false alarms one and reviews 0.02. Verification escalated 4.06% of cases. Mean missed positives fell from 427 to 371.315 relative to AI-only but false alarms rose from 1,180 to 3,608.96. Verification minus AI-only cost per snapshot was +0.013779 (loan-clustered 95% interval [0.009495, 0.018063], paired Monte Carlo SE 0.000054). Against random referral the difference was +0.009513 [0.005489, 0.013537]. All 2-, 3- and 4-quarter block intervals also lay above zero for both comparisons. The protocol's improvement criterion failed.

Across the [sensitivity grid](../reports/axis_04_human_ai/sensitivity_grid.csv) verification cost more than AI-only in every setting, including free review. It slightly undercut random referral at full shared reliance and separately at a missed-positive cost of five. The logistic proxy and AI share training evidence. A synthetic override is not evidence of actual analyst ability. The frozen-spline variance diagnostic captured 44.04% of squared error with quarterly budgets, distinct from E09's pooled allocation. The 13 overlapping quarters limit generalisation. E08 remains blocked.

Run `poetry run python research/axis_04_human_ai/run_simulation.py` from the repository root with authorised inputs. Two runs matched on all four files including the [manifest](../reports/axis_04_human_ai/input.json). Verify with `shasum -a 256 -c research/axis_04_human_ai/sources.sha256`. Tests passed (232 with 16 warnings) and Ruff passed.

Application materials include [UTS](research_brief_uts_alice_dong.md), [Flinders](research_brief_flinders_matthew_stephenson.md) and a [DFCRC extension note](research_brief_dfcrc_tokenisation_note.md). They describe independent proposals.

## Research Portfolio · Streamlit integration

Added six read-only pages under [Research Portfolio](../app/streamlit_app.py) alongside the existing eleven core pages. The [cached loader](../app/services/research.py) accepts named aggregate reports, the public literature matrix and compiled papers. Missing resources produce local notices. Research views do not access individual records or run estimation, simulation or ECL. The 16 numbered study slots include blocked E08. E03B–D remain linked diagnostics. E10 decisions retain their historical scope and subsequent research labels confer no approval.

Headless Streamlit AppTest navigated from the cloud-demo entrypoint to all six views, including all three PDF download controls. Checked study and governance filters, E13 sample switching, support filtering and Axis 4 scenario selection. All six views also rendered against an empty artifact directory. No server was started. The full suite passed 242 tests with 16 warnings. Ruff passed.
