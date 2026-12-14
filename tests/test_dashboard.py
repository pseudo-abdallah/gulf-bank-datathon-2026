import numpy as np

from dashboard import build_data as demo


def test_offline_snapshot():
    assert demo.OUTPUT.read_text(encoding="utf-8") == demo.serialize()


def test_synthetic_counts_and_units():
    d = demo.build()
    assert d["synthetic"] is True
    samples = demo.examples()
    for item, frame in zip([d["credit"], *d["fraud"]], samples, strict=True):
        n = len(frame)
        assert item["summary"]["n"] == sum(item["hist"]["counts"]) == n
        assert sum(b["n"] for b in item["tiers"]) == n
        assert all(key.startswith("DEMO-") for key, _ in item["top"])
        assert item["concentration"][-1] == [1.0, 1.0]
        assert np.all(np.diff(item["sweep"]["n"]) <= 0)
        p = frame.score
        expected = p if item["key"] == "credit" else 50 * p / (1 - p)
        assert abs(item["summary"]["sum"] - expected.sum()) < 0.001
    assert np.sum(d["compare"]["grid"]) == len(samples[1])
    assert set(samples[1].id) == set(samples[2].id)
    assert set(samples[2].id).isdisjoint(samples[3].id)
