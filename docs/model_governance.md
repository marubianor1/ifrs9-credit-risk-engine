# Research model governance

## Model register and decision record

|Candidate and use|Evidence|Decision and principal risk|
|---|---|---|
|Behavioural WoE logistic, quarterly servicing|E01, 2012–18 fit|Reference only. Underestimates aggregate OOT risk.|
|Validation logistic update|E01 paired Brier|Hold. Material mean drift despite stable ranking.|
|Rating hazards and Vasicek PD|Historical diagnostics|Hold. Refit with dated vintages and competing exits.|
|Cure plus severity v1_2|OOT O/E 0.521|Legacy demo only. No new ECL integration.|
|Contractual EAD and SICR rules|Archived horizon and stage outputs|Provisional. Validate amortisation, origination and migration.|
|March 2025 ECL|Arithmetic reconciliation|Demo only. Date alignment and loss backtesting open.|

## Proposed gates for future research releases

1. Record data rights, release, hashes, code commit, lockfile, parameters, random seeds where applicable, observation unit and intended users. Fail on duplicate keys, unavailable features or immature fit outcomes. Retain exclusions and loan overlap by fold.
2. Freeze challenger, primary score, economic tolerance and monitoring thresholds before testing. Use validation for selection. Report paired uncertainty, calibration by grade, segment error, time stability and computational cost. Keep final holdout sealed until the decision rule is fixed.
3. Monitor quarterly using frozen training bins, missingness and PSI (sum of share differences times log share ratios with documented zero handling). Review drift alongside mature O/E and slope. Investigate sparse cells before attribution. No automatic retraining.
4. Require independent review of scenario chronology, stage totals, cash flows, sensitivity and realized losses. Block promotion on missing evidence or unresolved breaches. Record reviewer, rationale, limitations and rollback version. These are review rules, not an automated deployment gate.
5. Permit only aggregate, disclosure-reviewed narrative inputs. Verify numerical statements against saved tables and route discrepancies to human review. Generated text has no authority to change estimates.
