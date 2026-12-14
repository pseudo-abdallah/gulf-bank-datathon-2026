# Model design

[Project](../README.md) · [Validation](experiments.md) · [Input contracts](reproduce.md)

## Credit early warning

At a month-end, estimate the chance that an account reaches **90 or more days past due** at any of the next six month-ends. The competition scoring snapshot was 31 May 2026. The six-month label window ran from June through November.

### Representing an account

[CreditData](../byteme/credit/features.py) aligns account-month and customer-month histories, joins their static attributes, then generates **77 base inputs**. Examples include the following.

| Feature family | Signal | Implementation detail |
| --- | --- | --- |
| Payment history | Persistence and recovery | Days past due, changes over one and three months, maximum arrears, months since delinquency, underpayment counts and cures |
| Balance and contract | Exposure and repayment burden | Utilization, utilization changes, installments relative to salary, remaining term and spending relative to the limit |
| Cash flow | Change relative to the borrower’s own baseline | Recent salary, deposits, cash withdrawals and debit activity compared with earlier months, reserves relative to dues |
| Linked accounts | Stress elsewhere in the same household of accounts | Other late accounts, maximum delinquency and aggregate utilization for the same customer at the snapshot |
| Categorical context | Product and employment context | Product, employer type and segment, with category levels learned on training rows |

Unknown category values become missing. Empty rolling windows can also yield missing values. The histogram gradient boosting estimators handle these directly. Identifiers join records and form groups. They are excluded from the feature matrix.

### Combining the estimates

1. The direct classifier learns from eligible snapshots with six calendar month-ends of follow-up. Missing observations for an individual account follow the organizer’s non-event convention.
2. The hazard model expands each snapshot into observed months up to first default, the six-month horizon or the cutoff. It estimates conditional first-default hazards `h₁ … h₆`. The cumulative estimate is `1 − ∏(1 − hₖ)`.
3. The [base model](../byteme/credit/model.py) gives the direct probability and cumulative estimate equal weight. Call that result `b`.
4. For **current accounts**, [five models](../byteme/credit/early.py) each train on four of five customer groups. All accounts from an owner stay in one group. Their mean prediction `s` updates the base to `b + w × (s − b)` with `w = min(1, b / 0.10) / 3`. Below 10% base risk, the specialist’s influence decreases linearly.
5. For **1–89 days overdue**, a [payment-state model and a timing model](../byteme/credit/roll.py) capture movements between delinquency stages, runs of missed payments, linked shortfalls and changes in reserves. The direct, hazard, state and timing estimates each contribute one quarter.

The output is clipped to the open probability range with a margin of one millionth and rounded to eight decimal places. The saved credit bundle contains nine fitted estimators. Retraining uses snapshots from June 2024 onward.

## Fraud triage

A payment’s value to the review team depends on both suspicion and amount. The original [feature logic](../byteme/fraud/features.py) and [two-stage stack](../byteme/fraud/model.py) estimate that value using the same parameters for both portfolios.

### One payment at a time

The feature builder sorts by time and groups histories by card, shop, device, channel, category and country. It computes velocity, novelty, conditional deviations in log amount, changes in pace, recent device sharing and merchant bursts. The first stage uses **108 predictors**.

The underlying history operation uses a left insertion point, so events at the same second share the same previous history. Running sums use integer millionths to avoid machine-rounding differences when other cards’ later rows disappear. A fixed clock origin of 1 January 2025 is part of this implementation’s time contract. Inputs use whole seconds within the competition interval.

### A stack with card-level cross-fitting

* Each of five LightGBM models trains without one card group. It sees all frauds in its training folds and a sampled quarter of genuine transactions, with inverse sampling weights.
* Each training card gets first-stage predictions from the model that excluded it. Rolling sums, means and counts of high predictions over 3, 7, 14 and 30 days supply **12 more features** to five second-stage classifiers. At inference, each stage averages its five fitted models.
* The final feature set drops three history features that would require fraud labels. It also drops selected lifetime counts and day of week to reduce sensitivity to history length and calendar shift.
* Fixed behavioral rules cover bursts of contactless payments, repeated amounts, rapid card activity, device reuse and merchant bursts. A 200-tree Isolation Forest fitted to genuine payments supplies a small risk floor above the training anomaly threshold. The maximum of the learned estimate and these floors determines the value used for ranking.

The score column is named `p_fraud` to satisfy the submission contract. Its meaning is **review priority**. If the estimated value is `v = risk × amount_kwd`, the exported score is `v / (v + 50)`, rounded to ten decimal places. This transformation preserves order without ranking against later payments. A score of 0.5 corresponds to a value of 50 KWD. Rule floors mean the underlying estimate need not be a calibrated probability.

### Robustness and limitations

The team examined the unlabeled portfolio, then extended rules for rapid taps and repeated point-of-sale charges. The same rules ran on both portfolios without refitting the estimators. The repeat rule checks previous matching amounts over 30 days and recent activity over 24 hours. It does not guarantee that every matching charge fell within one day. Legitimate repeats can also trigger a floor.

The new portfolio was visible for feature-distribution analysis, so this was an adaptation exercise. No outcomes were available to confirm the suspected patterns. Cross-fitting prevents card self-inclusion. A card split alone cannot establish chronological generalization. A new deployment would also need prospective validation, calibration, subgroup and fairness review, monitoring and controls around human use.

## Leakage checks

| Risk | Control | Regression check |
| --- | --- | --- |
| Later credit activity entering predictors | Slice all histories through the scoring month | Mutate future account and cash-flow arrays and compare feature frames |
| Immature labels | Validate the calendar and stop hazard rows at the cutoff | Reject missing month-ends and incomplete six-month targets |
| Memorizing customer identity | Exclude identifiers and hold out entire customer groups | Assert the feature contract and inspect the [unseen-customer checks](experiments.md) |
| Same-time or future payments affecting a score | Half-open windows and historical card suspicion only | Hand-calculated tie test, second-stage boundary test and truncation test |
| Fraud labels unavailable on a new portfolio | Use labels only as training targets | Compare feature frames with and without labels |
| Silent output drift | Require unique, covered IDs, preserve request order, verify artifact bytes | Corrupt-artifact, duplicate-ID, range and exact replay checks |

[Executable tests](../tests/test_models.py) use generated data. Static account and customer fields are assumed to have been available at each snapshot, as in the kit. No test here establishes that real banking systems would satisfy this assumption.
