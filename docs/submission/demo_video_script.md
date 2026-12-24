# ESG Decision Desk: demo video script (2 min 55 s)

For the PromptEd form (3 minutes at most) and YouTube. The narration is about 400 words, which runs to about 2 min 50 s at an easy 140 words a minute.

## Before you record
- **Two browser windows**, both zoomed to 90%, 1920×1080:
  - **Window A (student).** "Practise alone" → Start practising, for every scene except scene 8.
  - **Window B (instructor).** Instructor → passcode → open a class called "Demo". For scene 8, first sign out in Window A and join this class from the Student tab as "Demo student", because a class shock reaches only students who joined that class.
- Walk through all six rounds once before recording, so every screen loads instantly. Then sign out and start again.
- Record each scene as its own clip and join them afterwards. Free Streamlit apps can pause for a moment, and you can cut the pause out.
- **Captions on screen** (grey lines below) help viewers who watch with the sound off, and suit YouTube.

---

## Scene 1 · Hook (0:00–0:12)
**Show:** the sign-in page with the three tabs: Student, Instructor, Practise alone.
**Say:**
> "Can a decision tree tell an ESG fund which companies to buy? In ESG Decision Desk, students find out by making the calls a real analyst makes, in Python, in six rounds."

*Caption: ESG Decision Desk · free, open source, no login needed to practise*

## Scene 2 · The brief (0:12–0:24)
**Click:** Practise alone → **Start practising**. Scroll slowly through the brief.
**Say:**
> "You're an analyst at Grace Asset Management, a fictional fund house launching an ESG fund under SEBI's rules. You have BRSR Core disclosures for six hundred fictional companies. Predict each one's ESG score, and shortlist those at sixty or above."

*Caption: The 600 companies and their ratings are fictional · BRSR Core format (SEBI, 2023)*

## Scene 3 · Round 1, Understand (0:24–0:48)
**Click:** Start Round 1. Pause on the **fishbone**, then open the **Real companies** expander. Then pick 3 charts, including "GHG within sector", and press **Lock decision**.
**Say:**
> "Round one starts with causes: environment, social and governance, laid out on a fishbone. Five real BRSR filers, such as Infosys and Hindustan Unilever, show how the fictional companies compare. Then the first trap. Emissions explain twenty-eight percent of scores overall, but only seven percent within a sector. Compare like with like."

*Caption: 28% pooled vs 7% within sector*

## Scene 4 · Round 2, Prepare (0:48–1:03)
**Click:** Next round. Choose **Median + a "was blank" flag**; under Engineered features pick **Count the core KPIs each company left blank**; then press Lock decision.
**Say:**
> "Blanks aren't random. Weaker companies skip KPIs. Filling them with zero makes errors worse. A median plus a 'was blank' flag works better, and counting the blanks helps even more."

*Caption: Validation RMSE: fill with 0 = 10.04 · median + flag = 9.00 · + blank count = 8.82*

## Scene 5 · Round 3, Features (1:03–1:18)
**Click:** Next round. Open **Data dictionary**, and hover over `ESG_Fund_Ownership_Pct`. Untick it, then Lock.
**Say:**
> "Every column has a cited definition. One is only known after the rating is published. Keep it, and validation looks almost perfect. Next year, it collapses."

*Caption: Leak column: validation R² 0.92 → next year 0.18*

## Scene 6 · Round 4, Model (1:18–1:43)
**Click:** Next round. Move the depth slider to 15, then back to 6. Scroll to **Your tree as a picture**, then **What your tree says, in plain words**. Open **Show me the code** for 2 seconds.
**Say:**
> "Now tune the tree. At depth fifteen it memorises the training data, and validation falls. Depth six is the sweet spot. You can see the tree itself, and its rules in plain English, ready for an investment committee. And every screen shows the Python behind it."

*Caption: Depth 6: validation R² 0.65 · depth 15: train 1.00, validation 0.52*

## Scene 7 · Round 5, Evaluate (1:43–1:58)
**Click:** Lock, then Next round. Move the cut-off slider, then scroll to **Where your tree got the decision wrong**.
**Say:**
> "Average error isn't the decision. What matters is mistakes near the cut-off. For each wrong call, the app shows the rules the tree followed and the smallest change that would flip it."

## Scene 8 · Instructor shock (1:58–2:15)
**Switch to Window B:** Shocks tab → **Controversy wave** → **Announce to the class**. **Switch to Window A:** the page turns amber.
**Say:**
> "In class, the instructor can change the world mid-session: a tighter mandate, a withdrawn column, or a controversy wave. Students see it instantly, and it changes next year's companies."

*Caption: Dataset shift, live*

## Scene 9 · Round 6, Deploy (2:15–2:35)
**Click:** Lock, then Next round → **Lock and see my scorecard**. Show the two scores, **Your versions**, and **Class leaderboard**.
**Say:**
> "Round six scores two hundred companies the model has never seen. You get two scores: shortlist accuracy, and decision quality out of twelve. You have three attempts, each saved as a version. The leaderboard ranks good decisions first, not lucky outcomes."

*Caption: Ranked on decision quality, not luck (Baron & Hershey, 1988)*

## Scene 10 · What-if and close (2:35–2:55)
**Click:** Try the what-if screen. Drag one slider until the predicted score jumps. Then show **Download my decision notebook**.
**Say:**
> "Move any KPI and the predicted score updates live. Each student downloads a Colab notebook that reproduces their own numbers. ESG Decision Desk is free and open source, co-created at XIME Bengaluru. Next, we plan to bring in real listed companies once NSE grants data access."

*End card (3 s): app link · GitHub link · "Nikhil D Jonathan & Dr. Vijayalakshmi Iyengar, XIME Bengaluru"*

---

## YouTube

**Title:** ESG Decision Desk: Learn Decision-Tree Regression by Building an ESG Fund (Python, Streamlit)

**Description:**
> ESG Decision Desk is a free, open-source classroom simulator for business analytics. Students play an analyst at a fictional Indian fund house and build a decision-tree regressor that predicts ESG scores from BRSR Core-style disclosures. Then they shortlist companies for an ESG fund.
>
> Across six rounds they face real analytics traps: a sector confound, blanks that are not random, a leaking column, overfitting, the cut-off decision, and next year's data. Instructors can run a class with a six-character code and announce market shocks live.
>
> ▶ Try it: https://esg-decision-desk-busvfdtvo37dv2okyd9zjm.streamlit.app/
> 💻 Source (MIT): https://github.com/DoctorNDJonathan/esg-decision-desk
>
> Co-created by Nikhil D Jonathan and Dr. Vijayalakshmi Iyengar, XIME Bengaluru. Built with Claude (Anthropic). The 600 training companies, the 200 test companies and all ratings are fictional; five real BRSR filers appear in Round 1 for comparison only.
>
> Chapters
> 0:00 What is ESG Decision Desk?
> 0:12 The brief
> 0:24 Round 1: Understand the data
> 0:48 Round 2: Missing values and feature engineering
> 1:03 Round 3: Data leakage
> 1:18 Round 4: Tuning the tree
> 1:43 Round 5: Cut-off and wrong decisions
> 1:58 Instructor shocks
> 2:15 Round 6: Deploy and leaderboard
> 2:35 What-if and notebook
>
> References
> • SEBI (2023). BRSR Core, circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122.
> • SEBI (2023). ESG schemes, circular SEBI/HO/IMD/IMD-I-PoD1/P/CIR/2023/125.
> • Berg, Kölbel & Rigobon (2022). Aggregate confusion: The divergence of ESG ratings. Review of Finance 26(6).
> • Kaufman et al. (2012). Leakage in data mining. ACM TKDD 6(4).
> • Hastie, Tibshirani & Friedman (2009). The Elements of Statistical Learning. Springer.
> • Baron & Hershey (1988). Outcome bias in decision evaluation. JPSP 54(4).
> • Chernikova et al. (2020). Simulation-based learning in higher education. Review of Educational Research 90(4).

**Tags:** decision tree regression, ESG, BRSR, SEBI, business analytics, Python, scikit-learn, Streamlit, machine learning teaching, data leakage, overfitting, MBA

**Thumbnail idea:** the tree picture from Round 4 with the words "Can a tree pick an ESG fund?"
