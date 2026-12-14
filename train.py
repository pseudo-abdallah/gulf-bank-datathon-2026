"""Fit a fresh competition configuration and score a compatible portfolio.

Never replace locked artifacts. Use authorized data only.
"""

import argparse
import json
import os
from pathlib import Path

import joblib

from byteme import scoring


def train(task, data, target, out):
    out.mkdir(parents=True, exist_ok=False)
    if task == "credit":
        from byteme.credit.model import fit

        bundle = fit(data)
        joblib.dump(bundle, out / "credit.joblib", compress=3)
        scores = scoring.credit(target, bundle)
    else:
        from byteme.fraud.features import build
        from byteme.fraud.model import fit, fit_unusual

        frame = build(data, with_labels=True)
        labelled = frame[frame.is_fraud.notna()].copy()
        del frame
        if set(labelled.is_fraud.unique()) != {0, 1}:
            raise ValueError("Training requires both classes of binary payment labels")
        bundle = fit(labelled)
        unusual = fit_unusual(labelled)
        del labelled
        (out / "fraud_model.json").write_text(json.dumps(bundle), encoding="utf-8")
        joblib.dump(unusual, out / "fraud_unusual.joblib", compress=3)
        scores = scoring.fraud(target, bundle, unusual)
    scores.to_csv(out / f"{task}_submission.csv", index=False, lineterminator="\n")
    print(f"Fresh {task} model scored {len(scores):,} rows")


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["credit", "fraud"])
    parser.add_argument("data", type=Path, help="Original training directory")
    parser.add_argument("out", type=Path, help="New private output directory")
    parser.add_argument("--target", type=Path, help="Optional different scoring portfolio")
    args = parser.parse_args()
    train(args.task, args.data, args.target or args.data, args.out)
