# E16 — Recovery Cash-Flow Identification and LGD Target Reconstruction

## 1. Research question

How much of recorded mortgage loss given default (LGD) can be supported by dated amounts, and how does shortening the reporting window change the apparent accuracy of frozen lgd_v1_2 predictions?

## 2. Literature background

The R1 workout design in the research roadmap distinguishes time to resolution from evidence of recovery. [E03C](e03c_report.md) defines the probation clock, [E03D](e03d_report.md) tests terminal ownership and [E13](e13_report.md) separates censoring from fallback severity. E16 applies worst-case bounds to the bounded model target. It requires no assumption that unreported losses resemble reported ones.

## 3. Hypothesis

Earlier cutoffs reduce recorded LGD and can reverse the apparent direction of the MAE change under alternative missingness assumptions. The primary contrast is month 24 minus full recorded MAE with open outcomes assigned zero. It measures sensitivity to an accounting convention. No forecast is fitted or selected.

## 4. Dataset and assumptions

Silver Freddie Mac monthly performance is observed through March 2026. The retrospective out-of-time (OOT) period covers January 2022 to March 2025 entries. Maturity means at least 36 months from entry to administrative cutoff, including early terminal exits. Actual service limits the usable history. Requiring 36 live servicing rows would exclude early exits. Full follow-up can exceed 36 months.

Silver supplies report months for terminal balances, sale proceeds, insurance and other recoveries, costs and reported loss. It lacks a transaction ledger with receipt dates and historical versions. Reporting month proxies availability. Modification charges are a separate signal and are never added to cumulative expenses.

## 5. Experimental design

Verify the archived two-month replay against episode keys, dates, outcomes and splits. Reconstruct three consecutive clean months after default, then retain the latest eligible entry per loan and terminal month. The DuckDB join checks every episode from entry through last service, stopping before the next entry. A loss outside the inherited 60-month terminal window is counted separately. Any unmatched in-window loss or duplicate assignment stops the run.

At 12, 24 and 36 months include reports through the landmark, hide later terminals, balances, amounts and cures, and recompute resolution and severity. Latest ownership for a visible terminal depends solely on entries through its report month. Filtering owned events therefore gives the same owner as a prefix replay. Later defaults cannot acquire earlier events. Full resolution is used only to define the retrospective reference sample.

## 6. Baseline methodology

Hold the archived prediction fixed by loan and default month. E03C uses positive removal UPB if available, otherwise entry exposure. It adds signed recoveries and expenses discounted at the monthly coupon to that basis, divides by the basis and clips to [0,1]. The inherited discount horizon ends at cure for cured loans, even when the terminal posts later. Reported actual loss is evidence, never an additional cash flow. A cure with no reported loss and no nonzero component receives the inherited fallback zero. Other missing amounts can mechanically produce high severity.

## 7. Proposed methodology

Require resolution, reported actual loss and numeric sale, MI and non-MI recovery fields for a supported target. Cost treatment follows E03C, including zero for absent cost fields. A negative signed total indicates net recovery. A zero recovery, a reported zero loss and a clipped target of zero are distinct. No field proves an economic zero after all unreported costs.

For N episodes, let S be the sum of supported targets and M the unsupported count. The mean lies in [S/N, (S+M)/N] if each unsupported target is in [0,1]. Divide both endpoints by the same positive mean prediction for O/E. The supported subset mean is point identified under the recorded conventions. The full mean is partially identified. The CSV point uses the recorded convention with zero for open cases. It is one completion, with no privileged statistical status.

## 8. Evaluation metrics

Use equal episode weights. Report landmark minus full mean LGD, observed over expected (O/E), MAE and RMSE. For each statistic subtract full from landmark influence scores by loan, summing repeated episodes before computing the standard error with G/(G−1) variance correction for G loans. Use the ratio and square-root derivatives for O/E and RMSE. Intervals use ±1.96 standard errors conditional on the inspected cohort and predictions.

The primary panel keeps all mature resolved entries. Additional panels complete unsupported outcomes at zero or one at both dates, restrict to mature supported entries with unseen signals set to zero, or retain only landmark resolutions. The last comparison changes composition and uses the union of loan clusters. Endpoint scenarios do not bound nonlinear error changes.

## 9. Results

Across 30,897 strict entries, latest ownership removed 2,043 repeat assignments, leaving 11,667 assignments and **zero duplicates**. All 22 late loss reports were beyond month 60 and outside OOT. Among 6,057 OOT cures, 5,727 received fallback zero, including 3,065 with a nonzero modification signal. No OOT cure had an explicit zero actual loss.

|Resolved population|Episodes|Supported|Recorded LGD|Mean bounds|O/E bounds|
|---|---:|---:|---:|---:|---:|
|OOT|7,233|248|18.17%|0.78–97.36%|0.020–2.538|
|Mature OOT|2,343|80|21.22%|0.78–97.37%|0.021–2.553|
|Immature OOT|4,890|168|16.71%|0.79–97.35%|0.020–2.532|

Of 2,359 mature OOT entries, 16 remained open. The 2,343 resolved entries span 2,205 loans. Full recorded O/E was 0.556, MAE 42.36% and RMSE 43.62%. The 80 supported entries averaged 22.93% LGD. Only 26 and 56 were supported at months 12 and 24 respectively.

|Recorded change (95% loan interval)|12 months|24 months|
|---|---:|---:|
|Mean LGD, percentage points|−8.94 [−10.07, −7.81]|−4.31 [−5.12, −3.50]|
|O/E|−0.234 [−0.264, −0.205]|−0.113 [−0.134, −0.092]|
|MAE, percentage points|−1.56 [−1.85, −1.28]|−0.76 [−0.97, −0.55]|
|RMSE, percentage points|−2.03 [−2.34, −1.72]|−0.99 [−1.21, −0.76]|

At 24 months, 2,274 episodes had resolved. Assigning zero to every unsupported outcome at both dates changed the MAE contrast to +0.17 points [0.09, 0.26]. Assigning one gave +0.42 points [0.25, 0.60]. Among the 80 eventually supported entries the zero completion gave +5.08 points [2.77, 7.38]. Even month 36 missed 12 later resolutions.

![Identification limits and recorded landmark means](../reports/e16/e16_lgd_identification.svg)

## 10. Limitations

Latest ownership prevents double counting but cannot establish economic attribution. There were 319 post-cure terminals among mature OOT cures. Monthly totals may embed later revisions. Unsupported amounts include administrative exits, incomplete liquidations and missing cures. The bounds reflect identification uncertainty, whereas the intervals reflect loan sampling variation. Neither controls for a new economic cycle. The small supported subset is selected.

## 11. Conclusions

Apparent error reduction reverses under alternative reporting assumptions. Both overprediction and underprediction remain compatible with the data. Obtain dated receipts, costs and verified cure settlements before comparing replacement models. E16 leaves ECL and validation decisions unchanged.

## 12. Reproduction

Run `poetry run python research/experiments/e16.py` twice from the repository root and compare SHA-256 digests of all five files in [reports/e16](../reports/e16/). The [manifest](../reports/e16/input.json) records source hashes, configuration, versions and DuckDB limits of one thread and 512 MB. Runtime prints separately. Run `poetry run python -m pytest -q` and `poetry run ruff check`. Only aggregate evidence is exported.
