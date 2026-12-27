# Research statement for Luke Strickland, Curtin University

**Mario Andres Rubiano Rojas · Brisbane, Australia · 2027 doctoral research proposal**

## How should people share decisions with AI when verification takes time?

A credit analyst can accept an automated warning, form an independent judgment or spend additional time checking the recommendation. My research question is when that extra work improves the decision. I am particularly interested in cases where the analyst and the system rely on similar evidence. Agreement may then feel reassuring even when both are wrong.

This question draws on eight years in analytics across banking and healthcare, including responsibility for analytical models in banking. My training in industrial engineering and data science has led me to approach review as a problem of allocating limited attention. I would like to bring that perspective to Curtin’s research on how people share work with AI agents.

## What the mortgage evidence establishes

In my retrospective [oversight study](working_paper_3_draft.md), I ranked mortgage snapshots by the variance of the model’s predicted binary outcome. The highest-ranked 5% contained 42.57% of total squared prediction error, compared with 4.19% under random referral ([E09](e09_report.md)). The study identifies where errors accumulated. It does not tell us which errors an analyst would recognise, how long verification would take or whether a second judgment would introduce new errors.

The reliability of the score itself also changes. In [Working Paper 1](working_paper_1_draft.md), a rolling intercept update to a frozen spline reduced Brier loss by 4.41% and log loss by 10.32% on the same 101,435 quarterly snapshots ([E11](e11_report.md)). Overlapping outcome windows reduced 13 quarterly observations to an estimated 5.99 effective origins for the paired Brier comparison ([E12](e12_report.md)). These findings motivate a distinction between confidence in a particular recommendation and confidence that the system will remain reliable over time.

## Proposed research

I would first simulate how a fixed review budget changes the value of delegation. The [proposed protocol](../research/axis_04_human_ai/protocol.md) compares human-only and AI-only benchmarks with random referral, delegation near a decision threshold and verification triggered by disagreement. A synthetic second judgment would vary in noise, bias and reliance on the model. I would estimate when the reduction in missed warnings and false alarms outweighs review costs. The simulation would use mature mortgage outcomes solely for evaluation. It would provide hypotheses about human behaviour, without treating a modelled reviewer as a participant.

With ethics approval, I would then test those hypotheses in a controlled decision task. Participants could request another signal before acting. Varying the time cost of checking and the extent to which the signals share errors would help distinguish sensitivity to effort from excessive reliance on agreement. I would record initial choices, verification requests, response times and revisions. Competing computational accounts could predict whether participants check whenever confidence is low or selectively seek information likely to change their action. Held-out choices and response times would provide a way to compare those accounts.

My aim is to explain when people allocate their attention to decisions they can improve. Mortgage risk provides a reproducible starting point. The broader contribution would be a testable account of how people decide when to rely on, challenge or independently verify an AI recommendation.
