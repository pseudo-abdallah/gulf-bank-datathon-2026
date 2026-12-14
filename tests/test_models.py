import json

import numpy as np
import pandas as pd
import pytest

from byteme.artifacts import verify
from byteme.credit.early import early_features
from byteme.credit.features import CreditData, model_columns
from byteme.credit.model import training_months
from byteme.fraud.features import _prior, build, rule_score
from byteme.fraud.model import card_suspicion
from byteme.scoring import priority, request
from train import train


def test_fully_observed_credit_horizon(sample):
    cd = CreditData(sample)
    assert training_months(cd.months, "2025-06-30")[-1] == "2024-12-31"
    with pytest.raises(ValueError, match="fewer than six"):
        cd.labels(len(cd.months) - 6)
    with pytest.raises(ValueError, match="Incomplete"):
        training_months([m for m in cd.months if m != "2025-03-31"], "2025-06-30")
    cd.D = cd.D.copy()
    cd.D[0] = 0
    cd.D[0, 12] = 90
    assert cd.labels(6)[0] == 1
    assert cd.labels(5)[0] == 0


def test_future_months_cannot_change_snapshot(sample):
    cd = CreditData(sample)
    t = cd.t("2024-10-31")
    base = cd.features(t)
    current = early_features(cd, t)
    assert len(model_columns(base)) == 77
    assert not set(model_columns(base)) & {"account_id", "customer_id", "default_6m"}
    for name in ("D", "B", "PAID", "SPEND", "SAL", "CASH", "EB"):
        matrix = getattr(cd, name).copy()
        matrix[:, t + 1 :] = 999
        setattr(cd, name, matrix)
    pd.testing.assert_frame_equal(base, cd.features(t))
    pd.testing.assert_frame_equal(current, early_features(cd, t))


def test_ties_and_left_boundary():
    groups = np.array([0, 1, 0, 0, 0])
    seconds = np.array([2, 3, 5, 5, 6])
    n, s = _prior(groups, seconds, np.array([3, 555, 6, 7, 8]), 3)
    assert n.tolist() == [0, 0, 1, 1, 2]
    assert s.tolist() == [0, 0, 3, 3, 13]


def test_fraud_cutoff_and_labels(sample):
    original = build(sample)
    labelled = build(sample, with_labels=True)
    assert original.is_fraud.isna().all()
    assert labelled.is_fraud.notna().sum() == 3600
    pd.testing.assert_frame_equal(original.drop(columns="is_fraud"), labelled.drop(columns="is_fraud"))
    assert not {"card_prior_fraud", "merchant_fraud_rate", "device_prior_fraud"} & set(original)
    tx = sample / "transactions.csv"
    pd.read_csv(tx).iloc[:1000].to_csv(tx, index=False)
    pd.testing.assert_frame_equal(original.iloc[:1000], build(sample))


def test_second_stage_does_not_see_current_or_tied_scores():
    frame = pd.DataFrame({"_card": ["a"] * 3, "ts": pd.to_datetime(["2025-01-02"] * 2 + ["2025-01-03"])})
    result = card_suspicion(frame, np.array([0.2, 0.1, 0.8]))
    assert np.allclose(result.past_risk_sum_3d, [0, 0, 0.3])


def test_priority_mapping_and_rule_response(sample):
    assert np.allclose(priority([0, 50, 150]), [0, 0.5, 0.75])
    for bad in [-1, float("inf"), float("nan")]:
        with pytest.raises(ValueError):
            priority([bad])
    first = build(sample).iloc[:1].copy()
    assert rule_score(first)[0] == 0
    first["new_tap_cnt_1h"] = 4
    first["channel"] = "contactless"
    assert rule_score(first)[0] == 0.8


def test_reject_duplicate_requests_and_corrupt_artifacts(sample):
    with pytest.raises(ValueError, match="SHA-256"):
        verify("credit.joblib", b"changed")
    (sample / "fraud_test_ids.csv").write_text("txn_id\nX\nX\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unique"):
        request(sample, "fraud_test_ids", "txn_id")


@pytest.mark.parametrize(
    "task,key,score,filename",
    [
        ("credit", "account_id", "p_default", "credit_test_accounts"),
        ("fraud", "txn_id", "p_fraud", "fraud_test_ids"),
    ],
)
def test_training_to_submission(sample, task, key, score, filename, monkeypatch):
    if task == "fraud":
        # Keep the five folds, shrink only the synthetic training budget.
        monkeypatch.setattr("byteme.fraud.model.ROUNDS", 4)
    out = sample / task
    train(task, sample, sample, out)
    rows = pd.read_csv(out / f"{task}_submission.csv")
    assert rows.columns.tolist() == [key, score]
    assert rows[key].equals(pd.read_csv(sample / f"{filename}.csv")[key])
    assert rows[score].between(0, 1).all() and rows[score].nunique() > 1
    if task == "fraud":
        bundle = json.loads((out / "fraud_model.json").read_text())
        assert len(bundle["first"]) == len(bundle["second"]) == 5
        assert len(bundle["cols"]) == 108
        assert not {"txn_id", "ts", "is_fraud", "_card"} & set(bundle["cols"])
    with pytest.raises(FileExistsError):
        train(task, sample, sample, out)
