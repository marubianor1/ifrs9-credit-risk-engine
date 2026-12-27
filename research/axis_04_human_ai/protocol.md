# When should a reviewer verify a mortgage risk estimate?

**Axis 4 · Protocol version 1 · Proposed simulation only · December 2026**

## Question and estimand

Under what combinations of reviewer accuracy, shared mistakes and review cost does targeted verification reduce expected decision loss compared with automatic action or random review? The unit is a loan at a quarterly forecast origin. Action 1 means a hypothetical early-warning intervention and action 0 means no intervention. Neither changes contractual terms, staging or ECL.

[E09](../../docs/e09_report.md) measured the errors entering a queue. This simulation asks whether a second decision signal could change the action enough to justify its cost. The primary contrast is verification minus AI-only mean loss at 5% capacity. The second comparison uses random referral at the same maximum capacity. All policy parameters below are proposed assumptions in dimensionless units. No human performance data or simulation results are available.

## Information boundary

1. Verify [E11 inputs](../../reports/e11/input.json) and [E12](../../reports/e12/input.json) against their source hashes before use. The public CSVs lack individual predictions. In the future simulation reuse the in-memory [E12 replay](../experiments/e12.py) of the E11 3% whole-loan panel. No additional fit, threshold tuning or alternative loans are permitted outside that replay. Stop if the authorised sources are unavailable or the archived quarterly losses disagree beyond E12 tolerance.
2. Require 101,435 unique loan–origin pairs, 10,917 loans and 13 quarterly origins from March 2022 to March 2025. Only historical labels with observation plus 12 months at or before the scoring origin can enter calibration. Include evaluation rows only if their own 12-month label matured by March 2026. No synthetic imputation of outcomes.
3. Split the replay immediately. The policy input contains a local opaque key, origin and three E11 probabilities only. Use rolling spline intercept (A), frozen logistic (B) and frozen spline (C). Seal targets and all replay losses in a separate evaluator. Do not supply default flags, future dates, losses or class prevalence to the policy. At each origin finalise all actions before joining the key to the evaluation outcome. Never update policies using test outcomes.
4. Use DuckDB with one thread and 512 MB, project only required Parquet fields and process simulations one origin and draw at a time. Never export keys, predictions or decisions at individual level. This is a retrospective evaluation on previously inspected data.

## Simulated behaviour and loss

Set false-positive cost to 1 and false-negative cost to 20. For probability p act if p is at least t = 1/21. For a binary outcome y, action a and review indicator r, use loss

    L = 20 y (1 − a) + (1 − y) a + c r.

Use review cost c = 0.02. Treat every request for a second opinion as a review, even if the action stays unchanged. The intervention is a classification proxy with no assumed causal effect on default.

Generate a synthetic reviewer probability H as follows. Clip A and B to [0.000001, 0.999999] before taking logits. Define H as the inverse logit of the weighted mean w logit(A) + (1 − w) logit(B) plus b + s Z. Draw Z from a standard normal independently per snapshot and replication. The central setting uses w = 0, b = 0 and s = 0.5. B is a proxy for unaided judgment. Both predictors were trained on related data, so even zero additional reliance can leave correlated errors. Positive w represents shared reliance on the AI signal. It cannot identify actual trust. Compare unaided human-only decisions using w = 0 throughout.

## Five policies

For each origin with n eligible snapshots let K be floor(0.05 n). Break ties by seeded ranks before observing outcomes. Use the same latent reviewer draws across policies. Apply the same action threshold to the selected probability.

|Policy|Routing and decision|Review cost|
|---|---|---|
|Human-only|Use unaided H for all cases. This unconstrained benchmark exceeds the operational budget.|Every case|
|AI-only|Use A for every case.|None|
|Fixed-capacity referral|Draw K cases uniformly without replacement. Substitute H for A on those cases.|K reviews|
|Confidence-based delegation|Select K smallest absolute distances between A and t. Substitute H on those cases.|K reviews|
|Verification-based policy|Select cases where A and B imply different actions, ordered by descending absolute probability gap, up to K. Request H and use the arithmetic mean of A and H. Keep A elsewhere.|Actual requests|

The verification screen compares two machine forecasts already available at the origin. Only selected cases access H. As a routing diagnostic, measure error concentration under C(1 − C) to connect with E09. Quarterly budgets and model choice differ from E09’s pooled exercise. Its 42.57% figure is not a simulation target.

## Analysis and checks

Use seed 20261222 and 200 paired replications. Sort by origin and local key before drawing independently seeded tie ranks, random queues and noise. Vary one assumption at a time over capacities 1%, 5% and 10%, costs 0, 0.02 and 0.10, w in 0, 0.5 and 1, b in −0.5, 0 and 0.5, and s in 0, 0.5 and 1. Explore false-negative costs 5 and 50 using the corresponding threshold 1/(1 + cost). These are sensitivity scenarios, not empirical estimates.

Report snapshot-weighted mean loss and paired differences, missed positives, false alarms, referral rate, overrides, error captured, retained Brier and cost per corrected action. Mark undefined denominators as unavailable. Show mean loss by quarter and the break-even review cost against AI-only, equal to gross loss reduction divided by referral rate. Separate Monte Carlo standard errors from loan-clustered intervals on draw-averaged differences and E12-style moving blocks of 2, 3 and 4 quarters. Preserve origin sizes. Thirteen overlapping quarters limit generalisation.

Require action invariance to label permutation, identical draws on rerun, unique keys, capacity compliance, no review at zero budget for constrained policies and agreement with AI-only when H equals A and review is free. Verify that increasing review cost alone cannot change actions. Record input, code, versioned config and aggregate output SHA-256 digests, seed and package versions. Store runtime separately. Stop on any failed invariant.

Treat verification as promising only if the primary paired mean loss is lower than both comparators with upper 95% limits below zero under loan clustering and every temporal block length. Report reversals across assumptions and inconclusive comparisons. Even a favourable result supports only a participant-study hypothesis. Obtain ethics approval before any recruitment or human-subject data collection.
