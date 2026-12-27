# E01 | Does logistic recalibration transfer across time?

**Status** Completed retrospective diagnostic, 22 December 2026. The archived aggregate scores were visible before the analysis. This is exploratory evidence.

## Question, literature and hypothesis

Does a validation-period logistic update improve 12-month behavioural PD accuracy in the later portfolio? Following the [calibration and cluster inference notes](../research/literature/README.md), distinguish ranking, probability accuracy and average bias. The working hypothesis of improvement requires a negative mean paired Brier difference.

## Dataset and design

Freddie Mac quarterly behavioural observations from the frozen run pd_behavioural_qe_v1. The raw WoE logistic scorecard was trained on 2012–18 snapshots. The challenger applies a logistic update to the clipped raw logit using 2019–21 validation (intercept −0.38511, slope 0.61988). Evaluate both as stored on identical OOT snapshots from March 2022 to March 2025. No OOT refitting. Equal observation weights target the average servicing snapshot. A positive is a default within the next twelve months. Multiple positives may reflect the same event.

## Estimand and uncertainty

For each snapshot define d = (calibrated − outcome)² − (raw − outcome)². Report the mean D, both Brier scores and average predicted and observed rates. For G loans and N snapshots, compute variance as G/(G−1) times the sum over loans of squared within-loan sums of (d−D), divided by N². Report D ± 1.96 standard errors. Recompute clusters across years for the pooled estimate. Annual comparisons are descriptive. The analysis is deterministic and uses no random draws.

## Results and decision

[Machine-readable results](../reports/e01/results.csv) reproduce both archived pooled Brier scores to ten decimal places. Among 362,695 loans and 3,384,069 snapshots, 20,527 labels were positive. Raw Brier was 0.00588337 and updated Brier 0.00612062. D was +0.00023725 (conditional 95% interval +0.00022644 to +0.00024807). Each year had a positive difference. Archived AUROC was 0.7988 for both, consistent with a positive monotone transformation.

![Observed and forecast rates](../reports/e01/rates.svg)

The raw model underpredicted by 13.50 basis points on average. The update overpredicted by 121.32 basis points, equivalent to about 121 excess predicted positive labels per 10,000 snapshots. This is a frequency discrepancy. Converting it to dollars requires joint exposure, severity, timing and stage data. Reject promotion of the update and retain raw as a comparator only.

## Limitations

The interval conditions on fitted models and the observed economic path, assuming independent loans. It excludes parameter refitting, shared shocks and future scenario uncertainty. Overlapping outcome windows at fitting boundaries, survivor selection, prior OOT inspection and partial 2025 coverage limit interpretation. Neither causal attribution to the pandemic nor prospective performance follows. E02 must purge unavailable outcomes and reserve fresh data for confirmation.

## Reproduction

From the repository root with Python 3.11 and Poetry, run the following.

```bash
poetry install
poetry run python -m pytest -q tests/unit/test_research_e01.py
poetry run python -m research.experiments.e01
git diff -- reports/e01
```

Tests use synthetic data. Empirical replication requires the local Parquet identified in [input.json](../reports/e01/input.json). Compare its SHA-256 before interpreting differences. For a fresh reconstruction after building Gold and targets in a separate workspace with authorised data, use the historical configuration and commands below. A different source release or build can change the hash. Record it as a separate replication.

```bash
poetry run ifrs9 build-development-sample --population behavioural --snapshot-frequency quarter_end
poetry run ifrs9 train-scorecard --population behavioural --run-id behavioural_qe_v1
poetry run ifrs9 build-pd --scorecard-run behavioural_qe_v1 --run-id pd_behavioural_qe_v1
```
