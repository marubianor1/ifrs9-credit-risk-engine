# When does recalibration improve mortgage risk estimates?

**Research brief for Alice Dong · University of Technology Sydney**
Mario Andres Rubiano Rojas · Independent research portfolio, Brisbane

## Research question

Can a small, interpretable update to a default model remain useful across economic regimes, and how much evidence is needed before extending the same validation logic to mortgage losses? My proposed research separates changes in event frequency from changes in how outcomes are recorded.

## Evidence from the portfolio

In [Working Paper 1](../papers/wp1/working_paper_1.pdf), the full Freddie Mac out-of-time panel contains 3,384,069 quarterly snapshots. In E01, recalibrating an archived scorecard raised Brier loss from 0.005883 to 0.006121. E02 restricted each update to mature outcomes. A rolling twelve-month intercept brought observed over expected defaults closer to one, from 1.286 to 1.044, while Brier loss still rose from 0.00588337 to 0.00590821. A better aggregate rate can coexist with worse individual probabilities.

On a separate deterministic 3% loan sample of 101,435 snapshots, E04 found lower Brier loss for an additive spline than for logistic regression or histogram boosting. E11 then updated only the spline intercept using twelve months of mature labels. Relative to the frozen spline, Brier loss fell 4.41% and log loss fell 10.32%. Observed over expected rose from 0.422 to 0.854. The two panels differ, so these comparisons cannot isolate the effect of model form across samples.

E12 estimated just 5.99 effective quarterly origins for the Brier contrast and 5.31 for log loss from 13 observed origins. The intercept update and the two-parameter alternative met the study’s retrospective equivalence margins. These margins have no established monetary interpretation.

[Working Paper 2](../papers/wp2/working_paper_2.pdf) exposes a separate limitation. In E13, excluding fallback zeros reversed the mature-sample ranking of survival and archived severity predictions. E16 found reported loss and complete recovery fields for just 80 of 2,343 mature resolved entries. Under unit-bounded severity the full mean could lie between 0.78% and 97.37%. Recalibrating to a single recorded mean could therefore fit the reporting convention.

## Proposed doctoral study

I would compare frozen linear and spline models with intercept and slope updates on identical loans and calendar origins. Calibration would use only labels available at each forecast date. Before evaluating a new cohort, I would freeze practical loss tolerances and a primary paired contrast. Loan clustering and temporal blocks would address different sources of dependence. A separate analysis would measure performance on previously unseen loans.

For severity, I would first seek independently reconciled settlement amounts in a stratified sample of cures and liquidations. The objective would be to establish which rankings persist across plausible completions of missing losses. The proposed contribution is a decision rule for when to recalibrate, when to retain the baseline and when to seek stronger outcome evidence. The current results are retrospective US mortgage evidence.

[PD results](../reports/e11/results_overall.csv) · [Temporal inference](e12_report.md) · [Recovery bounds](../reports/e16/lgd_partial_identification_bounds.csv)
