# ESG Decision Desk: Teaching Note

**PromptEd 2026 · Professional Track** · Nikhil D Jonathan, XIME Bengaluru
Live app: https://esg-decision-desk-busvfdtvo37dv2okyd9zjm.streamlit.app/ · Course fit: Business Analytics using Python, decision trees

## 1. Learning objectives
By the end of the session, students can:
1. **Build and tune** a decision-tree regressor in Python (scikit-learn) and read its rules aloud [1][2].
2. **Spot confounding** by comparing like with like (within-sector vs pooled relationships).
3. **Treat missing data** that are missing not at random, using median fill plus a "was blank" flag [3].
4. **Detect data leakage**: reject a column that is only known after the outcome [4].
5. **Control overfitting** with depth and minimum leaf size, judged on validation data [2].
6. **Link model error to the business decision**: errors near the fund cut-off matter more than average RMSE.
7. **Explain the limits** of a deployed model: trees cannot extrapolate, data shift over time [5], and a model learns its rater, not the truth [6].

## 2. How to run it in class (60–75 minutes)
**Before class (10 minutes)**
- Open the live link. In Streamlit Settings → Secrets set `INSTRUCTOR_CODE` (otherwise the public default applies).
- Sign in as **Instructor** and open a class shortly before the session. Classes live in app memory and reset if the app sleeps.

**In class**

| Time | Activity |
| --- | --- |
| 0–5 min | Read the brief: Grace Asset Management (fictional) is launching an ESG fund under SEBI's ESG-scheme rules [7]. Share the 6-character class code. |
| 5–40 min | Students sign in (code + name) and play Rounds 1–5. Each round: decide → lock → result → "Show me the code" → debrief. |
| 25–40 min | **Optional shock** from the instructor desk (Shocks tab): tighter mandate, withdrawn column, emissions restatement, disclosure gap or controversy wave. It changes next year's filers only, so it bites in Round 6. |
| 40–50 min | Round 6: score next year's 200 filers; pick a committee slide; see shortlist accuracy and decision quality (12 points). |
| 50–70 min | Debrief from the **Results** tab (process vs outcome chart, leaderboard) and the **Answer key** tab. |
| Homework | Students download their personalised Colab notebook, which reproduces their own numbers, and write a one-page memo to the investment committee. |

**Alternatives.** "Practise alone" needs no code and suits pre-reading. A careful path scores 12/12; keeping the leak, depth 15, fill-with-0 and a cut-off of 50 scores 1/12, which makes a useful contrast on screen.

## 3. Suggested discussion questions
1. Raw GHG intensity explains 28% of the ESG score across all firms but only 7% within a sector. What does this tell you about comparing a cement firm with an IT firm?
2. Why did weaker firms leave KPIs blank more often? What happens to a model if a blank is filled with 0?
3. The ESG fund ownership column gave validation R² 0.92 but 0.18 next year. When was that number known? How would you check any column for leakage [4]?
4. At depth 15 the tree fits training data perfectly but validation falls to 0.52. How would you explain overfitting to a portfolio manager?
5. Linear regression beats the tree on validation (R² 0.75 vs 0.65), yet the tree wins on next year's filers (0.76 vs 0.73). Which would you deploy, and why?
6. Rater B correlates only 0.54 with Rater A. If your model matches Rater A well, is it measuring sustainability [6]?
7. Your rank is set by decision quality, not by accuracy. Is that fair? When can a good decision give a bad outcome [8]?
8. After the shock, which of your earlier decisions still held, and which would you change [5]?

## 4. Limitations of the artefact
- **Fictional data.** Companies, KPIs and ratings are synthetic, generated from a documented rule set (docs/rater_methodology.md). They follow the BRSR Core format [9] but are not real filings.
- **Simplified raters.** Real rating methods are richer and less transparent [6]. Here the rater is a known rule plus noise, so a tree can learn it well.
- **One model family in depth.** The baseline and linear regression are shown for comparison, but only the tree is tuned. Ensembles (random forests, boosting) are not covered.
- **Classroom memory.** Classes, students and shocks are held in app memory, not a database. They reset when the app restarts or sleeps after inactivity on Streamlit Community Cloud.
- **Simple access control.** Students join with a class code and a name, without passwords. This suits a classroom, not assessed exams.
- **Evidence.** The design draws on research on active and simulation-based learning [10][11]; formal classroom evaluation of this version is still to come.

## References
1. Breiman, L. et al. (1984). *Classification and Regression Trees*. Wadsworth.
2. Hastie, T., Tibshirani, R. & Friedman, J. (2009). *The Elements of Statistical Learning* (2nd ed.). Springer.
3. Little, R. J. A. & Rubin, D. B. (2019). *Statistical Analysis with Missing Data* (3rd ed.). Wiley.
4. Kaufman, S. et al. (2012). Leakage in data mining. *ACM TKDD*, 6(4), 15.
5. Moreno-Torres, J. G. et al. (2012). A unifying view on dataset shift in classification. *Pattern Recognition*, 45(1), 521–530.
6. Berg, F., Kölbel, J. F. & Rigobon, R. (2022). Aggregate confusion. *Review of Finance*, 26(6), 1315–1344.
7. SEBI (2023). Circular SEBI/HO/IMD/IMD-I-PoD1/P/CIR/2023/125, *ESG schemes*, 20 July 2023.
8. Baron, J. & Hershey, J. C. (1988). Outcome bias in decision evaluation. *JPSP*, 54(4), 569–579.
9. SEBI (2023). Circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, *BRSR Core*, 12 July 2023.
10. Freeman, S. et al. (2014). Active learning increases student performance. *PNAS*, 111(23), 8410–8415.
11. Chernikova, O. et al. (2020). Simulation-based learning in higher education: A meta-analysis. *Review of Educational Research*, 90(4), 499–541.
