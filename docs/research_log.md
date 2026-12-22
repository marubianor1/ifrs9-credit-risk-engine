# Research log

## 2026-12-22

- Inspected local history through 1c00903, pipeline and stored runs. Separated application sample metadata from behavioural predictions. Reconciled stage and scenario totals. Recorded open date, maturity and LGD issues in the audit.
- Completed E01 using frozen OOT scores. Selected a paired loan-cluster variance estimator to accommodate repeated quarterly snapshots without resampling millions of rows. Brier increased by 0.00023725. Withheld promotion. No financial model or deployment artifact changed.
- Repeated E01 and matched checksums for all three outputs. Ran the full suite (162 passed). Added the weekly agenda and thematic alignment matrix. E02–E09 remain proposed. No new model fit is in progress.

### E02 | Retrospective rolling origins

- Verified clean research branch at f4be08d, E01 source hash, 162 baseline tests and research lint. Defined the primary contrast before running the rolling analysis.
- Compared eight strategies at 13 quarterly origins with a 12-month maturity rule. The rolling 12-month intercept raised pooled Brier by 0.00002485 versus raw despite closer mean agreement. Its direction reversed on 633,142 calibration-disjoint snapshots. No promotion. See the [study](e02_report.md).
- Matched SHA-256 checksums on all five outputs across two executions. Full suite passed (166 tests, 14 warnings) and repository Ruff passed. Upstream training chronology and prospective validation remain open.
