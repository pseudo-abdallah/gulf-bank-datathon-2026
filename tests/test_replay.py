import pytest

from verify_replay import compare


def test_exact_comparison_is_order_and_format_independent(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    header = "account_id,p_default\n"
    a.write_text(header + "01,0.0100\n02,0.7\n")
    b.write_text(header + "02,.7\n01,1e-2\n")
    assert compare(a, b) == 2
    for bad in ["01,0.01\n01,.7", "01,.01", "01,.0100000001\n02,.7", "01,NaN\n02,.7", "01,1.1\n02,.7"]:
        b.write_text(header + bad)
        with pytest.raises(ValueError):
            compare(a, b)
