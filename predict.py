"""Run the two frozen pipelines, optionally in separate Python environments."""

import argparse
import os
import subprocess
import warnings
from pathlib import Path
from tempfile import TemporaryDirectory

from byteme.artifacts import DEFAULT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--models", type=Path, default=DEFAULT)
    parser.add_argument("--task", choices=("both", "credit", "fraud"), default="both")
    parser.add_argument("--fraud-python", default=os.environ.get("BYTEME_FRAUD_PYTHON"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    tasks = ["credit", "fraud"] if args.task == "both" else [args.task]
    names = [f"{task}_submission.csv" for task in tasks]
    if any((args.out / name).exists() for name in names):
        parser.error("Choose a fresh output directory to preserve existing submissions.")
    with TemporaryDirectory(dir=args.out) as temp:
        staging = Path(temp)
        for task, name in zip(tasks, names):
            if task == "fraud" and args.task == "both" and args.fraud_python:
                subprocess.run(
                    [
                        args.fraud_python,
                        str(Path(__file__).resolve()),
                        str(args.data),
                        str(staging),
                        "--task",
                        task,
                        "--models",
                        str(args.models),
                    ],
                    check=True,
                )
            else:
                from byteme.scoring import score

                with warnings.catch_warnings():
                    # Empty histories intentionally produce missing features.
                    warnings.filterwarnings(
                        "ignore",
                        "Mean of empty slice|All-NaN slice encountered",
                        RuntimeWarning,
                        r"byteme\.credit\.",
                    )
                    result = score(task, args.data, args.models)
                result.to_csv(staging / name, index=False, lineterminator="\n")
                print(f"{task}: {len(result):,} scores")
        for name in names:
            (staging / name).rename(args.out / name)


if __name__ == "__main__":
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(key, "2")
    main()
