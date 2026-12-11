# Child Malnutrition Risk: Exploratory Data Analysis (Python)

[![tests](https://github.com/Jalloh3/malnutrition-risk-eda/actions/workflows/tests.yml/badge.svg)](https://github.com/Jalloh3/malnutrition-risk-eda/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![WHO Growth Standards](https://img.shields.io/badge/WHO-Child%20Growth%20Standards-0093D5)
![Data: simulated](https://img.shields.io/badge/data-simulated-B7860B)

An end-to-end analysis of undernutrition in children under five: **data-quality audit → cleaning → WHO z-scores → prevalence → risk factors → public health recommendations**.

**Notebook:** [`notebooks/malnutrition_eda.ipynb`](notebooks/malnutrition_eda.ipynb)

> **About the data.** The survey is **simulated** (4,525 records across Sierra Leone's 16 districts, made by [`scripts/simulate_survey.py`](scripts/simulate_survey.py)). It mirrors the structure of a DHS child file and includes realistic errors to clean. Real DHS microdata cannot be published. **The results describe the simulated sample, not official prevalence for Sierra Leone.** The z-scores use the **official WHO Child Growth Standards** tables, and the same notebook runs on a real DHS extract (see [`data/README.md`](data/README.md)).

## Questions
1. How common are stunting, wasting and underweight?
2. At what age does growth faltering begin?
3. Which household and child factors are linked to undernutrition?
4. Which districts carry the highest burden?

## Key findings (simulated sample)

![Prevalence](figures/01_prevalence.png)

| Indicator | Prevalence (95% CI) |
|---|---|
| Stunting (HAZ < −2) | **31.5%** (30.1–32.9) |
| Severe stunting (HAZ < −3) | 10.9% (10.0–11.9) |
| Underweight (WAZ < −2) | 18.7% (17.5–19.9) |
| Wasting (WHZ < −2) | 6.2% (5.5–6.9) |

1. **Growth faltering happens between 6 and 24 months.** Stunting rises from about 11% in the first six months to about 37% from age two, and does not recover. This is the complementary-feeding window.

   ![Growth faltering](figures/03_growth_faltering_by_age.png)

2. **There is a strong poverty gradient.** Stunting is 45% in the poorest quintile and 17% in the richest. After adjustment, the poorest children have **2.8× the odds** of stunting (95% CI 2.0–3.8).
3. **Mother's education matters.** Stunting is 40% when the mother has no education and 21% when she has secondary education or higher.

   ![Stunting by background](figures/04_stunting_by_background.png)

4. **Recent diarrhoea nearly doubles wasting** (10.1% vs 5.2%, relative risk 1.9).
5. **Burden is highest in Koinadugu (45%), Karene (40%) and Kailahun (39%).**

   ![Odds ratios](figures/07_stunting_odds_ratios.png)

**Recommendations:** infant and young child feeding support from 6 months; social protection for the poorest households linked to growth monitoring; diarrhoea prevention and treatment (ORS, zinc, water and sanitation) delivered together with nutrition screening; extra resources for the highest-burden districts.

## Methods

| Step | Details |
|---|---|
| Data-quality audit | Missing values, duplicates, ages outside 0–59 months, decimal-point and unit errors |
| Cleaning | Logged rule by rule. Implausible measurements are set to missing rather than deleting the child |
| WHO z-scores | [`src/who_zscores.py`](src/who_zscores.py): LMS method, length/height adjustment (±0.7 cm), WHO restricted rule beyond ±3 SD for weight indicators, WHO plausibility flags |
| Prevalence | Proportions with Wilson 95% confidence intervals |
| Bivariate analysis | Chi-square tests, trend tests across wealth and education, relative risk |
| Multivariable analysis | Logistic regression (statsmodels): adjusted odds ratios for age, sex, residence, wealth, mother's education, water source and diarrhoea |

The z-score module is tested against the WHO tables. A child at the WHO median scores 0; published medians and −2 SD cut-offs are reproduced; and the WHO rule beyond ±3 SD is applied ([`tests/`](tests/test_who_zscores.py)). GitHub Actions runs the tests and re-executes the whole notebook on every push.

## Limitations
- Simulated data: the method is the point, not the estimates.
- Cross-sectional design: associations are not causes.
- A real DHS analysis must use survey weights and the cluster design. The notebook explains how.

## Repository structure

```
notebooks/malnutrition_eda.ipynb   full analysis with outputs
src/who_zscores.py                 WHO Child Growth Standards z-scores
scripts/simulate_survey.py         reproducible simulated survey
data/raw/                          simulated survey (with errors)
data/processed/                    cleaned data with z-scores
data/who/                          official WHO LMS tables
figures/                           charts used above
tests/                             z-score tests
```

## Run it

```bash
pip install -r requirements.txt
python -m pytest tests                 # z-score tests
jupyter notebook notebooks/malnutrition_eda.ipynb
```

## Related work

This is the exploratory groundwork for my data science graduation project, **Predicting and Mapping Child Malnutrition Risk in Sierra Leone** (DHS 2019; machine learning with SHAP explanations), which is in progress. It builds on my BSc Public Health dissertation on factors affecting child malnutrition in Freetown.

## Author

**Mohamed Lamarana Jalloh**, Public Health & Data Analyst
[Portfolio](https://jalloh-m-l-portfolio.web.app) · [LinkedIn](https://www.linkedin.com/in/jalloh-mohamed-l-97b1bb1a6/) · [Email](mailto:jallohmohamedlamarana3@gmail.com)

## License

Code: [MIT](LICENSE). WHO growth standard tables © World Health Organization, used for analysis as published by WHO.
