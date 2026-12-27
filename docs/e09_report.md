# E09 | Input perturbations, selective review and numerical safeguards

## 1. Research question

How do input errors and portfolio shifts affect E04 predictions, which observations would be escalated for review, and can the reporting system prevent unsupported numerical claims from reaching readers?

## 2. Literature background

[Geifman and El-Yaniv (2017)](https://papers.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html) motivate evaluating retained risk alongside coverage. We use that framing descriptively without a formal risk guarantee. [E04](e04_report.md) motivates separating probability accuracy from discrimination.

## 3. Hypothesis

Missing features should undermine ranking. Confidence proxies may concentrate errors among referred cases. A report control should withhold fabricated, incorrectly rounded and sign-reversed claims.

## 4. Dataset and assumptions

Reuse E04's seeded 3% loan sample, fixed March 2022 origin, training-only imputation and twelve-month purge. Refit on 191,062 mature rows and evaluate 101,435 OOT rows with 685 positives. This retrospective analysis reuses inspected outcomes. A synthetic reporting context contains a 0.381563 coverage ratio and $690,088,387.12 loss. All provider calls are mocked.

## 5. Experimental design

Use identical perturbations for both models. Mask cells independently at 10% and 30% with nested masks. Add Gaussian noise at 0.1 and 0.3 training standard deviations to six continuous predictors, flooring at zero. For a covariate shift, resample intact rows with replacement, giving original LTV ≥90 four times the weight. Outcomes follow their rows. The resulting shift contains 828 positive labels. No model learns from stressed data.

## 6. Baseline methodology

Reproduce E04 logistic and additive spline logistic clean scores. Use a seeded random referral comparator. For narrative validation, submit controlled responses through the existing [generator](../src/ifrs9/reporting/generator.py) and measure warning and return behavior separately.

## 7. Proposed methodology

Rank by Bernoulli variance p(1−p), absolute model disagreement or an outlier proxy combining root mean square training z-score and missing fraction. Missing standardized values contribute zero to distance. Use seeded tie breaks and floor budgets at 1%, 5% and 10% of snapshots. No analyst outcomes are assumed.

A separate offline rule releases only unflagged text exactly matching one of two metric-specific templates independently rendered from the trusted values with decimal half-up rounding. It cannot authorize arbitrary free-form prose. It is absent from application generation and export.

## 8. Evaluation metrics

Report AUROC, Brier, mean, standard deviation and 95th percentile of PD, mean absolute and RMS change from each row's original score. For referral report retained coverage, Brier and AUROC, reviewed Brier, share of total squared error and share of positives referred. Report truth, flagged status, original text return and research release for each narrative.

## 9. Results

|Stress|Logistic AUROC|Logistic Brier|Spline AUROC|Spline Brier|Spline PD SD|
|---|---:|---:|---:|---:|---:|
|Clean|0.8325|0.006571|0.8399|0.006223|4.13 pp|
|10% missing|0.8197|0.006454|0.8245|0.006191|3.65 pp|
|30% missing|0.7929|0.006386|0.7996|0.006227|2.71 pp|
|Noise 0.1|0.8316|0.006583|0.8386|0.006230|4.13 pp|
|Noise 0.3|0.8287|0.006651|0.8345|0.006265|4.15 pp|
|LTV shift|0.8351|0.007941|0.8425|0.007454|4.64 pp|

![Spline robustness](../reports/e09/e09_robustness.svg)

Missingness compressed probabilities. Spline mean PD fell from 1.60% to 1.07% at 30% masking, partly offsetting existing overprediction despite worse ranking. The LTV shift changed prevalence and composition while each intact row retained its original prediction.

At 5% clean spline referral (5,071 rows), uncertainty captured 42.57% of squared error and 47.59% of positives. Random review captured 4.19% and 4.53%. Retained Brier was 0.003762 versus 0.006277 under random review, but retained AUROC fell to 0.736 versus 0.840. At 30% missingness uncertainty captured 35.12% of error versus 35.28% for the outlier proxy. See [trade-offs](../reports/e09/abstention_tradeoff.csv).

**Existing numerical controls do not block release.** The generator flagged fabricated loss, rounding drift and incorrect scale. It missed three signed variants, a metric swap and an ignored integer percentage. Its extractor drops minus signs, matching is independent of metric name, and the ignore list includes 12. All eight invalid summaries were returned. The [application](../app/pages/report_generator.py) displays warnings and still offers narrative exports. The offline rule withheld all eight and released both valid controls. See [case evidence](../reports/e09/narrative_guardrail_audit.csv).

## 10. Limitations

These are single seeded stresses and descriptive comparisons. Feature noise can violate joint constraints. The shift changes outcome mix. Referral units may repeat loans. Bernoulli variance tends to select high PD in rare-event portfolios and does not quantify parameter uncertainty. Selected-sample performance cannot establish analyst benefit. Ten template cases cannot validate general narrative safety.

## 11. Conclusions

Measure both discrimination and probability dispersion under missingness. Evaluate review capacity and subgroup error on fresh data with analyst outcomes. Before reporting financial results, require signed, metric-bound verification and independent approval of unverified text at display and export. No financial model or reporting code changed.

## 12. Reproduction

Use Python 3.11, Poetry and the [manifest inputs](../reports/e09/input.json). DuckDB uses one thread and 512 MB. No network credentials are required. Runtime prints separately.

```bash
poetry run python -m research.experiments.e09
shasum -a 256 reports/e09/* > /tmp/e09.sha
poetry run python research/experiments/e09.py
shasum -a 256 -c /tmp/e09.sha
poetry run ruff check
poetry run python -m pytest -q
```
