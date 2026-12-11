"""
WHO Child Growth Standards (2006) z-scores for children aged 0-59 months.

Implements the LMS method used by WHO Anthro, with the reference tables from
the WHO's own repository (https://github.com/WorldHealthOrganization/anthro,
folder data-raw/growthstandards), stored in data/who/.

Indicators
    haz  length/height-for-age   -> stunting  (haz < -2)
    waz  weight-for-age          -> underweight (waz < -2)
    whz  weight-for-length/height -> wasting   (whz < -2)

Details that follow the WHO method:
  * z = ((y / M) ** L - 1) / (L * S)
  * For weight-based indicators, values beyond +/-3 SD use the WHO "restricted
    application" rule (the distance between 2 and 3 SD is used as the unit),
    because weight distributions are skewed.
  * Length is used under 24 months and height from 24 months. A child under 2
    measured standing gets +0.7 cm; a child of 2 or more measured lying gets -0.7 cm.
  * Weight-for-length below 24 months, weight-for-height from 24 months.
  * Biologically implausible values are flagged with the WHO limits:
    haz < -6 or > 6, waz < -6 or > 5, whz < -5 or > 5.

Usage
    from src.who_zscores import add_zscores
    df = add_zscores(df, age_months="age_months", sex="sex", weight="weight_kg",
                     height="height_cm", position="measured")
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

WHO_DIR = Path(__file__).resolve().parents[1] / "data" / "who"
DAYS_PER_MONTH = 30.4375
FLAG_LIMITS = {"haz": (-6, 6), "waz": (-6, 5), "whz": (-5, 5)}


@lru_cache(maxsize=None)
def _table(name: str) -> pd.DataFrame:
    return pd.read_csv(WHO_DIR / f"{name}.txt", sep="\t")


def _lms_lookup(table: str, key: str, sex: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """L, M and S for each child, by sex and age (days) or length/height (cm, linear interpolation)."""
    t = _table(table)
    L, M, S = (np.full(len(x), np.nan) for _ in range(3))
    for s in (1, 2):
        sub = t[t.sex == s].sort_values(key)
        idx = (sex == s) & ~np.isnan(x) & (x >= sub[key].min()) & (x <= sub[key].max())
        for col, out in (("l", L), ("m", M), ("s", S)):
            out[idx] = np.interp(x[idx], sub[key].to_numpy(), sub[col].to_numpy())
    return L, M, S


def _z(y: np.ndarray, L: np.ndarray, M: np.ndarray, S: np.ndarray, restricted: bool) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        z = ((y / M) ** L - 1) / (L * S)
        if restricted:  # WHO adjustment for weight-based indicators beyond +/-3 SD
            sd = lambda k: M * (1 + L * S * k) ** (1 / L)
            hi, lo = z > 3, z < -3
            z = np.where(hi, 3 + (y - sd(3)) / (sd(3) - sd(2)), z)
            z = np.where(lo, -3 + (y - sd(-3)) / (sd(-2) - sd(-3)), z)
    return z


def zscore_from_value(indicator: str, y, sex, age_months=None, height_cm=None) -> np.ndarray:
    """Z-score for one indicator. sex: 1 = male, 2 = female. height_cm is the adjusted length/height."""
    y = np.asarray(y, dtype=float)
    sex = np.asarray(sex, dtype=int)
    if indicator == "haz":
        days = np.round(np.asarray(age_months, float) * DAYS_PER_MONTH)
        return _z(y, *_lms_lookup("lenanthro", "age", sex, days), restricted=False)
    if indicator == "waz":
        days = np.round(np.asarray(age_months, float) * DAYS_PER_MONTH)
        return _z(y, *_lms_lookup("weianthro", "age", sex, days), restricted=True)
    if indicator == "whz":
        age = np.asarray(age_months, float)
        h = np.asarray(height_cm, float)
        wfl = _lms_lookup("wflanthro", "length", sex, h)
        wfh = _lms_lookup("wfhanthro", "height", sex, h)
        under2 = age < 24
        L, M, S = (np.where(under2, a, b) for a, b in zip(wfl, wfh))
        return _z(y, L, M, S, restricted=True)
    raise ValueError(f"unknown indicator {indicator!r}")


def value_from_zscore(indicator: str, z, sex, age_months=None, height_cm=None) -> np.ndarray:
    """Inverse of the LMS formula (within +/-3 SD): the measurement that has a given z-score."""
    z, sex = np.asarray(z, float), np.asarray(sex, int)
    if indicator in ("haz", "waz"):
        days = np.round(np.asarray(age_months, float) * DAYS_PER_MONTH)
        L, M, S = _lms_lookup("lenanthro" if indicator == "haz" else "weianthro", "age", sex, days)
    else:
        age, h = np.asarray(age_months, float), np.asarray(height_cm, float)
        wfl, wfh = _lms_lookup("wflanthro", "length", sex, h), _lms_lookup("wfhanthro", "height", sex, h)
        L, M, S = (np.where(age < 24, a, b) for a, b in zip(wfl, wfh))
    return M * (1 + L * S * z) ** (1 / L)


def adjust_height(height_cm, age_months, position) -> np.ndarray:
    """WHO length/height adjustment: lying ('L') vs standing ('H') measurement."""
    h, age, pos = np.asarray(height_cm, float), np.asarray(age_months, float), np.asarray(position, dtype=object)
    adj = np.where((age < 24) & (pos == "H"), 0.7, 0.0) + np.where((age >= 24) & (pos == "L"), -0.7, 0.0)
    return h + adj


def add_zscores(df: pd.DataFrame, age_months: str, sex: str, weight: str, height: str, position: str) -> pd.DataFrame:
    """Return a copy of df with haz, waz, whz, WHO implausibility flags and the standard indicators."""
    out = df.copy()
    sx = out[sex].map({"Male": 1, "Female": 2, 1: 1, 2: 2}).to_numpy()
    h_adj = adjust_height(out[height], out[age_months], out[position])
    out["height_adj_cm"] = h_adj
    out["haz"] = zscore_from_value("haz", h_adj, sx, out[age_months])
    out["waz"] = zscore_from_value("waz", out[weight], sx, out[age_months])
    out["whz"] = zscore_from_value("whz", out[weight], sx, out[age_months], h_adj)
    for ind, (lo, hi) in FLAG_LIMITS.items():
        out[f"{ind}_flag"] = (out[ind] < lo) | (out[ind] > hi)
        out[ind] = out[ind].round(2)
    valid = lambda ind: out[ind].notna() & ~out[f"{ind}_flag"]
    out["stunted"] = np.where(valid("haz"), out.haz < -2, np.nan)
    out["severely_stunted"] = np.where(valid("haz"), out.haz < -3, np.nan)
    out["underweight"] = np.where(valid("waz"), out.waz < -2, np.nan)
    out["wasted"] = np.where(valid("whz"), out.whz < -2, np.nan)
    out["severely_wasted"] = np.where(valid("whz"), out.whz < -3, np.nan)
    return out
