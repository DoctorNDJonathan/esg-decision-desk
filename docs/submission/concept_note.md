# ESG Decision Desk: Concept Note

**PromptEd 2026 · Professional Track** · Co-created by Nikhil D Jonathan and Dr. Vijayalakshmi Iyengar (Professor), XIME Bengaluru
Live app: https://esg-decision-desk-busvfdtvo37dv2okyd9zjm.streamlit.app/ · Source: https://github.com/DoctorNDJonathan/esg-decision-desk

## 1. The problem addressed
- Business students learn decision trees as code, but rarely practise the *judgements* around the code: which data to trust, which column leaks the answer, how deep to grow the tree, and what cut-off to use [1][2].
- ESG ratings are a live business problem in India. SEBI requires the top listed firms to file BRSR Core [3], and SEBI's ESG schemes must invest at least 65% of assets in firms with assured BRSR Core [4].
- Ratings disagree: across six major raters, correlations range from 0.38 to 0.71 [5]. Analysts must learn that a model learns *its* rater, not the truth.
- Common analytics errors stay hidden in clean class datasets: data leakage [6], data missing not at random [7], and shift between training data and next year's data [8].

## 2. The target learners
- MBA and PGDM students in a first Python analytics course (BANA, Module 5: decision trees).
- Instructors who want a ready-to-run 60–75 minute session with an answer key.
- Practitioners in fund houses, ESG research and consulting, through a no-login "Practise alone" mode.

## 3. The idea behind the artefact
- Students play an analyst at **Grace Asset Management** (a fictional fund house) launching an ESG fund.
- They build a **decision-tree regressor** that predicts a rater's ESG score from 37 BRSR Core-style inputs for 600 fictional companies, and shortlist those predicted at 60 or above.
- Six rounds follow CRISP-DM [9]. Each round plants one real trap, shown with verified numbers:

| Round | What students do | What the data show |
| --- | --- | --- |
| 1 Understand | Fishbone of E, S, G causes; charts, univariate and bivariate views, heatmap; 5 real BRSR filers for comparison | GHG intensity explains 28% of the score overall, 7% within a sector |
| 2 Prepare | Treat blanks [7]; engineer features | Fill-with-0 RMSE 10.04 vs median + flag 9.00; counting blank KPIs gives 8.82 |
| 3 Features | Choose columns, each with a cited definition | Leak column [6]: validation R² 0.92, next year 0.18 |
| 4 Model | Tune depth and leaf size; see the tree drawn to 7 levels and its rules in plain English | Best depth 6 (validation R² 0.65); depth 15 train R² 1.00, validation 0.52 [10] |
| 5 Evaluate | Set the cut-off; inspect each wrong decision | The rules followed and the smallest change that flips it |
| 6 Deploy | Score 200 held-back next-year filers | Above 60% renewables, firms are under-predicted by 5.5 points: trees cannot extrapolate [10] |

- **Two scores:** shortlist accuracy, and decision quality out of 12. The leaderboard ranks on decision quality first, to avoid outcome bias [11]. Students get **three attempts**, each saved as a version.
- **Classroom features:** class logins with a 6-character code; five instructor "shocks" (dataset shift [8]) that recolour the page; separate student, instructor and practise views; a what-if screen that rescores a company live.
- **Transparency:** "Show me the code" on every screen, and a personalised Colab notebook that reproduces the student's numbers. A tree's rules can be read aloud to a committee [12].

## 4. The AI tools used
- **Claude Opus 5.5** (claude.ai project): concept, brief, rating method, pedagogy, debriefs.
- **Claude Code (Opus 5.5)** in cloud project threads: data generator, engine, Streamlit screens, tests, notebook, screenshots, pull requests, documents.
- Built on scikit-learn [13], pandas, Streamlit and Plotly. No AI runs inside the app, and it needs no API keys.

## 5. How the artefact developed over time
- **30 Nov–1 Dec:** first version, *EV Decision Desk* (a classifier for EV sales leads).
- **13 Dec:** rebuilt as an ESG **regressor** on BRSR Core. The generator was tuned until all acceptance checks passed. All nine BRSR Core attributes were added (37 inputs).
- **14 Dec:** data dictionary, class logins and shocks, role views, leaderboard.
- **15–16 Dec:** the app was made tree-only; added a fishbone diagram and data exploration, feature engineering, rules for each wrong decision, three attempts with versions, the tree drawn to 7 levels with executive-summary rules, a live what-if, and real BRSR figures for 5 companies.
- **Quality gate:** every number comes from `scripts/verify_numbers.py` and is asserted by **63 automated tests**. These include headless walkthroughs: a careful path scores 12/12, a careless path 3 or fewer.
- **Next: real companies.** NSE's terms forbid automated download of filings [14]. The plan is to ask NSE for written permission or a data file, then retrain on real BRSR filers (see the teaching note). Until data arrive, the companies stay fictional.

## 6. Feedback received from users who tested the artefact
- **Co-creator review.** Dr. Vijayalakshmi Iyengar, Professor at XIME Bengaluru and co-creator of the app, reviewed it and suggested adding **real companies**. This is feedback from within the team, not from an independent tester.
- **Response so far:** Round 1 now shows real BRSR figures for five listed companies (Infosys, Hindustan Unilever, Cipla, HDFC AMC, UltraTech Cement), each linked to its filing, beside the fictional peers.
- **Next step:** retrain on real BRSR filers once NSE grants permission or supplies data (plan in the teaching note, section 5).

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
14. NSE. *Terms of use*, clauses 8–9. https://www.nseindia.in/static/nse-terms-of-use
