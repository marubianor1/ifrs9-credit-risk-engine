# Who receives a mortgage distribution when token ownership changes?

**Extension note for DFCRC and Macquarie University**

Mario Andres Rubiano Rojas · Independent research portfolio, Brisbane

## Scope test

*“Would this still make sense if asset tokenisation never happened?”*

An improved borrower default forecast would still make sense. I would exclude that question as the central contribution. Instead, I propose studying a specific failure of synchronisation between a token transfer, a smart contract’s entitlement snapshot and the legal register for a mortgage-backed claim. A transfer recorded near the distribution cutoff could cause the contract to allocate a payment to a different holder from the legally entitled recipient.

Without a token and a programmable entitlement snapshot, this particular divergence cannot occur. Ordinary settlement delay can still occur. The study would need to demonstrate an incremental effect attributable to the token mechanism. If conventional processing reproduces the entire effect, the proposed tokenisation contribution fails the scope test.

## Counterfactual design

Compare the same economic claim under a conventional register and a tokenised representation, holding borrower payment dates, receipts, servicing, transfer instructions, contractual rights and the distribution cutoff fixed. Establish the legally relevant owner independently in each setting before comparing outcomes. If rights differ materially, report separate cases and withhold a matched causal interpretation.

|Risk channel|What would vary|Evidence required|
|---|---|---|
|Borrower credit|Default, prepayment and realised recovery held common across representations|Servicing outcomes and reconciled cash receipts|
|Token liquidity|Ability to exit or redeem during a settlement delay|Executable quotes, depth, transaction costs and redemption terms|
|Smart-contract execution|Snapshot timing, transfer restrictions and reconciliation logic|Contract version, event logs and independently verified entitlement|
|Settlement|Time between instruction, finality, register update and usable funds|Matched timestamps, failed transfers and reversal records|

The primary endpoint would be the paired difference in incorrect initial allocations per eligible transfer. Secondary endpoints would include time to correction, funds temporarily unavailable and realised costs of an attempted exit. Reconcile the distribution total across recipients so that a delayed payment is not counted again as borrower loss.

## Evidence boundary and feasibility

The Freddie Mac portfolio supplies a conventional mortgage reference. [E16](e16_report.md) illustrates why recovery evidence and attribution matter. It contains no token transactions, contract events, ownership registry or market liquidity observations. Neither historical borrower default nor a missing recovery field estimates a token failure probability.

The first step would be to document one instrument’s legal rights and identify an independently observable entitlement record. A small synthetic event study could then move transfer finality across the cutoff while preserving borrower cash flows. All timing, liquidity and execution assumptions would be labelled as simulated until matched observations become available. No uniform IFRS 9 classification or impairment treatment is assumed. Any accounting interpretation would require instrument-specific assessment.
