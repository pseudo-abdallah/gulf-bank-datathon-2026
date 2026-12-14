[![Winner of the Best Robust Model Award at Gulf Bank Datathon 2026. Team Byte me placed second on the public leaderboard with 56.9 of 70 points.](docs/images/award.svg)](https://kuwaitnews.com/140756/)

# Credit early warning & fraud triage

**Team Byte me won the Best Robust Model Award** at the [5th Gulf Bank Datathon](https://www.e-gulfbank.com/en/about-us/media/press-releases/2026/11/registration-opens-for-the-5th-edition-of-gulf-bank-datathon/). In five hours, our three-person team built two models for a bank with a limited review budget. We placed **2nd on the public leaderboard** with **56.9 / 70** points.

[Published winners](https://kuwaitnews.com/140756/) · [Score verification](docs/results.md) · [Model design](docs/models.md) · [Reproduce the work](docs/reproduce.md) · [Team credits](#team)

## How well did the models transfer?

The organizers released a second portfolio without outcome labels. Robustness points depended on the **lower** score across the two portfolios for each task.

| Task | Public score | Robustness | Decision |
| :--- | ---: | ---: | :--- |
| Credit early warning | **0.659** | **0.610** | Which accounts will reach 90 days past due within six months? |
| Fraud triage | **0.970** | **0.889** | Which 0.5% of payments should a reviewer inspect first? |

The public board covered 30% of the test set. Second place refers to that board. The [award announcement](https://kuwaitnews.com/140756/) lists Byte me separately as the robustness winner. The public scores come from our competition presentation. [See how the points add up and what the records establish.](docs/results.md)

## Explore the dashboard

Open [`dashboard/index.html`](dashboard/index.html) **from a local checkout**. It works offline with no installation. The top panel shows competition results. Every account, transaction and curve in the explorer comes from a seeded simulation.

[![Dashboard with award, public scores, synthetic credit distribution and fraud review value](docs/images/overview.png)](docs/images/overview.png)

Try changing the credit threshold from **10% to 5%**. Watch how many extra accounts enter the review queue and how much of the estimated default risk they represent. In fraud triage, switch portfolios and compare the highest-priority payments. The fraud score measures review priority. It cannot be summed as a count of frauds.

| Credit threshold explorer | Fraud queue comparison |
| :---: | :---: |
| [![Credit dashboard on fictional accounts](docs/images/credit.png)](docs/images/credit.png) | [![Fraud dashboard on fictional payments](docs/images/fraud.png)](docs/images/fraud.png) |

## Two models, two decisions

```mermaid
flowchart LR
    A["Monthly account and cash-flow history"] --> B["Cash-flow classifier + default hazard"]
    B --> C{"At the snapshot"}
    C -->|Current| D["Five customer-group models"]
    C -->|Overdue| E["Payment transitions + time to default"]
    D --> F["Six-month default probability"]
    E --> F
    classDef result fill:#143676,color:#fff,stroke:#143676
    class F result
```

**Credit.** An overdue account and a current account can have the same balance and very different futures. We combined a six-month classifier with a monthly first-default model, then routed each account to a specialist. For low-risk current accounts, the specialist’s weight approaches zero.

```mermaid
flowchart LR
    A["Payment + earlier history"] --> B["LightGBM stage 1"]
    B --> C["Earlier risk on this card"]
    C --> D["LightGBM stage 2"]
    A --> D
    A --> E["Fixed rules + Isolation Forest"]
    D --> F["Maximum risk estimate × amount"]
    E --> F
    F --> G["Review priority"]
    classDef result fill:#006d63,color:#fff,stroke:#006d63
    class G result
```

**Fraud.** A reviewer can inspect only one payment in 200. The stack learns whether a card’s earlier activity looked suspicious. Ranking by value at risk gives a large, moderately suspicious payment a chance to outrank a small one with a higher fraud probability.

[Feature engineering, leakage tests and limitations](docs/models.md) · [Experiment results and rejected alternatives](docs/experiments.md)

## Reproducibility

The selected artifacts reproduced **862,285 of 862,285** archived scores across both portfolios. We matched each prediction by ID, including the new portfolio. That verifies the model versions against the saved submissions. The organizers retain the hidden labels.

```bash
git clone https://github.com/pseudo-abdallah/gulf-bank-datathon-2026.git
cd gulf-bank-datathon-2026
python -m venv .venv
# Activate .venv in your shell, then run
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

Python 3.12 runs the synthetic tests, including model fitting and feature cutoff checks. For replay, the two serialized models require different scikit-learn versions. [Installation, artifact restoration, prediction and browser tests](docs/reproduce.md) include PowerShell and POSIX instructions.

Competition files, fitted weights, organizer code, credentials and row-level outputs are excluded from Git. The [artifact manifest](byteme/artifacts.json) pins the three required files to immutable team commits and SHA-256 checksums. [Audit and data handling](docs/audit.md) explains the selection.

## Team

**Byte me** · Data Science track · Kuwait · 12 December 2026

[**@pseudo-abdallah**](https://github.com/pseudo-abdallah) · [**@Abdulla5w5**](https://github.com/Abdulla5w5) · **Maysan Chelbi** (credited as `ByteMe-Fraud` in the original history)

This portfolio edition preserves the [original team project](https://github.com/Abdulla5w5/gulf-bank-datathon-models) and adapts our offline dashboard. The competition work was collaborative and included AI-assisted code and experiments. The dashboard redesign, synthetic demonstration, replay checks and documentation were prepared after the event.
