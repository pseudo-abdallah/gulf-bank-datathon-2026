"""Compare two saved score files by ID, without printing individual predictions."""

import argparse
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

SCHEMAS = {("account_id", "p_default"), ("txn_id", "p_fraud")}


def read(path):
    scores = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        schema = tuple(next(rows, []))
        if schema not in SCHEMAS:
            raise ValueError("Expected a two-column competition submission")
        for line, row in enumerate(rows, start=2):
            if len(row) != 2 or not row[0].strip() or row[0] in scores:
                raise ValueError(f"Malformed row or duplicate ID on line {line}")
            try:
                value = Decimal(row[1])
            except InvalidOperation:
                raise ValueError(f"Invalid score on line {line}") from None
            if not value.is_finite() or not (0 <= value <= 1):
                raise ValueError(f"Out-of-range score on line {line}")
            scores[row[0]] = value
    if not scores:
        raise ValueError("Empty submission")
    return schema, scores


def compare(expected, actual):
    schema, left = read(expected)
    other, right = read(actual)
    if schema != other or left.keys() != right.keys():
        raise ValueError("Submission type or ID set differs")
    mismatches = sum(score != right[key] for key, score in left.items())
    if mismatches:
        raise ValueError(f"{mismatches:,} of {len(left):,} scores differ")
    return len(left)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected", type=Path)
    parser.add_argument("actual", type=Path)
    args = parser.parse_args()
    print(f"Exact matches: {compare(args.expected, args.actual):,}")
