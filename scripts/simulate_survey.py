"""
Simulate a household nutrition survey of children aged 0-59 months.

SIMULATED DATA. This is not a real survey and its prevalences are not official
estimates for Sierra Leone or anywhere else. It exists so the analysis
pipeline (cleaning, WHO z-scores, prevalence, risk factors) can be shown
publicly without restricted survey data. The same notebook can be run on a
real DHS/MICS extract with the columns described in data/README.md.

How it works
  1. Draw each child's background (age, sex, district, residence, wealth,
     mother's education, recent diarrhoea, water source, breastfeeding).
  2. Draw a length/height-for-age z-score and a weight-for-height z-score whose
     means depend on those factors (for example, poorer households have lower HAZ).
  3. Convert the z-scores back to centimetres and kilograms with the WHO
     standards, and add measurement noise.
  4. Inject realistic data problems: missing values, unit and typing errors,
     implausible measurements and duplicate records.

Usage:  python scripts/simulate_survey.py [--n 4500] [--seed 2019]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.who_zscores import value_from_zscore  # noqa: E402

DISTRICTS = {  # district: (province, share of sample, district HAZ effect)
    "Western Area Urban": ("Western", .14, .35), "Western Area Rural": ("Western", .08, .15),
    "Kambia": ("North West", .05, -.15), "Karene": ("North West", .04, -.25), "Port Loko": ("North West", .08, -.10),
    "Bombali": ("North", .07, -.05), "Falaba": ("North", .03, -.30), "Koinadugu": ("North", .04, -.25),
    "Tonkolili": ("North", .07, -.15), "Bo": ("South", .08, .05), "Bonthe": ("South", .03, -.20),
    "Moyamba": ("South", .05, -.10), "Pujehun": ("South", .04, -.05), "Kailahun": ("East", .07, -.20),
    "Kenema": ("East", .08, -.05), "Kono": ("East", .05, -.15),
}


def simulate(n: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    names = list(DISTRICTS)
    p = np.array([DISTRICTS[d][1] for d in names]); p /= p.sum()
    district = rng.choice(names, n, p=p)
    urban_p = np.where(np.isin(district, ["Western Area Urban"]), .95,
                       np.where(np.isin(district, ["Western Area Rural", "Bo", "Kenema"]), .45, .2))
    residence = np.where(rng.random(n) < urban_p, "Urban", "Rural")
    # wealth quintile depends on residence (1 = poorest)
    w_shift = np.where(residence == "Urban", 1.2, -0.5)
    wealth = np.clip(np.round(3 + w_shift + rng.normal(0, 1.1, n)), 1, 5).astype(int)
    edu_score = 0.45 * (wealth - 3) + rng.normal(0, 1, n)
    mother_edu = np.select([edu_score < -0.3, edu_score < 0.7], ["No education", "Primary"], "Secondary or higher")
    age = rng.uniform(0, 60, n)
    sex = rng.choice(["Male", "Female"], n)
    diarrhoea = rng.random(n) < np.clip(.22 - .02 * (wealth - 3) - .06 * (age > 36), .05, .4)
    improved_water = rng.random(n) < np.clip(.55 + .09 * (wealth - 3) + .15 * (residence == "Urban"), .1, .97)
    breastfed = np.where(age < 24, rng.random(n) < .9, rng.random(n) < .05)

    # --- z-scores from the risk model ---
    age_curve = np.interp(age, [0, 6, 12, 18, 24, 36, 60], [-.35, -.6, -1.0, -1.35, -1.55, -1.5, -1.4])
    d_eff = np.array([DISTRICTS[d][2] for d in district])
    haz = (age_curve + d_eff + .17 * (wealth - 3) + np.select([mother_edu == "No education", mother_edu == "Primary"], [-.15, 0], .2)
           - .1 * (sex == "Male") - .1 * (~improved_water) + rng.normal(0, 1.15, n))
    whz = (-.35 + .06 * (wealth - 3) - .35 * diarrhoea - .25 * ((age > 6) & (age < 24))
           + rng.normal(0, .95, n))
    sx = np.where(sex == "Male", 1, 2)
    height = value_from_zscore("haz", np.clip(haz, -4.5, 4.5), sx, age)          # lying length < 24 mo
    weight = value_from_zscore("whz", np.clip(whz, -4, 4), sx, age, height)
    # measurement position as recorded by enumerators (some protocol errors)
    position = np.where(age < 24, np.where(rng.random(n) < .06, "H", "L"), np.where(rng.random(n) < .06, "L", "H"))
    height_recorded = height - np.where((age < 24) & (position == "H"), .7, 0) + np.where((age >= 24) & (position == "L"), .7, 0)
    height_recorded = np.round(height_recorded + rng.normal(0, .4, n), 1)
    weight = np.round(weight + rng.normal(0, .08, n), 1)

    df = pd.DataFrame({
        "child_id": [f"C{i:05d}" for i in range(1, n + 1)],
        "district": district,
        "province": [DISTRICTS[d][0] for d in district],
        "residence": residence,
        "wealth_quintile": wealth,
        "mother_education": mother_edu,
        "sex": sex,
        "age_months": np.round(age, 1),
        "weight_kg": weight,
        "height_cm": height_recorded,
        "measured": position,
        "diarrhoea_2wk": np.where(diarrhoea, "Yes", "No"),
        "improved_water": np.where(improved_water, "Yes", "No"),
        "currently_breastfed": np.where(breastfed, "Yes", "No"),
    })

    # --- inject realistic data-quality problems ---
    idx = rng.permutation(n)
    k = lambda frac: int(frac * n)
    a, b, c, d, e, f = np.split(idx[:k(.10)], 6)
    df.loc[a, "weight_kg"] = np.nan                                  # child not weighed
    df.loc[b, "height_cm"] = np.nan                                  # not measured (refused / absent)
    df.loc[c, "weight_kg"] = (df.loc[c, "weight_kg"] * 10).round(1)  # decimal-point slip (11.2 -> 112)
    df.loc[d, "height_cm"] = (df.loc[d, "height_cm"] / 10).round(1)  # entered in decimetres
    df.loc[e, "mother_education"] = np.nan
    df.loc[f, "age_months"] = df.loc[f, "age_months"] + 60           # birth year typed wrong (age > 59)
    dups = df.sample(25, random_state=seed)                          # records entered twice
    df = pd.concat([df, dups]).sample(frac=1, random_state=seed).reset_index(drop=True)
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=4500)
    ap.add_argument("--seed", type=int, default=2019)
    args = ap.parse_args()
    out = ROOT / "data" / "raw" / "child_nutrition_survey_simulated.csv"
    df = simulate(args.n, args.seed)
    df.to_csv(out, index=False, lineterminator="\n")
    print(f"wrote {len(df):,} rows to {out.relative_to(ROOT)}")
