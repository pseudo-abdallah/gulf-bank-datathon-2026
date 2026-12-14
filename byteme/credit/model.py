"""Submission-time credit ensemble. Training and prediction share the same encoders."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from .early import blend_current, fit_current
from .features import CREDIT_CATS, CreditData, model_columns, to_matrix
from .roll import blend_overdue, blend_timing, fit_overdue, fit_timing

CREDIT_FIRST_SNAP = "2024-06-30"


def make_model():
    return HistGradientBoostingClassifier(
        max_iter=200,
        learning_rate=0.05,
        max_leaf_nodes=15,
        min_samples_leaf=100,
        l2_regularization=2.0,
        early_stopping=False,
        random_state=42,
    )


def predict(bundle, rows):
    x = to_matrix(rows, bundle["cols"], bundle["cats"], bundle["levels"])
    p = bundle["model"].predict_proba(x)[:, 1]
    return 0.5 * (p + predict_hazard(bundle["hazard"], rows))


def predict_hazard(bundle, rows):
    """P(90+ within six months) = 1 - product over months k=1..6 of (1 - P(first reaching 90+ in month k))."""
    values = to_matrix(rows, bundle["cols"], bundle["cats"], bundle["levels"]).to_numpy(dtype=np.float32)
    x = np.column_stack((values, np.zeros(len(rows), dtype=np.float32)))
    survival = np.ones(len(rows))
    for month in range(1, 7):
        x[:, -1] = month
        survival *= 1 - bundle["model"].predict_proba(x)[:, 1]
    return 1 - survival


def fit_hazard(cd, cutoff):
    """Teammate's monthly hazard model: one row per account, snapshot and follow-up month, until the account first
    reaches 90+ or the cutoff. Uses only outcomes observed by `cutoff`; a missing month counts as not late."""
    end = cd.t(cutoff)
    months = [s for s in cd.months[:end] if s >= CREDIT_FIRST_SNAP]
    groups = []
    for snapshot in months:
        t = cd.t(snapshot)
        active = cd.alive(t)
        groups.append(
            (cd.features(t, cashflow=True).loc[active], cd.D[active, t + 1 : min(t + 7, end + 1)] >= 90)
        )
    cols = model_columns(groups[0][0])
    levels = {
        c: sorted(set().union(*(r[c].astype(str).unique() for r, _ in groups))) for c in CREDIT_CATS
    }
    n = sum(len(r) * fu.shape[1] for r, fu in groups)
    matrix, target, offset = (
        np.empty((n, len(cols) + 1), dtype=np.float32),
        np.empty(n, dtype=np.int8),
        0,
    )
    for rows, future in groups:
        values = to_matrix(rows, cols, CREDIT_CATS, levels).to_numpy(dtype=np.float32)
        at_risk = np.ones(len(rows), dtype=bool)
        for k, event in enumerate(future.T, start=1):
            stop = offset + at_risk.sum()
            matrix[offset:stop, :-1], matrix[offset:stop, -1], target[offset:stop] = (
                values[at_risk],
                k,
                event[at_risk],
            )
            at_risk &= ~event
            offset = stop
    model = make_model().set_params(max_iter=140, min_samples_leaf=180)
    model.fit(matrix[:offset], target[:offset])
    return {"model": model, "cols": cols, "cats": CREDIT_CATS, "levels": levels}


def training_months(months, cutoff):
    """Use only snapshots with six consecutive, observed month-ends by cutoff."""
    available = set(pd.to_datetime(months))
    cutoff = pd.Timestamp(cutoff)
    result = []
    for month in months:
        snapshot = pd.Timestamp(month)
        end = snapshot + pd.offsets.MonthEnd(6)
        if month >= CREDIT_FIRST_SNAP and end <= cutoff:
            followup = pd.date_range(snapshot + pd.offsets.MonthEnd(1), end, freq="ME")
            if len(followup) != 6 or not available.issuperset(followup):
                raise ValueError(f"Incomplete monthly history following {month}")
            result.append(month)
    return result


def credit_rows(cd, snaps):
    parts = []
    for s in snaps:
        t = cd.t(s)
        f = cd.features(t)
        f["default_6m"] = cd.labels(t)
        f["exposure_kwd"] = cd.B[:, t]
        f["snapshot"] = s
        parts.append(f[cd.alive(t)])
    return pd.concat(parts, ignore_index=True)


def fit(data, cutoff=None):
    cd = CreditData(data)
    cutoff = cutoff or cd.months[-1]
    snapshots = training_months(cd.months, cutoff)
    rows = credit_rows(cd, snapshots)
    cols = model_columns(rows)
    levels = {c: sorted(rows[c].astype(str).unique()) for c in CREDIT_CATS}
    x = to_matrix(rows, cols, CREDIT_CATS, levels)
    model = make_model().fit(x, rows.default_6m.astype(int))
    return {
        "model": model,
        "cols": cols,
        "cats": CREDIT_CATS,
        "levels": levels,
        "backend": "sklearn",
        "hazard": fit_hazard(cd, cutoff),
        "overdue": fit_overdue(cd, snapshots),
        "timing": fit_timing(cd, CREDIT_FIRST_SNAP, cutoff),
        "current": fit_current(cd, snapshots),
    }


def ensemble(bundle, cd, t, rows):
    p = predict(bundle, rows)
    p = blend_overdue(bundle["overdue"], cd, t, rows, p)
    p = blend_timing(bundle["timing"], cd, t, rows, p)
    return blend_current(bundle["current"], cd, t, rows, p)
