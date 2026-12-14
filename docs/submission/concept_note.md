# ESG Decision Desk: Concept Note

**PromptEd 2026 · Professional Track** · Nikhil D Jonathan, XIME Bengaluru
Live app: https://esg-decision-desk-busvfdtvo37dv2okyd9zjm.streamlit.app/ · Source: https://github.com/DoctorNDJonathan/esg-decision-desk

## 1. The problem addressed
- Business students learn decision trees as code, but rarely practise the *judgements* around the code: which data to trust, which column leaks the answer, how deep to grow the tree, and what cut-off to use [1][2].
- ESG ratings are a live business problem in India. SEBI requires listed firms to file BRSR Core [3], and SEBI's ESG schemes must invest at least 65% of assets in firms with assured BRSR Core [4].
- Ratings from different providers disagree: across six major raters, correlations range from 0.38 to 0.71 [5]. Analysts must learn that a model learns *its* rater, not the truth.
- Common analytics errors are invisible in class datasets: data leakage [6], data that are missing not at random [7] and a shift between training data and next year's data [8].

## 2. The target learners
- MBA and PGDM students in a first Python analytics course (BANA, Module 5: decision trees).
- Instructors who want a ready-to-run, 60–75 minute session with an answer key.
- Practitioners in fund houses, ESG research and consulting, through a no-login "Practise alone" mode.

## 3. The idea behind the artefact
- Students play an analyst at **Grace Asset Management** (a fictional fund house) launching an ESG fund.
- They build a **decision-tree regressor** that predicts a rater's ESG score from 37 BRSR Core-style inputs, and shortlist companies predicted at 60 or above.
- Six rounds follow CRISP-DM [9]: Understand → Prepare → Features → Model → Evaluate → Deploy, plus a what-if screen.
- Each round plants one real trap, shown with verified numbers:

| Round | Trap | What the data show |
| --- | --- | --- |
| 1 Understand | Sector confound | GHG intensity explains 28% of the score overall, 7% within a sector |
| 2 Prepare | Missing not at random [7] | Fill-with-0 RMSE 10.04 vs median + "was blank" flag 9.00 |
| 3 Features | Leakage [6] | Leak column: validation R² 0.92, next year 0.18 |
| 4 Model | Overfitting [10] | Best depth 6 (validation R² 0.65); depth 15 train R² 1.00, validation 0.52 |
| 5 Evaluate | RMSE is not the decision | Errors near the cut-off change the fund |
| 6 Deploy | Trees cannot extrapolate [10] | Firms above 60% renewables under-predicted by 5.5 points |

- **Two scores.** Shortlist accuracy on 200 held-back next-year filers, and a 12-point decision-quality score. The leaderboard ranks on decision quality first, to avoid outcome bias [11].
- **Classroom features.** Instructor and student logins with a 6-character class code; five instructor "shocks" (dataset shift [8]); a data dictionary with 15 open sources; separate student, instructor and practise views.
- **Transparency.** Every screen has "Show me the code". A personalised Colab notebook reproduces the student's own numbers. Trees were chosen because their rules can be read aloud to a committee [12].
- **Active, simulation-based learning** gives better outcomes than lecture alone [1][2].

## 4. The AI tools used
- **Claude Opus 5.5** (claude.ai project): concept, brief, rater method, pedagogy and debriefs.
- **Claude Code (Opus 5.5)** in cloud project threads: data generator, engine, Streamlit screens, tests, notebook, deployment fixes, documentation.
- Python stack: scikit-learn [13], pandas, Streamlit, Plotly, nbformat. No AI runs inside the app, and no API keys are needed.

## 5. How the artefact developed over time
- **30 Nov–1 Dec:** first entry, *EV Decision Desk* (a classifier on EV leads), built and deployed.
- **13 Dec:** rebuilt as an ESG **regressor** on BRSR Core. The generator was tuned until all 7 acceptance checks passed (for example, the leak column was changed because a Yes/No flag was not near-perfect enough to tempt students).
- **13 Dec:** all nine BRSR Core attributes added (37 inputs); best depth moved from 7 to 6.
- **14 Dec:** data dictionary, class logins and shocks, role views, leaderboard, help text on depth and leaf size, fund renamed.
- Quality gate: every number comes from `scripts/verify_numbers.py` and is asserted by **46 automated tests**, including a headless walkthrough (careful path 12/12, careless path 1/12).

## 6. Feedback received from users who tested the artefact
> **[Nikhil to complete before upload.]** Add who tested it (for example, number of students or colleagues and the date), what they said, and what changed as a result. Only real feedback belongs here.

The changes on 14 Dec (help text on depth and minimum leaf size; a simpler fund name; separate role views) came from the author's own review while testing.

## References
1. Freeman, S. et al. (2014). Active learning increases student performance in science, engineering, and mathematics. *PNAS*, 111(23), 8410–8415.
2. Chernikova, O. et al. (2020). Simulation-based learning in higher education: A meta-analysis. *Review of Educational Research*, 90(4), 499–541.
3. SEBI (2023). Circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, *BRSR Core*, 12 July 2023.
4. SEBI (2023). Circular SEBI/HO/IMD/IMD-I-PoD1/P/CIR/2023/125, *ESG schemes*, 20 July 2023.
5. Berg, F., Kölbel, J. F. & Rigobon, R. (2022). Aggregate confusion: The divergence of ESG ratings. *Review of Finance*, 26(6), 1315–1344.
6. Kaufman, S. et al. (2012). Leakage in data mining. *ACM TKDD*, 6(4), 15.
7. Little, R. J. A. & Rubin, D. B. (2019). *Statistical Analysis with Missing Data* (3rd ed.). Wiley.
8. Moreno-Torres, J. G. et al. (2012). A unifying view on dataset shift in classification. *Pattern Recognition*, 45(1), 521–530.
9. Chapman, P. et al. (2000). *CRISP-DM 1.0: Step-by-step data mining guide*. SPSS.
10. Hastie, T., Tibshirani, R. & Friedman, J. (2009). *The Elements of Statistical Learning* (2nd ed.), §9.2. Springer.
11. Baron, J. & Hershey, J. C. (1988). Outcome bias in decision evaluation. *J. Personality and Social Psychology*, 54(4), 569–579.
12. Rudin, C. (2019). Stop explaining black box machine learning models for high stakes decisions. *Nature Machine Intelligence*, 1, 206–215.
13. Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. *JMLR*, 12, 2825–2830.
