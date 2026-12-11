# Data

| Folder | Contents |
|---|---|
| `raw/child_nutrition_survey_simulated.csv` | **Simulated** survey, 4,525 records including injected errors (made by `scripts/simulate_survey.py`) |
| `processed/child_nutrition_zscores.csv` | Cleaned records with WHO z-scores and indicators (written by the notebook) |
| `who/*.txt` | Official WHO Child Growth Standards LMS tables, from the [WHO Anthro repository](https://github.com/WorldHealthOrganization/anthro/tree/master/data-raw/growthstandards) |

## Data dictionary (raw file)

| Column | Type | Description |
|---|---|---|
| `child_id` | text | Record identifier |
| `district`, `province` | text | One of Sierra Leone's 16 districts, and its province |
| `residence` | Urban / Rural | Place of residence |
| `wealth_quintile` | 1–5 | Household wealth quintile (1 = poorest) |
| `mother_education` | No education / Primary / Secondary or higher | Mother's highest level of education |
| `sex` | Male / Female | Child's sex |
| `age_months` | number | Age in months (0–59.9) |
| `weight_kg` | number | Weight, kg |
| `height_cm` | number | Length or height, cm, as measured |
| `measured` | L / H | Measured lying (L, length) or standing (H, height) |
| `diarrhoea_2wk` | Yes / No | Diarrhoea in the two weeks before the survey |
| `improved_water` | Yes / No | Household uses an improved drinking-water source |
| `currently_breastfed` | Yes / No | Child is currently breastfed |

## Using a real DHS file instead

Map the DHS child (KR) variables to the columns above. Typical sources: age `hw1`, sex `b4`, weight `hw2` (÷10), height `hw3` (÷10), position `hw15`, residence `v025`, wealth `v190`, education `v106`, diarrhoea `h11`, water `v113`, breastfeeding `m4`, district `sdist`/`shdist`. Real DHS data is free for research but requires registration at dhsprogram.com, and must not be uploaded to a public repository.
