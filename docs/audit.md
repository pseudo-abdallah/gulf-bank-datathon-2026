# Source audit and data handling

[Project](../README.md) · [Replay evidence](results.md) · [Installation](reproduce.md)

## Audit scope

The original workspace was inventoried before constructing the portfolio. Local inspection covered **734 files** and **244 entries inside archives and the slide deck**. An additional organizer and team download folder contained the score exports, competition presentation, participant manual and supporting data. The local inventory includes content hashes and classifications. Generated environments, Git internals and archive members are counted separately from authored code. The inventory and all source copies stay outside Git.

The [team repository](https://github.com/Abdulla5w5/gulf-bank-datathon-models) was inspected via an independent bare clone. Nine branch tips contained 781 path entries representing 170 distinct blobs. The new repository starts with an independent history. No team branches, pull requests or original files were changed.

| Source | Decision |
| --- | --- |
| Early practice models, rehearsal reports and transfer utilities | Excluded. They use different schemas, generated practice data or machine-specific tooling. |
| Team update and latest development trees | Reviewed competing handovers and validation records. Retained the credit feature path, specialists and estimator configuration that reproduced the archived files. |
| Dedicated task-two branch | Retained the two-stage fraud model, rules and Isolation Forest. Excluded earlier single-classifier alternatives. |
| Dashboard source and offline HTML bundle | Adapted the standalone interface, chart functions, threshold sweep, heatmap and rank comparison. Replaced the real-data reader, embedded payloads and old validation cards. |
| Private kit and saved work | Used locally to check schemas, scoring definitions, aggregate results and replay. No raw rows, sample submissions or organizer code in the new repository. |

## Artifact custody

The [manifest](../byteme/artifacts.json) identifies the exact fitted credit bundle, LightGBM ensemble and Isolation Forest by path, immutable source revision and SHA-256. The model code was split into importable modules with one prediction wrapper. It removes unused model branches and label-derived fraud features that the selected stack discarded. The original snapshots remain the reference for comparison.

The weights stay outside the tracked tree. A full trusted copy of the pinned upstream commits is required to restore them. Availability of the team’s public repository and permission to redistribute any part of the project are separate questions. This portfolio does not grant a license for the team’s code or the organizer’s materials.

## Privacy and publication

* Keep this portfolio private pending explicit owner approval. No GitHub Pages deployment is configured.
* Use only authorized data for replay or refitting. Keep the kit, raw tables, output folders, trained artifacts and intermediate arrays outside version control.
* The dashboard generator accepts no input files. Its score distributions are simulated independently. Every example ID starts with `DEMO-`. The browser uses local assets and blocks network connections.
* The automated checks verify the tracked file types, synthetic snapshot, internal links and artifact integrity failure path. Review staged diffs for private content before every release. File extensions alone cannot prevent leaks.
* Tests use generated fixtures and read-only GitHub Actions permissions. No competition data or credentials are needed in CI.

This is a historical modeling project. It has no live banking connection and makes no claim of regulatory approval, production readiness or independently measured customer impact.
