"""Small independent fixtures. No organizer files, model downloads or network calls."""

import os

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "2"

import numpy as np
import pandas as pd
import pytest


@pytest.fixture()
def sample(tmp_path):
    rng = np.random.default_rng(42)
    months = pd.date_range("2024-01-31", "2025-06-30", freq="ME").strftime("%Y-%m-%d")
    accounts = [f"DEMO-A{i}" for i in range(70)]
    owners = [f"DEMO-C{i}" for i in range(35)]

    def write(name, **cols):
        pd.DataFrame(cols).to_csv(tmp_path / f"{name}.csv", index=False)

    write(
        "accounts",
        account_id=accounts,
        customer_id=owners * 2,
        principal_or_limit=1200,
        open_date="2024-01-01",
        product="credit_card",
        annual_rate=0.05,
        tenor_months=24,
        installment=45,
    )
    write(
        "customers",
        customer_id=owners,
        age=36,
        tenure_years=3,
        monthly_salary=800,
        employer_type="Private",
        segment="Demo",
    )
    n = len(accounts) * len(months)
    dpd = rng.choice([0, 30, 60, 90], n, p=[0.62, 0.24, 0.1, 0.04])
    dpd[len(months) - 1 :: len(months)] = np.arange(len(accounts)) % 3 * 30
    write(
        "account_months",
        account_id=np.repeat(accounts, len(months)),
        month_end=np.tile(months, len(accounts)),
        dpd=dpd,
        balance=rng.integers(20, 1200, n),
        due=45,
        paid=rng.integers(0, 60, n),
        spend=rng.integers(0, 150, n),
    )
    write(
        "customer_months",
        customer_id=np.repeat(owners, len(months)),
        month_end=np.tile(months, len(owners)),
        salary_credit=800,
        end_balance=900,
        debit_spend=320,
        cash_withdrawn=100,
        debit_count=18,
    )
    write("credit_test_accounts", account_id=accounts[::-1])
    shops = [f"DEMO-M{i}" for i in range(12)]
    write("merchants", merchant_id=shops, country="KW", category="groceries")
    count = 4000
    tx = [f"DEMO-T{i}" for i in range(count)]
    write(
        "transactions",
        txn_id=tx,
        account_id=rng.choice(accounts, count),
        merchant_id=rng.choice(shops, count),
        device_id=rng.choice(["mobile", "tablet", None], count),
        ts=pd.date_range("2025-01-02", periods=count, freq="2h"),
        amount_kwd=rng.uniform(1, 80, count),
        channel=rng.choice(["pos", "contactless", "online"], count),
        country="KW",
    )
    write("fraud_train_labels", txn_id=tx[:3600], is_fraud=(np.arange(3600) % 17 == 0).astype(int))
    write("fraud_test_ids", txn_id=tx[-1:-401:-1])
    return tmp_path
