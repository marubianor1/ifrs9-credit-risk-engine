# Financial Risk Modelling and Trustworthy Artificial Intelligence Research Framework

**Mario Andres Rubiano Rojas · Brisbane, Australia**

How can statistical learning, probabilistic reasoning, and trustworthy artificial intelligence improve financial risk modelling and decision-making under uncertainty?

The IFRS 9 portfolio supplies a common test case. Each axis changes the question asked of the evidence. Experiment identifiers, evaluation samples and outcome definitions remain attached to the original study. The [application matrix](research_alignment.md) changes the emphasis for each audience without creating new implementations.

## Evidence map

|Axis|Existing evidence and working papers|What remains open|
|---|---|---|
|1. Statistical learning and financial risk|[E01](methodology.md), [E02](e02_report.md), [E04](e04_report.md) and [E11](e11_report.md) compare discrimination and calibration in [WP1](working_paper_1_draft.md). [E05](e05_report.md), [E13](e13_report.md) and [E16](e16_report.md) connect competing exits and severity in [WP2](working_paper_2_draft.md). [E06](e06_report.md), [E07](e07_report.md), [E14](e14_report.md) and [E15](e15_report.md) evaluate forecasts, exposure and staging in [WP3](working_paper_3_draft.md).|Can improved probability scores transfer to new cohorts with observable outcomes?|
|2. Uncertainty, Bayesian methods and robustness|WP1 uses [E12](e12_report.md) for temporal blocks, effective origins and retrospective equivalence. WP2 follows [E03](e03_report.md) selection, [E03B](e03b_report.md) fallback, [E03C](e03c_report.md) probation and [E03D](e03d_report.md) attribution through E13 and E16. WP3 links [E09](e09_report.md) perturbations to E14 and E15 extrapolation diagnostics.|Separate sampling uncertainty from missing-outcome bounds. Bayesian pooling is a future hypothesis. Priors cannot replace missing settlement evidence.|
|3. Explainable AI, validation and model governance|WP1 and WP3 connect E04 model comparisons and E09 narrative controls to the [E10 gate register](../reports/e10/validation_gates.csv). WP2 demonstrates why target provenance is a prerequisite.|E04 found that explanation stability alone favoured a less accurate model. E10 recorded 10 of 25 passing gates. **E08 remains BLOCKED**. Later diagnostics do not automatically reopen it.|
|4. Human–AI collaboration and decision-making|E09 in WP3 measures error concentration. E11 and E12 in WP1 define the predictions and dependence structure for the [proposed simulation](../research/axis_04_human_ai/protocol.md).|When does verification improve a decision after accounting for review cost and shared mistakes? No analyst behaviour has been observed.|
|5. Digital finance and asset tokenisation|Extension only. WP2 supplies questions about evidence of recovery and WP3 supplies questions about verification. Neither paper contains token transactions.|Hold borrower, contractual payments and servicing constant. Compare conventional transfer with token-specific settlement under a separately documented design.|

## Shared research interfaces

|Boundary|Reusable source|Required invariant|
|---|---|---|
|Study identity|Existing research/configs and reports directories, [research log](research_log.md), [literature matrix](research/literature_matrix.csv)|Preserve experiment ID, source commit, seed, input and output hashes. Keep elapsed time separate. Record whether a claim is observed, retrospective or simulated.|
|PD panel|[E11 scoring](../research/experiments/e11.py) and [E12 replay](../research/experiments/e12.py)|One loan and origin per row. E01/E02 cover 3,384,069 full out-of-time snapshots. E11/E12 cover 101,435 snapshots on the deterministic 3% loan sample. Aggregate tables cannot recover individual decisions.|
|Workout panel|[E03C](../research/experiments/e03c.py), [E03D](../research/experiments/e03d.py), [E16](../research/experiments/e16.py)|Key by loan and default entry. Keep dated terminal ownership unique and preserve support flags. The 80 supported cases among 2,343 mature resolutions identify a selected mean.|
|Macro panel|[E15 support audit](../reports/e15/predictor_support_audit.csv)|One origin and forecast information set. A release lag cannot reconstruct revised historical vintages.|
|Inference and release|[E12 intervals](../reports/e12/block_bootstrap_cis.csv), [E09 audit](../reports/e09/narrative_guardrail_audit.csv), [E10 synthesis](e10_synthesis_report.md)|Pair strategies on identical units. Record temporal dependence separately from loan clustering. Distinguish an alert from rejection of a claim.|

Use the relevant sample configuration first. Read only necessary Parquet columns with DuckDB restricted to one thread and 512 MB. Keep private rows local. Publish aggregate tables, protocols and SHA-256 manifests. Consult the [experimental designs](research/experimental_design.md) before extending an endpoint. The [literature review](research/literature_review.md) separates IFRS 9 and AASB 9 impairment measurement from prudential IRB validation.

## Scope test for digital finance

**“Would this still make sense if asset tokenisation never happened?”** Apply this DFCRC screening question from the applicant’s notes to the mechanism being tested. Borrower PD recalibration passes unchanged into a conventional mortgage study and therefore fails the tokenisation scope test.

A candidate extension would compare the time until a token holder can use a mortgage distribution after a transfer of ownership across a smart-contract record date. Hold borrower cash flows fixed. Trace entitlement errors, settlement delays and secondary-market liquidity separately, with a conventional register as the comparator. Remove the token mechanism and test whether the proposed effect disappears. Reject the framing if ordinary registry delays fully explain it.

Scope literature on token transfer finality, smart-contract execution and redemption liquidity before specifying data requirements. Distinguish legal rights from technical settlement. A future study would need independently sourced transfer events, contract rules and timestamps. Freddie Mac servicing data contain no on-chain evidence. Assess the instrument and applicable accounting treatment individually.

## Phase 1 reproducibility

From the repository root run `shasum -a 256 -c research/axis_04_human_ai/sources.sha256` for the application materials and their evidence snapshot. Each paper also has its own source manifest. The [Curtin statement](research_statement_curtin.md) and [protocol](../research/axis_04_human_ai/protocol.md) propose a future evaluation. No participant data or simulated outcomes are included.
