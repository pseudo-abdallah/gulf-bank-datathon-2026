# Results and evidence

[Back to the project](../README.md) · [Model selection](experiments.md) · [Audit](audit.md)

## What the leaderboard showed

| Result | Evidence |
| --- | --- |
| **Winner · Best Robust Model Award** | [Kuwait News, 14 December 2026](https://kuwaitnews.com/140756/) names Byte me under the robustness and reliability award in Data Science. [Gulf Bank’s announcement](https://www.e-gulfbank.com/en/about-us/media/press-releases/2026/11/registration-opens-for-the-5th-edition-of-gulf-bank-datathon/) confirms the fifth edition, dates and venue. |
| **2nd on the public leaderboard** | Team-reported public position. The saved materials do not include an independently verifiable leaderboard export. The event’s overall Data Science runner-up was a separate award. |
| **56.9 points out of 70** | Team-reported total, consistent with the four displayed component scores and the participant manual’s weighting. |
| **Three team members, five hours** | Team account of the competition. |

The team’s archived competition-day presentation records all four board scores and the model families. The participant manual and organizer scorer define the weights. The presentation, submission files and kit stay outside this repository.

| Component | Public value | Weight | Contribution from displayed values |
| --- | ---: | ---: | ---: |
| Credit | 0.659 | 28 | 18.452 |
| Fraud | 0.970 | 28 | 27.160 |
| Credit robustness | 0.610 | 4 | 2.440 |
| Fraud robustness | 0.889 | 10 | 8.890 |
| **Total** | | **70** | **56.942 → 56.9** |

The recomputed total uses rounded components. Each robustness value is the lower task score across portfolios. The public board used 30% of test records. The remaining 70% determined the hidden evaluation. We have no independent access to that evaluation and report no private rank or private score.

## What could be independently reproduced

The preserved scores are predictions. Their CSVs contain an identifier and one number, without ground truth. We compared the selected model outputs with the team's archived files using the full identifier sets and exact numeric equality. A prediction match verifies the scoring pipeline, while an independent leaderboard calculation would also require hidden outcomes.

| Task | Original portfolio | New portfolio | Mismatches |
| --- | ---: | ---: | ---: |
| Credit | 23,079 | 10,466 | 0 |
| Fraud | 547,396 | 281,344 | 0 |
| **Total** | **570,475** | **291,810** | **0** |

### Why the newest code was not selected

* **Credit.** The submitted blend matches [`f3ee4f7`](https://github.com/Abdulla5w5/gulf-bank-datathon-models/tree/f3ee4f7a2268512f1d8daf51e30865c7ec9d5b6a/real_data_pipeline/handover). A later change at [`90bf9b9`](https://github.com/Abdulla5w5/gulf-bank-datathon-models/commit/90bf9b927a6300544f2fa92818e8be0c5755f82c) restricted reachable default months. It changed 1,027 scores on the original portfolio.
* **Fraud.** The two-stage stack in [`02b5384`](https://github.com/Abdulla5w5/gulf-bank-datathon-models/tree/02b538434de73cffcc9deb7d449436a69334389d/task2_fraud) matches the explicitly named original and new-portfolio fraud exports. Only 27 of 547,396 original-portfolio scores in the alternative file called “revised” matched this stack. That label describes a dashboard comparison, not proof of submission order.
* **Scope.** The evidence identifies the two individual model versions. The portfolio wrapper combines them. The original hosted workspace, its frozen combined script and the final portal upload receipts were unavailable. There is no claim of a byte-identical reconstruction of that environment.

### What the measures mean

**Credit.** Normalize average precision against the population default rate. Reduce that ranking skill by up to 30% for exposure-weighted loss calibration error across ten risk groups. A high score requires both useful ordering and sensible loss estimates.

**Fraud.** For `N` eligible payments, review the top `floor(0.005 × N)`. Subtract 2 KWD per review from the value of confirmed fraud caught. Divide by what a perfect queue could save at the same cost and clip to the unit interval. A score of 0.970 is a contest metric. It cannot be interpreted as 97% recall, accuracy or realized savings at a bank.
