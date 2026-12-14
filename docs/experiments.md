# Experiments and selection

[Project](../README.md) · [Model design](models.md) · [Public results](results.md)

## Credit · Which branch of the ensemble earned its place?

The historical checks use the organizer’s credit metric. The validation snapshots were **31 May 2025** and **30 November 2025**. The latest eligible six-month training snapshots were November 2024 and May 2025, respectively. Shorter hazard follow-up stops at the validation date. Each date was also evaluated with all accounts of the reserved customers excluded from training.

| Variant | May · all | May · unseen | November · all | November · unseen |
| :--- | ---: | ---: | ---: | ---: |
| Cash flow + monthly hazard | 0.64231 | 0.63280 | 0.63089 | 0.71484 |
| Add overdue payment states | 0.64536 | 0.64128 | 0.63273 | 0.71765 |
| Add five current-account models with risk weighting | 0.64948 | 0.64241 | 0.63503 | 0.72072 |
| **Add time to default for overdue accounts** | **0.64971** | **0.64271** | **0.63529** | **0.72077** |

All 16 cells were recalculated locally from the saved out-of-time predictions, account histories and original organizer scorer. They agree with the team’s [payment-state](https://github.com/Abdulla5w5/gulf-bank-datathon-models/blob/f3ee4f7a2268512f1d8daf51e30865c7ec9d5b6a/real_data_pipeline/experiments/roll_check.json), [current-account](https://github.com/Abdulla5w5/gulf-bank-datathon-models/blob/f3ee4f7a2268512f1d8daf51e30865c7ec9d5b6a/real_data_pipeline/experiments/early_check.json) and [timing](https://github.com/Abdulla5w5/gulf-bank-datathon-models/blob/f3ee4f7a2268512f1d8daf51e30865c7ec9d5b6a/real_data_pipeline/experiments/overdue_hazard.json) records. These are local validation measurements. They use different populations from the public board.

**The largest practical lesson was segmentation.** Giving the payment-state model weight on every account weakened unseen-customer performance. Restricting it to overdue accounts improved all four checks. A single current-account specialist looked strong on the full sample but lost ground on unseen customers in May. Group averaging and a smaller weight at low base risk gave a more consistent result.

**The final gain was small.** On the full November check, timing reduced loss-calibration error while average precision fell slightly. The recorded paired customer-bootstrap 95% interval for the score change was **−0.00345 to +0.00228**. It includes zero. The team explored multiple candidates on the same snapshots, and an intermediate August check overlapped both outcome windows. The evidence supports a selection decision, with limited certainty about its incremental value.

Other approaches included more aggressive boosting, alternative calibration, spending-shift features and a three-month continuation target. Several improved one window or ranking alone while losing calibration or transfer performance. The [experiment log](https://github.com/Abdulla5w5/gulf-bank-datathon-models/blob/f3ee4f7a2268512f1d8daf51e30865c7ec9d5b6a/real_data_pipeline/experiments/RESULTS.md) documents the discarded paths.

## Fraud · Which experiment belongs to the submitted stack?

The team tried weighting by payment amount, adding device and merchant context, payment sequences, affordability and class weighting. Those tests used historical windows in December–February and March–May. More positives caught did not always mean better net savings. An expensive missed payment can outweigh several small detections.

These trials belonged to an earlier classifier family. The separate [final fraud branch](https://github.com/Abdulla5w5/gulf-bank-datathon-models/tree/02b538434de73cffcc9deb7d449436a69334389d/task2_fraud) combined card-grouped LightGBM stacking, rule floors and an anomaly detector. Exact replay on both archived portfolios is the basis for preserving that version.

The team stress-tested rapid tap sequences and duplicate charges after examining the unlabeled portfolio. The direction of the benefit depended on whether repeated charges represented real fraud. This is a useful failure case for review teams facing distribution shift.

The final branch’s historical validation code uses a chronological March cutoff. It does not impose the earlier experiments’ 30-day reporting gap. Historical labels must be available at fit time for such a split to represent live operation. No extra fraud validation score is presented here because a complete corresponding set of validation predictions was unavailable for independent scoring.
