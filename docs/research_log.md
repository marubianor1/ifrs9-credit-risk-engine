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
