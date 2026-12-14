"""Read identifiers as strings, including when they look numeric."""

from pathlib import Path

import pandas as pd

IDS = {"account_id": str, "customer_id": str, "txn_id": str, "merchant_id": str, "device_id": str}


def read(data, name, **kw):
    return pd.read_csv(Path(data) / f"{name}.csv", dtype={k: v for k, v in IDS.items()}, **kw)
