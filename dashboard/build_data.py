"""Build the offline Byte me dashboard from deterministic, fictional scores only.

Adapted from the team's original build_data.py. No file or network inputs.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

OUTPUT = Path(__file__).with_name("demo.js")
SEED = 20261212


def examples():
    """Independent simulations. Only the two paired scoring scenarios share IDs."""
    rng = np.random.default_rng(SEED)

    def frame(kind, values):
        return pd.DataFrame({"id": [f"DEMO-{kind}{i:05d}" for i in range(len(values))], "score": values})

    def chance(x):
        return 1 / (1 + np.exp(-x))

    def priority(value):
        return value / (value + 50)

    n = 16000
    stress = rng.random(n) < 0.065
    credit = frame("A", chance(rng.normal(-4.65, 1.16, n) + 3.55 * stress))
    m = 40000
    risk = rng.normal(-7, 1.8, m) + 6 * (rng.random(m) < 0.015)
    amount = rng.lognormal(3.2, 1.1, m)
    original = frame("T", priority(chance(risk) * amount))
    revised = frame("T", priority(chance(risk + rng.normal(0, 1.25, m)) * amount))
    shock = rng.normal(-6.9, 1.5, m) + 5 * (rng.random(m) < 0.04)
    shifted = frame("N", priority(chance(shock) * rng.lognormal(2.65, 1.25, m)))
    return credit, original, revised, shifted


def r(x, d=6):
    return float(round(float(x), d))


def sig(x):
    return float(f"{float(x):.4g}")


def log_hist(p, lo, hi, nb):
    lp = np.log10(np.clip(p, 10**lo, 1))
    counts, _edges = np.histogram(lp, bins=nb, range=(lo, hi))
    return {"lo": lo, "hi": hi, "counts": counts.tolist()}


def concentration(p, weights):
    """Share of total weight captured by the riskiest x% of rows (log-spaced x)."""
    s = weights[np.argsort(-p)]
    cum = np.cumsum(s) / s.sum()
    n = len(s)
    xs = np.unique(
        np.concatenate([np.logspace(-4, 0, 60), [0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5]])
    )
    pts = []
    for x in xs:
        k = max(1, round(x * n))
        k = min(k, n)
        pts.append([r(k / n, 7), r(cum[k - 1], 5)])
    return [list(pair) for pair in dict(pts).items()]


def tiers(p, weights, cuts, names):
    out = []
    for i, name in enumerate(names):
        lo, hi = cuts[i], cuts[i + 1]
        m = (p >= lo) & (p < hi) if i < len(names) - 1 else (p >= lo)
        out.append({"name": name, "n": int(m.sum()), "expected": r(weights[m].sum(), 4)})
    return out


def sweep(p, weights):
    """Rows at or above each cut-off, and the sum of their weights."""
    t = np.unique(
        np.concatenate([np.logspace(-4, np.log10(0.99), 140), [0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9]])
    )
    t = np.unique(np.round(t, 7))
    s = np.sort(p)
    cum = np.concatenate([[0.0], np.cumsum(weights[np.argsort(-p)])])
    k = len(s) - np.searchsorted(s, t, side="left")
    return {"t": t.tolist(), "n": k.astype(int).tolist(), "s": [r(cum[i], 4) for i in k]}


def summary(p, weights):
    return {
        "n": len(p),
        "mean": r(p.mean(), 7),
        "median": r(np.median(p), 9),
        "sum": r(weights.sum(), 4),
        "p90": r(np.quantile(p, 0.9), 8),
        "p99": r(np.quantile(p, 0.99), 6),
        "p999": r(np.quantile(p, 0.999), 6),
        "max": r(p.max(), 6),
        "over": {str(t): int((p >= t).sum()) for t in (0.01, 0.1, 0.5, 0.9)},
    }


def top(df, idc, pc, k=25):
    t = df.nlargest(k, pc)
    return [[str(a), sig(b)] for a, b in zip(t[idc], t[pc])]


def profile(df, key, label):
    p = df.score.to_numpy()
    credit = key == "credit"
    # Sum default probabilities for credit. For fraud, undo the bounded
    # transformation before summing review values in KWD.
    weights = p if credit else 50 * p / (1 - p)
    if credit:
        cuts = [0, 0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 1.01]
        bands = ["< 1%", "1–2%", "2–5%", "5–10%", "10–25%", "25–50%", "≥ 50%"]
    else:
        cuts = [0, 1e-4, 1e-3, 1e-2, 0.1, 0.5, 0.9, 1.01]
        bands = ["< 0.01%", "0.01–0.1%", "0.1–1%", "1–10%", "10–50%", "50–90%", "≥ 90%"]
    return {
        "key": key,
        "label": label,
        "summary": summary(p, weights),
        "hist": log_hist(p, -4 if credit else -8, 0, 48 if credit else 64),
        "tiers": tiers(p, weights, cuts, bands),
        "concentration": concentration(p, weights),
        "sweep": sweep(p, weights),
        "top": top(df, "id", "score"),
    }


def compare(left, right):
    m = left.merge(right, on="id", validate="one_to_one")
    pa, pb = m.score_x.to_numpy(), m.score_y.to_numpy()
    la, lb = np.log10(np.clip(pa, 1e-8, 1)), np.log10(np.clip(pb, 1e-8, 1))
    grid, _, _ = np.histogram2d(la, lb, bins=40, range=[[-8, 0], [-8, 0]])
    ra, rb = pd.Series(pa).rank().to_numpy(), pd.Series(pb).rank().to_numpy()
    spearman = np.corrcoef(ra, rb)[0, 1]
    overlap = []
    for k in (100, 500, 1000, 5000):
        ta = set(np.argsort(-pa)[:k])
        tb = set(np.argsort(-pb)[:k])
        overlap.append({"k": k, "share": r(len(ta & tb) / k, 4)})
    ids = m["id"].to_numpy()
    movers = []
    for i in np.argsort(-np.where(np.maximum(pa, pb) >= 0.01, np.abs(pb - pa), -1))[:15]:
        movers.append([str(ids[i]), sig(pa[i]), sig(pb[i])])
    return {
        "a": "original",
        "b": "revised",
        "n": len(m),
        "grid": grid.astype(int).tolist(),
        "lo": -8,
        "hi": 0,
        "spearman": r(spearman, 4),
        "overlap": overlap,
        "movers": movers,
        "flagged": {
            "a": int((pa >= 0.5).sum()),
            "b": int((pb >= 0.5).sum()),
            "both": int(((pa >= 0.5) & (pb >= 0.5)).sum()),
        },
    }


def build():
    credit, original, revised, shifted = examples()
    return {
        "synthetic": True,
        "seed": SEED,
        "credit": profile(credit, "credit", "Credit"),
        "fraud": [
            profile(original, "original", "Original"),
            profile(revised, "revised", "Revised"),
            profile(shifted, "newport", "New portfolio"),
        ],
        "compare": compare(original, revised),
    }


def serialize():
    return "window.DASH = " + json.dumps(build(), separators=(",", ":"), allow_nan=False) + ";\n"


if __name__ == "__main__":
    OUTPUT.write_text(serialize(), encoding="utf-8", newline="\n")
