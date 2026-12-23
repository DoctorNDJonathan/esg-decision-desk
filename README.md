# ESG Decision Desk

**A decision-tree regressor simulator that teaches ESG analytics decisions in Python.**

Students play an analyst at an Indian asset manager launching an ESG fund. They build a decision tree that
predicts a company's ESG score (from a rating provider, "Rater A") from its BRSR Core disclosures, and use it
to shortlist companies scoring 60 or more. Across six rounds they make the decisions a working analyst makes,
Python runs every choice live, and the result is revealed on next year's held-back filers.

**All companies, KPIs and ratings are fictional.** Columns cover all nine attributes of SEBI's BRSR Core
(circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, 12 July 2023).

**Live app:** https://esg-decision-desk-busvfdtvo37dv2okyd9zjm.streamlit.app/ · **Course:** BANA (Business Analytics using Python), Module 5: decision trees

## What students learn
Every number below is produced by `scripts/verify_numbers.py` and asserted in `tests/` ([docs/verified_numbers.md](docs/verified_numbers.md)).

| Round | Decision | Lesson |
| --- | --- | --- |
| 1 Understand | Ishikawa (fishbone) of E, S, G causes; pick 3 of 8 charts; then univariate, bivariate and correlation heatmap for any column | Raw GHG intensity explains 28% of the score across all companies but 7% within a sector: compare like with like |
| 2 Prepare | Treat blank KPIs; engineer features | Blanks are missing not at random; fill-with-0 RMSE 10.04 vs median + "was blank" flag 9.00. Counting blank KPIs lowers best-depth validation RMSE to 8.82 (raw 9.00); sector-relative intensity does not help (9.27); a log builds the same tree |
| 3 Features | Choose columns (with cited evidence and a correlation heatmap) | `ESG_Fund_Ownership_Pct` is leakage: validation R² 0.92, next year 0.18 |
| 4 Model | Tune the decision tree (depth, min leaf) | Best depth 6 (validation R² 0.65); at depth 15 train R² 1.00, validation 0.52. Small leaves give falsely confident scores |
| 5 Evaluate | Set the shortlist cut-off | RMSE is not the decision: errors near 60 change the fund. For each wrong decision: the rules the tree followed, the smallest KPI change and the tree settings that would flip it |
| 6 Deploy | Score next year; pick a committee slide | Trees cannot extrapolate (renewables above 60% under-predicted by 5.5 points); Rater B correlates 0.54 with Rater A, so a model learns its rater, not the truth |
| What-if | Move one company's KPIs | Its path through the tree and the cheapest change that crosses the cut-off |

Two scores per student: **shortlist accuracy** on next year's filers and **decision quality** (2 points a round, 12 in all).
Students get **three attempts**: after Round 6 they can reopen any round; each attempt is saved as a version with
its decisions and scores, and the class leaderboard shows each student's best. A **Back** button on every round
lets them revisit earlier stages (locked rounds are read-only until a new attempt).
A personalised Colab notebook of the student's choices downloads at the end and reproduces the app's numbers.

## PromptEd 2026 submission
Professional Track entry. The submission documents are in [docs/submission/](docs/submission/):
[concept note](docs/submission/concept_note.md) · [teaching note](docs/submission/teaching_note.md) ·
[prompt log](docs/submission/prompt_log.md) · [form answers](docs/submission/form_answers.md) ·
[demo video script](docs/submission/demo_video_script.md). The full build history is in [docs/prompt_log.md](docs/prompt_log.md).

Why this design works in class:
- Active learning raises exam scores and lowers failure rates compared with lectures (Freeman et al., 2014).
- Simulation-based learning has a large positive effect on complex skills in higher education (Chernikova et al., 2020).
- Ranking on decision quality, not outcome, avoids rewarding luck (Baron & Hershey, 1988).

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py          # the app
pytest -q                     # every verified number, notebook = app, headless walkthrough
python scripts/generate_data.py && python scripts/verify_numbers.py   # rebuild data and numbers
```
Python 3.11 or 3.12. No API keys. Class logins use a class code and a name; no accounts or passwords are stored.

## Repository
```
app.py                 router (session state: round, decisions, locked)
config.py              seed, paths, cut-off, instructor passcode
engine/                plain Python, no Streamlit: raters, data, models, simulate, rules, scoring, notebook
rounds/                thin Streamlit screens r0–r6 + what-if, charts, shared UI
content/               debriefs and the "Show me the code" snippets
scripts/               generate_data.py, verify_numbers.py
data/                  companies.csv (600), next_year.csv (200), README.md (column dictionary)
docs/                  brief, rater methodology, verified numbers, prompt log
notebooks/             companion_colab.ipynb (instructor's completed run)
tests/                 engine tests + headless walkthrough
```

## Instructor notes
- **Instructor passcode.** In Streamlit Community Cloud, open the app's Settings → Secrets and add `INSTRUCTOR_CODE = "your-passcode"`. Without it the public default in `config.py` is used, which anyone reading this repo can see.
- **Running a class.** Sign in as Instructor, open a class, and read the six-character class code out to students. They choose Student, enter the code and their name. The desk shows each student's round, and after Round 6 their shortlist accuracy and decision-quality score.
- **Shocks.** From the desk you can announce: a tighter fund mandate (new cut-off), a withdrawn column (blank next year), a sector emissions restatement, a disclosure gap (weaker filers leave water and LTIFR blank; Rater A caps them at 45) or a controversy wave (Rater A caps at 50). Shocks change next year's filers only, so they bite in Round 6; students see them at once and can adapt any round they have not locked. The desk shows the effect on a reference model.
- **Leaderboard.** Students open "Class leaderboard" from the sidebar at any time, and see their rank on the Round 6 scorecard. It ranks on decision quality first and uses shortlist accuracy to break ties. The same board is on the desk's Results tab.
- **Limits.** Classes, students and shocks are kept in the app's memory, not a database. They reset when the app restarts or sleeps, so open the class shortly before the session. "Practise alone" needs no code.
- A careful path scores 12/12; keeping the leak, depth 15, fill-with-0 and a cut-off of 50 scores 1/12.
- The notebook loads data from this repository's `main` branch, so it works in Colab once this version is on `main`.

## References
- SEBI (2023). Circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, *BRSR Core*, 12 July 2023.
- SEBI (2023). Circular SEBI/HO/IMD/IMD-I-PoD1/P/CIR/2023/125, *ESG schemes*, 20 July 2023.
- Berg, F., Kölbel, J. F. & Rigobon, R. (2022). Aggregate confusion: The divergence of ESG ratings. *Review of Finance*, 26(6), 1315–1344.
- Baron, J. & Hershey, J. C. (1988). Outcome bias in decision evaluation. *Journal of Personality and Social Psychology*, 54(4), 569–579.
- Breiman, L., Friedman, J., Olshen, R. & Stone, C. (1984). *Classification and Regression Trees*. Wadsworth.
- Chernikova, O., Heitzmann, N., Stadler, M., Holzberger, D., Seidel, T. & Fischer, F. (2020). Simulation-based learning in higher education: A meta-analysis. *Review of Educational Research*, 90(4), 499–541.
- Freeman, S. et al. (2014). Active learning increases student performance in science, engineering, and mathematics. *PNAS*, 111(23), 8410–8415.
- Hastie, T., Tibshirani, R. & Friedman, J. (2009). *The Elements of Statistical Learning* (2nd ed.), ch. 9.2. Springer.
- Kaufman, S., Rosset, S., Perlich, C. & Stitelman, O. (2012). Leakage in data mining. *ACM TKDD*, 6(4).
- Little, R. J. A. & Rubin, D. B. (2019). *Statistical Analysis with Missing Data* (3rd ed.). Wiley.
- Rudin, C. (2019). Stop explaining black box machine learning models for high stakes decisions. *Nature Machine Intelligence*, 1, 206–215.
- Wachter, S., Mittelstadt, B. & Russell, C. (2018). Counterfactual explanations without opening the black box. *Harvard Journal of Law & Technology*, 31(2).

Author: Nikhil D Jonathan, XIME Bengaluru, in collaboration with Dr. Vijayalakshmi Iyengar, Professor, XIME Bengaluru · MIT licence
