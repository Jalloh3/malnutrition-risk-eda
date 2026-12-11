"""Checks for the WHO z-score module. Run: python -m pytest tests  (or python tests/test_who_zscores.py)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.who_zscores import (_table, adjust_height, value_from_zscore,  # noqa: E402
                             zscore_from_value)


def test_median_is_zero():
    """A child exactly at the WHO median has z = 0 for every indicator."""
    t = _table("lenanthro")
    row = t[(t.sex == 1) & (t.age == 730)].iloc[0]   # boy, 24 months
    assert abs(zscore_from_value("haz", [row.m], [1], [730 / 30.4375])[0]) < 0.01
    w = _table("weianthro")
    row = w[(w.sex == 2) & (w.age == 365)].iloc[0]   # girl, 12 months
    assert abs(zscore_from_value("waz", [row.m], [2], [365 / 30.4375])[0]) < 0.01


def test_published_medians():
    """WHO medians at birth: boys 49.9 cm / 3.3 kg, girls 49.1 cm / 3.2 kg."""
    t, w = _table("lenanthro"), _table("weianthro")
    assert round(t[(t.sex == 1) & (t.age == 0)].m.iloc[0], 1) == 49.9
    assert round(t[(t.sex == 2) & (t.age == 0)].m.iloc[0], 1) == 49.1
    assert round(w[(w.sex == 1) & (w.age == 0)].m.iloc[0], 1) == 3.3
    assert round(w[(w.sex == 2) & (w.age == 0)].m.iloc[0], 1) == 3.2


def test_round_trip():
    """value_from_zscore and zscore_from_value are inverses inside +/-3 SD."""
    rng = np.random.default_rng(1)
    age = rng.uniform(0, 59, 500)
    sex = rng.integers(1, 3, 500)
    z = rng.uniform(-2.9, 2.9, 500)
    for ind in ("haz", "waz"):
        y = value_from_zscore(ind, z, sex, age)
        assert np.allclose(zscore_from_value(ind, y, sex, age), z, atol=0.02)
    h = value_from_zscore("haz", np.zeros(500), sex, age)
    y = value_from_zscore("whz", z, sex, age, h)
    assert np.allclose(zscore_from_value("whz", y, sex, age, h), z, atol=0.02)


def test_restricted_rule_beyond_3sd():
    """Beyond -3 SD the WHO rule keeps weight z-scores monotonic and finite."""
    w = _table("weianthro")
    r = w[(w.sex == 1) & (w.age == 548)].iloc[0]
    sd = lambda k: r.m * (1 + r.l * r.s * k) ** (1 / r.l)
    z = zscore_from_value("waz", [sd(-3), sd(-3) - (sd(-2) - sd(-3))], [1], [548 / 30.4375])
    assert abs(z[0] + 3) < 0.01 and abs(z[1] + 4) < 0.01


def test_height_adjustment():
    adj = adjust_height([80, 80, 90, 90], [18, 18, 30, 30], ["L", "H", "H", "L"])
    assert list(adj) == [80, 80.7, 90, 89.3]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
    print("all z-score tests passed")
