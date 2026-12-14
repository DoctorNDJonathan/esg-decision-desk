# ESG Rating Desk — build brief for Claude Code

A decision-tree **regressor** simulator for MBA students: predict a company's ESG score from BRSR Core–style
disclosures, then use it to shortlist companies for an ESG fund. Sister app to **EV Decision Desk**
(github.com/DoctorNDJonathan/ev-decision-desk) — reuse its architecture, conventions and design system.

Author: Nikhil D Jonathan, XIME Bengaluru · Course: BANA (Business Analytics using Python), Module 5 decision trees.

---

## 0. Decisions already taken (edit before starting if you disagree)

| Decision | Default chosen | Alternatives |
| --- | --- | --- |
| Purpose | BANA classroom tool (Module 5); not a PromptEd 2026 entry | Second PromptEd entry |
| Data | **Synthetic**, generated from a documented rating method (fully open source) | Real BRSR XBRL filings + synthetic ratings |
| Hosting | **Changed 13 Dec 2026 (Nikhil):** rebuild inside the existing repo `ev-decision-desk`, on branch `claude/project-thread-n7zuxo`. Main (the live EV app, PromptEd entry) stays untouched until Nikhil approves a merge. | Separate repo `esg-rating-desk`; second "desk" inside the EV app (multipage) |
| Stack | Python 3.11/3.12, Streamlit ≥ 1.50, pandas, numpy, scikit-learn ≥ 1.5, plotly, nbformat, pytest | — |

If any default changes, stop and update this table before writing code.

---

### Changes made in Phase 1 (to pass the acceptance checks; see docs/prompt_log.md)
- **Leak column:** `ESG_Index_Member` (Yes/No, score ≥ 65) gave validation R² of only about 0.77, not "near-perfect".
  Replaced by `ESG_Fund_Ownership_Pct` (ESG funds' year-end holding, computed from the Rater A score; blank next year).
- **Rater A:** sector materiality weights (heavy 65/20/15, IT & banking 15/40/45, others 40/30/30) instead of a flat
  40/30/30; three gates (2+ controversies → max 50; not assured → max 75; KPI blank → max 45); transition bonus
  (+0.35 per renewable % above 40); noise N(0, 5) instead of N(0, 3). Full method: docs/rater_methodology.md.
- **Data:** many office-sector firms report LTIFR = 0; office firms leave LTIFR blank more often.
- **13 Dec (Nikhil):** all nine BRSR Core attributes with headline indicators: 22 columns added (37 inputs in all).
  Rater A and B score some of them. Best tree depth moved from 7 to 6; all 7 checks still pass.

## 1. Working rules (non-negotiable)

1. **Every number shown in the app or written in a document comes from code that was run.** Record them in
   `docs/verified_numbers.md` + `docs/verified_numbers.json` and assert them in `tests/`.
2. **No API keys, no login.** Judges and students must open the public link cold.
3. **`engine/` is plain Python (no Streamlit).** Round screens are thin UI that call `engine/`, so the
   "Show me the code" panel, the notebook export and the tests reuse the same functions.
4. **Work one phase at a time. Stop after each phase**, report the acceptance checks, and wait for approval.
5. After each phase append a row to `docs/prompt_log.md`: date · model · prompt summary · output · what changed and why.
6. Ask before deleting or overwriting any file. Never commit `.venv/`, raw downloads or secrets.
7. pandas 3 stores text as a `str` dtype: select categoricals with `make_column_selector(dtype_exclude="number")`
   and test types with `pd.api.types.is_numeric_dtype`, never `dtype == object`.
8. All money in INR; all scores 0–100. Say in the UI that companies and ratings are fictional.

---

## 2. The story

The student is an analyst at an Indian asset management company launching an ESG fund. SEBI's July 2023
circular requires an ESG scheme to invest at least 65% of AUM in companies reporting comprehensive BRSR with
assurance on BRSR Core. Some listed companies have an ESG score from rating provider **"Rater A"**; many new
filers do not. The student builds a **decision tree regressor** that predicts the Rater A score from BRSR data,
and companies predicted at or above the **fund cut-off (default 60)** join the shortlist.

Why a tree: rating methods are threshold rules, which trees learn naturally, and a tree's rules can be read
aloud to an investment committee (Rudin, 2019).

---

## 3. Data specification (synthetic, seeded)

### 3.1 Companies
- **600 companies "this year"** → `data/companies.csv` (students model on these; 75/25 train/validation split, seed 42).
- **200 companies "next year's new filers"** → `data/next_year.csv` (hidden until Round 6).
- **8 sectors** with realistic size: IT services, Banking & financials, FMCG, Pharma, Auto, Cement, Steel & metals, Power & utilities.
- Market-cap band: Large / Mid / Small.

### 3.2 Inputs (one row per company, one year), modelled on SEBI's 9 BRSR Core attributes

| Pillar | Column | Unit / type | Generation notes |
| --- | --- | --- | --- |
| E | `GHG_Intensity` | tCO2e per ₹ crore revenue (Scope 1+2) | Lognormal, sector-specific medians (cement, steel, power ≫ IT, banking) |
| E | `Energy_Intensity` | GJ per ₹ crore | Correlated with GHG |
| E | `Renewable_Energy_Pct` | % | 0–60% this year (cap at 60); next year up to 90% (see trap 6) |
| E | `Water_Intensity` | KL per ₹ crore | Sector-specific |
| E | `Waste_Recycled_Pct` | % | 10–95% |
| E | `Scope3_Disclosed` | Yes/No | ~42% Yes |
| S | `LTIFR` | injuries per million hours | Higher in heavy industry |
| S | `Women_Workforce_Pct` | % | 5–45%, sector-specific |
| S | `MSME_Sourcing_Pct` | % of purchases | 5–50% |
| S | `Consumer_Complaints` | count per ₹ 1,000 crore revenue | Poisson |
| G | `Independent_Directors_Pct` | % | 33–75% |
| G | `Related_Party_Share_Pct` | % of purchases + sales | 0–40% ("openness of business") |
| G | `BRSR_Core_Assured` | Yes/No | Large caps more often Yes |
| G | `Controversies` | count, last 3 yrs | Poisson, mostly 0–2 |
| Context | `Sector`, `Market_Cap_Band` | categorical | — |

**Missing disclosures (planted):** about 15% of `Water_Intensity` and about 10% of `LTIFR` left blank, mostly
among weaker performers (missing not at random).

### 3.3 Target — Rater A score (documented, fictional method)

Write the method in `docs/rater_methodology.md` and implement it in `engine/raters.py`:

- **E (40%)**: sector-relative percentile of GHG, energy and water intensity (lower is better); renewables
  threshold bonus (+8 if > 40%, +4 if 20–40%); waste recycled.
- **S (30%)**: LTIFR penalty (−10 if > 1.0; +5 if < 0.3); women ≥ 30% (+6); MSME sourcing; complaints.
- **G (30%)**: independent directors ≥ 50% (+8); related-party share > 20% (−8); assured (+5);
  −5 per controversy (cap −15).
- **Missing KPI = worst in sector** (Rater A penalises non-disclosure).
- Add noise N(0, 3); clip to 0–100. Aim for a mean of about 55, SD about 15.

### 3.4 Rater B score (for the Round 6 reveal only)
A different **scope and weighting**: E 60 / S 20 / G 20; **absolute** (not sector-relative) intensities;
ignores MSME sourcing; rewards Scope 3 disclosure; missing KPI = sector median.
**Calibrate so corr(Rater A, Rater B) is between 0.45 and 0.65**, in the 38–71% range Berg, Kölbel & Rigobon
(2022) report for real providers.

### 3.5 Planted leakage
`ESG_Index_Member` (Yes/No) = Rater A score ≥ 65, with 5% of labels flipped. Decided *from* the rating.
In `next_year.csv` it is blank for every row (new filers are not yet in any index).

---

## 4. The six rounds (plus a brief and a what-if screen)

| Round | Student decision | Planted trap → lesson | Shown result |
| --- | --- | --- | --- |
| 0 Brief | Read the mandate (SEBI 65% rule, cut-off 60, fictional data) | — | Company count, sectors |
| 1 Understand | Pick 3 of 8 charts | **Sector confound**: raw GHG intensity looks strongly predictive, but sector drives both emissions and score | Charts; debrief names the useful ones |
| 2 Prepare | Missing values: drop rows / fill 0 / median / median + "was missing" flag | **Non-disclosure ≠ clean.** Filling intensity with 0 rewards silence; the flag captures it | Validation RMSE per option (from Round 4 model) |
| 3 Features | Choose columns (all ticked by default, leak included) | **Leakage**: `ESG_Index_Member` | Locked; consequence revealed in Round 6 |
| 4 Model | Mean baseline · linear regression · decision tree (depth slider 1–15, min leaf slider) | **Overfitting**: train R² → ~1.0 as depth grows while validation falls; small leaves give falsely confident predictions | Train vs validation RMSE/R² curve by depth; tree drawn as IF–THEN rules; leaf sizes |
| 5 Evaluate | Set the fund cut-off (default 60) and accept or reject the model | **RMSE vs the decision**: errors near the cut-off are what change the shortlist | RMSE, MAE, R²; wrongly included / wrongly excluded counts; error by sector |
| 6 Deploy | Score next year's filers; pick a slide for the investment committee | **(a) Extrapolation**: companies with renewables above 60% get flat predictions. **(b) Rater divergence**: re-score with Rater B and the shortlist changes | Next-year metrics; leakage reveal if used; overlap of A vs B shortlists; scorecard; notebook download |
| What-if | Move one company's KPI sliders | **Counterfactual advice**: the cheapest change that crosses the cut-off | Live path through the tree + predicted score |

**Two scores per student**, as in EV Decision Desk: a *shortlist accuracy* score on next year's companies
(correct inclusions/exclusions against Rater A) and a *decision-quality* score of 2 points per round (12 total).
The rubric lives in `engine/scoring.py`.

---

## 5. Repository layout (mirror EV Decision Desk)

```
esg-rating-desk/
├── app.py                  # router: st.session_state round, decisions, locked
├── config.py               # seed, paths, cut-off, sector list, INSTRUCTOR_CODE
├── engine/
│   ├── raters.py           # Rater A and Rater B scoring methods
│   ├── data.py             # load, validation split, feature selection
│   ├── models.py           # baseline / linear / tree pipelines (imputer options)
│   ├── simulate.py         # run(decisions) -> Result (val, next, train metrics)
│   ├── rules.py            # tree -> readable IF–THEN rules; path for one company
│   ├── scoring.py          # 12-point rubric + shortlist accuracy
│   └── notebook.py         # personalised .ipynb via nbformat
├── rounds/                 # common.py, charts.py, r0_brief … r6_deploy, whatif.py
├── content/                # debriefs.py, code_snippets.py
├── scripts/                # generate_data.py, verify_numbers.py
├── data/                   # companies.csv, next_year.csv, README.md (column dictionary, fictional notice)
├── docs/                   # rater_methodology.md, verified_numbers.md/.json, prompt_log.md
├── notebooks/              # companion_colab.ipynb (sample completed run)
├── tests/                  # test_engine.py, test_app_walkthrough.py (streamlit AppTest)
├── .streamlit/config.toml  # design-system theme
├── requirements.txt, README.md, LICENSE (MIT), CLAUDE.md, .gitignore
```

**Design system ("Nikhil D Jonathan"):** primary `#B5562F` (terracotta-500), page `#F8F3EA` (earth-50),
sidebar `#F0E7D8` (earth-100), text `#221B15` (earth-900), data series `#25707B` (lagoon-500),
muted `#857259`, grid `#E3D6C1`, success `#3F6F4B`, danger `#B23A22`. Debrief boxes: background `#EBF4F5`,
border `#A0C9CF`. Copy the EV app's `.streamlit/config.toml` and `rounds/common.py` styling.

---

## 6. Phases, with acceptance checks (stop after each)

### Phase 1 — Generate and verify the data
- `scripts/generate_data.py` (seeded) writes both CSVs; `docs/rater_methodology.md` documents both raters.
- `scripts/verify_numbers.py` writes `docs/verified_numbers.json/.md`.

**Acceptance checks**
- [ ] Rater A mean ≈ 55, SD ≈ 15; about 35–45% of companies at or above 60.
- [ ] corr(Rater A, Rater B) between 0.45 and 0.65; shortlists (≥ 60) overlap by no more than about 70%.
- [ ] Depth curve: validation RMSE is lowest at a moderate depth (about 4–7); at depth 15 train R² > 0.95 while validation R² is clearly lower.
- [ ] With the leak: validation looks near-perfect; next year (leak blank) performance falls sharply.
- [ ] Sector confound: raw `GHG_Intensity` alone has a high univariate signal that drops sharply within sector.
- [ ] Extrapolation: next-year companies with renewables > 60% are under-predicted on average (report the gap).
- [ ] Missing values: "fill with 0" gives a visibly worse RMSE than "median + flag".

If any check fails, adjust the generator, not the checks, and record why in the prompt log.

### Phase 2 — Engine and tests
`raters.py`, `models.py`, `simulate.py`, `rules.py`, `scoring.py`, `code_snippets.py`, `notebook.py`.
- [ ] `pytest` reproduces every number in `verified_numbers.json`.
- [ ] A test runs the notebook snippets and gets the **same** next-year metrics as `simulate.run` (to 1e-9).
- [ ] `rules.py` prints a depth-3 tree as readable rules, and returns the decision path for any single company.

### Phase 3 — Screens
Seven screens + what-if, same pattern as EV: decide → **Lock decision** → result → "Show me the code" → debrief → **Next round**.
- [ ] Headless `AppTest` walkthrough of a careful path scores 12/12; a careless path (leak kept, depth 15, fill 0) scores ≤ 3/12 and shows the leakage debrief.
- [ ] Screenshot every round with Playwright and check charts have axis titles with units and readable labels.

### Phase 4 — Polish
README (live link placeholder, what students learn, how to run, instructor notes, references),
sample `notebooks/companion_colab.ipynb` that runs end to end, instructor passcode notes.
- [ ] Sample notebook runs and matches the app's numbers.

### Phase 5 — Deploy
Nikhil pushes to GitHub and deploys on Streamlit Community Cloud (Python 3.12, `app.py`).
- [ ] Cold test of the public link in a private window; add the link to the README.

---

## 7. Debrief lessons (plain language, one business lesson each)
1. Look at the outcome's spread and the sector mix before anything else; compare like with like.
2. Ask *why* a value is missing; silence is not a zero.
3. For every column ask: *would I know this before the rating exists?*
4. A deeper tree memorises; validation tells you when to stop. Trust a leaf only as far as its sample size.
5. Judge the model by the decisions it changes (the shortlist), not only by RMSE.
6. Trees cannot predict beyond what they have seen; and a model learns **its rater's method**, not the truth
   about sustainability. Two raters, two different funds.

---

## 8. References (cite in README and debriefs where relevant)
- SEBI (2023). Circular SEBI/HO/IMD/IMD-I-PoD1/P/CIR/2023/125, *New category of Mutual Fund schemes for ESG investing and related disclosures*, 20 July 2023.
- SEBI (2023). Circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, *BRSR Core — framework for assurance and ESG disclosures for value chain*, 12 July 2023.
- Berg, F., Kölbel, J. F. & Rigobon, R. (2022). Aggregate confusion: The divergence of ESG ratings. *Review of Finance*, 26(6), 1315–1344. https://doi.org/10.1093/rof/rfac033
- Breiman, L., Friedman, J., Olshen, R. & Stone, C. (1984). *Classification and Regression Trees*. Wadsworth.
- Hastie, T., Tibshirani, R. & Friedman, J. (2009). *The Elements of Statistical Learning* (2nd ed.), ch. 9.2. Springer.
- Rudin, C. (2019). Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead. *Nature Machine Intelligence*, 1, 206–215.
- Kaufman, S., Rosset, S., Perlich, C. & Stitelman, O. (2012). Leakage in data mining. *ACM Transactions on Knowledge Discovery from Data*, 6(4).

---

## 9. First prompt to start Claude Code
> Read ESG_RATING_DESK_BRIEF.md. Confirm the decisions in section 0, then do Phase 1 only.
> Stop and show me the Phase 1 acceptance checks with the actual numbers.
