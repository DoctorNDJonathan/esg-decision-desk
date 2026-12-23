# ESG Decision Desk: Teaching Note

**PromptEd 2026 · Professional Track** · Nikhil D Jonathan, XIME Bengaluru, in collaboration with Dr. Vijayalakshmi Iyengar, Professor, XIME Bengaluru
Live app: https://esg-decision-desk-busvfdtvo37dv2okyd9zjm.streamlit.app/ · Course fit: Business Analytics using Python, decision trees

## 1. Learning objectives
By the end of the session, students can:
1. **Build and tune** a decision-tree regressor in Python and read its rules aloud [1][2].
2. **Explore before modelling:** frame causes with a fishbone diagram and spot confounding by comparing within sectors.
3. **Treat missing data** that are missing not at random, and **engineer a feature** from them [3].
4. **Detect data leakage:** reject a column known only after the outcome [4].
5. **Control overfitting** with depth and minimum leaf size, judged on validation data [2].
6. **Link model error to the business decision:** errors near the fund cut-off matter more than average RMSE.
7. **Explain the limits** of a deployed model: trees cannot extrapolate, data shift [5], and a model learns its rater, not the truth [6].

## 2. How to run it in class (60–75 minutes)
**Before class (10 min):** set `INSTRUCTOR_CODE` in Streamlit secrets. Sign in as **Instructor** and open a class shortly before the session, because classes live in app memory.

| Time | Activity |
| --- | --- |
| 0–5 min | Brief: Grace Asset Management (fictional) launches an ESG fund under SEBI's ESG-scheme rules [7]. Share the class code. |
| 5–40 min | Students play Rounds 1–5: decide → lock → result → "Show me the code" → debrief. A Back button revisits earlier rounds. |
| 25–40 min | **Optional shock** from the Shocks tab (tighter mandate, withdrawn column, emissions restatement, disclosure gap, controversy wave). It changes next year's filers, so it bites in Round 6. The page changes colour. |
| 40–50 min | Round 6: score 200 next-year filers; see shortlist accuracy and decision quality (out of 12). |
| 50–70 min | Debrief from the **Results** and **Answer key** tabs and the leaderboard. Students may use their 2nd and 3rd attempts. |
| Homework | Download the personalised Colab notebook; write a one-page memo to the investment committee using the tree's executive-summary rules. |

"Practise alone" needs no code and suits pre-reading.

## 3. Suggested discussion questions
1. Raw GHG intensity explains 28% of the ESG score across all firms but only 7% within a sector. Why can't we compare a cement firm with an IT firm directly?
2. Why did weaker firms leave KPIs blank more often? Why does counting blanks improve the model (validation RMSE 8.82 vs 9.00)?
3. The ESG fund ownership column gave validation R² 0.92 but 0.18 next year. When was that number known [4]?
4. At depth 15 the tree fits training data perfectly but validation R² falls to 0.52. How would you explain this to a portfolio manager?
5. Pick one wrong decision from Round 5. Which rule sent the company the wrong way, and is the "smallest change" realistic for the firm?
6. Rater B correlates only 0.54 with Rater A. If your model matches Rater A, is it measuring sustainability [6]?
7. The leaderboard ranks decision quality above accuracy. When can a good decision give a bad outcome [8]?
8. Compare the real BRSR figures in Round 1 with the fictional peers. What would change if we trained on real filings?

## 4. Limitations of the artefact
- **Fictional training data.** The 600 companies and ratings are synthetic, built from a documented rule set (docs/rater_methodology.md) in the BRSR Core format [9]. Five real filers appear in Round 1 for comparison only.
- **Simplified rater.** Real rating methods are richer and less transparent [6].
- **One model family.** Only decision trees; ensembles are not covered.
- **Classroom memory.** Classes and shocks reset when the free Streamlit app restarts or sleeps. Students join with a code and a name, without passwords, so the app is not suited to graded exams.
- **Evidence.** The design draws on research on active and simulation-based learning [10][11]; a formal classroom evaluation is still to come.

## 5. Plan to scale to real companies
1. **Permission first.** NSE's terms prohibit automated data collection and use for simulation without consent [12]. We will request written permission or a licensed data file from NSE. No request has been sent yet.
2. **Map filings to the schema.** Load BRSR Core values into the same 37 columns. Board independence comes from the annual report's governance section (SEBI LODR, Regulation 17 [13]), and controversies need another source or a rule change. Neither has been checked against a filing yet.
3. **Keep the rater documented.** Real ESG ratings are proprietary, so the score stays a transparent rule set applied to real disclosures.
4. **Re-verify.** Rerun `scripts/verify_numbers.py` and the acceptance checks. Fictional mode stays as a fallback.

## References
1. Breiman, L. et al. (1984). *Classification and Regression Trees*. Wadsworth.
2. Hastie, T., Tibshirani, R. & Friedman, J. (2009). *The Elements of Statistical Learning* (2nd ed.). Springer.
3. Little, R. J. A. & Rubin, D. B. (2019). *Statistical Analysis with Missing Data* (3rd ed.). Wiley.
4. Kaufman, S. et al. (2012). Leakage in data mining. *ACM TKDD*, 6(4), 15.
5. Moreno-Torres, J. G. et al. (2012). A unifying view on dataset shift. *Pattern Recognition*, 45(1), 521–530.
6. Berg, F., Kölbel, J. F. & Rigobon, R. (2022). Aggregate confusion. *Review of Finance*, 26(6), 1315–1344.
7. SEBI (2023). Circular SEBI/HO/IMD/IMD-I-PoD1/P/CIR/2023/125, *ESG schemes*, 20 July 2023.
8. Baron, J. & Hershey, J. C. (1988). Outcome bias in decision evaluation. *JPSP*, 54(4), 569–579.
9. SEBI (2023). Circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, *BRSR Core*, 12 July 2023.
10. Freeman, S. et al. (2014). Active learning increases student performance. *PNAS*, 111(23), 8410–8415.
11. Chernikova, O. et al. (2020). Simulation-based learning in higher education. *Review of Educational Research*, 90(4), 499–541.
12. NSE. *Terms of use*, clauses 8–9. https://www.nseindia.in/static/nse-terms-of-use
13. SEBI (2015). *Listing Obligations and Disclosure Requirements Regulations*, Regulation 17.
