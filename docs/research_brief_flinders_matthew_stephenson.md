# When is a second signal worth acquiring?

**Research brief for Matthew Stephenson · Flinders University**

Mario Andres Rubiano Rojas · Independent research portfolio, Brisbane

## Research question

How should a decision maker choose between acting, waiting and requesting verification when information sources can share errors and feedback is incomplete? I propose using mortgage risk as a controlled setting for studying trust in information. A useful rule must distinguish uncertainty about a forecast, uncertainty about the evidence used to score it and the chance that another source will add information.

## Empirical motivation

**Error concentration.** In [E09](e09_report.md), ranking a retrospective mortgage sample by predicted Bernoulli variance routed 42.57% of squared error to 5% of snapshots. Random referral captured 4.19%. This establishes an opportunity for review. No analyst decisions were observed. In a separate mocked reporting exercise the existing generator returned all eight invalid narratives. A constrained offline template withheld all eight. Success on those cases does not establish general language safety.

**Dependent evidence.** [E12](e12_report.md) found that 13 overlapping quarterly origins carried an estimated 5.99 effective origins for a paired Brier contrast and 5.31 for log loss. Treating each apparent success as independent could make a trust estimate too precise.

**Extrapolation.** In [E14](e14_report.md), a systematic factor forecast of −24.526 translated into a December 2020 default forecast of 99.9924% against 0.7646% observed. Changing asset correlation and refitting left the raw prediction unchanged. Agreement across those variants follows from the model algebra. In [E15](e15_report.md), the unemployment change exceeded its historical maximum by 71.48 training standard deviations. A fallback retained 1.38% weight on the index and returned 0.6112%, with no distinction between scenarios. March 2020 had remained inside the predictor ranges despite a large forecast error.

**Incomplete feedback.** In [E16](e16_report.md), only 80 of 2,343 mature resolved workouts met the recovery evidence rule. Mean bounded severity could range from 0.78% to 97.37%. A recorded resolution alone cannot certify that the observed reward is reliable.

## Proposed investigation

I would model two information sources with varying common error and a verifier with a known acquisition cost. A decision maker could act on the first report, defer until feedback arrives or query the verifier. I would compare a fixed confidence threshold with a rule that requests verification when the expected reduction in decision loss exceeds its cost. A robust alternative would assess that reduction across plausible completions of missing outcomes.

I would vary common error and feedback delay separately, retain time blocks when evaluating policies and report decision loss, verification demand, avoidable delay and regret against a fully informed simulated benchmark. An informative failure case would be a second source that appears accurate in isolation yet adds no conditional information.

These are proposed experiments. The historical studies supply failure mechanisms and empirical benchmarks. They do not establish agent reliability, strategic behaviour or the effect of human review.
