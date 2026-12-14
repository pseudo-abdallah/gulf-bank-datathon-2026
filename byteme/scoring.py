"""Score only requested IDs, preserving input order and the original output precision."""

import io
import json

import joblib
import numpy as np

from .artifacts import verify
from .io import read


def request(data, file, key):
    ids = read(data, file)[[key]]
    if ids.empty or ids[key].isna().any() or ids[key].duplicated().any():
        raise ValueError(f"Expected unique, non-empty identifiers in {file}")
    return ids


def bounded(values, decimals):
    values = np.asarray(values, dtype=float)
    if not (np.isfinite(values) & (values >= 0) & (values <= 1)).all():
        raise ValueError("Scores must be finite and between zero and one")
    return np.round(values, decimals)


def priority(value):
    value = np.asarray(value, dtype=float)
    if not np.isfinite(value).all() or (value < 0).any():
        raise ValueError("Review values must be finite and non-negative")
    return bounded(value / (value + 50.0), 10)


def credit(data, bundle):
    from .credit.features import CreditData
    from .credit.model import ensemble

    ids = request(data, "credit_test_accounts", "account_id")
    cd = CreditData(data)
    last = len(cd.months) - 1
    observed = cd.ids[np.isfinite(cd.D[:, last])]
    if not ids.account_id.isin(observed).all() or cd.acc.customer_id.isna().any():
        raise ValueError("Missing account at the final month-end or unknown owner")
    rows = ids.merge(cd.features(last), on="account_id", how="left", validate="one_to_one")
    p = ensemble(bundle, cd, last, rows)
    return ids.assign(p_default=bounded(np.clip(p, 1e-6, 1 - 1e-6), 8))


def fraud(data, bundle, unusual):
    import pandas as pd

    from .fraud.features import build
    from .fraud.model import review_value

    ids = request(data, "fraud_test_ids", "txn_id")
    pay = build(data)
    selected = pay.txn_id.isin(ids.txn_id)
    if not ids.txn_id.isin(pay.txn_id).all():
        raise ValueError("Requested payment missing from transaction history")
    first = pay.ts[selected].min()
    # Compute base features on all history before limiting stage-two lookback.
    pay = pay[pay.ts >= first - pd.Timedelta(days=31)].reset_index(drop=True)
    pay["value"] = review_value(bundle, unusual, pay)
    result = ids.merge(pay[["txn_id", "value"]], on="txn_id", how="left", validate="one_to_one")
    return ids.assign(p_fraud=priority(result.value))


def score(task, data, folder):
    def load(name):
        return verify(name, (folder / name).read_bytes())

    if task == "credit":
        return credit(data, joblib.load(io.BytesIO(load("credit.joblib"))))
    if task == "fraud":
        return fraud(
            data,
            json.loads(load("fraud_model.json")),
            joblib.load(io.BytesIO(load("fraud_unusual.joblib"))),
        )
    raise ValueError(task)
