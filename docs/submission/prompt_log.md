# ESG Decision Desk: Prompt Log

**PromptEd 2026 · Professional Track** · Co-created by Nikhil D Jonathan and Dr. Vijayalakshmi Iyengar (Professor), XIME Bengaluru
Live app: https://esg-decision-desk-busvfdtvo37dv2okyd9zjm.streamlit.app/ · Full row-by-row log: `docs/prompt_log.md` in the repository

## 1. AI models and tools

| AI model / tool | Used for |
| --- | --- |
| Claude Opus 5.5 (claude.ai project), knowledge cut-off June 2026 | Concept, build brief, rating method, round design, debrief wording |
| Claude Code with Claude Opus 5.5 (cloud project threads) | Data generator, engine, Streamlit screens, tests, Colab notebook, screenshots, pull requests, these notes |

Claude Opus 5.6 was also used for the real-companies (BRSR) thread and the latest project chat session.

**Recorded token usage** (13–23 Dec 2026, from each session's usage record):

| Session | Input | Output | Cache write | Cache read |
| --- | --: | --: | --: | --: |
| Summarise the decision tree simulator | 15 | 5,022 | 78,752 | 770,012 |
| Rebuild repo as ESG Rating Desk | 8,605 | 258,608 | 1,292,960 | 62,216,387 |
| Prepare PromptEd submission documentation | 117 | 43,968 | 417,524 | 7,985,618 |
| Add decision tree visual to app | 141 | 27,364 | 269,471 | 7,932,434 |
| Copy PromptEd submission files to folder | 30 | 5,606 | 62,854 | 1,437,138 |
| Upgrade simulator to tree-only with EDA | 155 | 79,042 | 243,125 | 15,512,743 |
| Improve ESG simulator visuals and rules | 340,659 | 97,964 | 982,836 | 29,695,430 |
| Replace made-up companies with BRSR filers (Opus 5.6) | 209,025 | 21,829 | 124,534 | 1,989,093 |
| Project chat (six sessions) | 183 | 32,180 | 673,071 | 8,859,141 |
| **Total** | **558,930** | **571,583** | **4,145,127** | **136,397,996** |

In all, about **141.7 million tokens** (141,673,636). These are *recorded*, not complete, figures: part of the 13–14 Dec project chat is missing from the records, it is not confirmed that every counter covers its whole session, and the earlier EV version (before 13 Dec) is excluded. The final documentation session after 23 Dec 22:58 UTC is also not counted.

No AI model runs inside the app. All numbers come from Python code that was run (`scripts/verify_numbers.py`).

## 2. Key prompts, outputs and refinements
Prompts are the instructor's own words, lightly trimmed.

| # | Key prompt | AI output | How it was refined |
| --- | --- | --- | --- |
| 1 | "Change the repo to the ESG Decision Desk in the attached brief, including the title." (Phase 1 only) | Rater A and B, data generator (600 firms + 200 next-year filers), verification script, rater method | AI tuned the generator until all 7 acceptance checks passed. A Yes/No leak flag reached only R² 0.77, so it was replaced by ESG fund ownership %. Sector weights, three rating gates and noise were added so deep trees visibly overfit. |
| 2 | "Approve and start Phase 2": engine and tests | Plain-Python engine (data, models, simulate, rules, scoring, notebook) and 28 tests | Numbers recomputed through the engine matched Phase 1. Rubric set: linear regression earns full Round 4 marks because it wins on validation. |
| 3 | "Have all the fields in BRSR incorporated"; chose "every Core attribute, headline KPIs" | 22 BRSR Core columns added (37 inputs) | Checked against SEBI's Annexure I. Per-product intensities and 8 waste categories left out (too many for class). Best depth moved 7 → 6; tests read it from the verified file. |
| 4 | "Let's finish the build" (Phases 3–4) | Seven screens, what-if, debriefs with references, notebook export, headless walkthrough tests | Screenshots exposed cut-off titles, overflowing rules and a bug where a new cut-off also moved the "true" shortlist (fixed, test added). Round 3 points hidden until Round 6 so the leak is not given away. |
| 5 | "Run this as the main branch and deploy"; "remove all the EV code … change name to esg-decision-desk" | Merged to main; earlier EV app removed; product renamed | Repository rename done by the instructor in GitHub settings. |
| 6 | "In the features section add a data dictionary … with backlinks to reputable open source resources" | 39-column data dictionary, 15 sources, test that every feature has an entry | The leak column states its timing but is not labelled a leak, so Round 3 still tests the student. |
| 7 | "Add an instructor and student login, allow instructor to add shocks"; chose "class code, shared app memory" | Logins with 6-character class codes; 5 shock types; 9 tests | Shocks touch next year's filers only, so verified Round 1–5 numbers stay unchanged. |
| 8 | "Wrap up the application with different views" | Instructor tabs (Class, Shocks, Results, Answer key); practise mode can try a shock | Answer-key numbers read from the verified file and asserted in tests. |
| 9 | "There should be a leaderboard for the students" | Leaderboard for students and instructor | Ranks on decision quality, accuracy breaks ties, to avoid outcome bias (Baron & Hershey, 1988). |
| 10 | "What does minimum companies per leaf mean here?" → "yes please" | Plain-language help on depth and leaf-size sliders | Wording follows scikit-learn's definitions (Pedregosa et al., 2011). |
| 11 | "Get documentation for this ready for the PromptEd submission" | Concept note, teaching note, this log, form answers, demo script | Matched to the PromptEd form; feedback section left for real tester comments. |
| 12 | "Have the decision tree visual plotted in suitable position" | Round 4 draws the fitted tree (scikit-learn plot_tree) | Depth of the picture capped so boxes stay readable; same splits as the rules text, so no new numbers. |
| 13 | "Have two scores … predicted score (as-is) and (what-if) … should change as I move the sliders" | What-if shows both scores and a slider for every KPI the tree uses | Root cause found: sliders came from a fixed list, so a tree built on other columns could not move. |
| 14 | Seven changes: "back button … Ishikawa diagram … univariate, bivariate and heatmap … remove option to choose … linear regression … rules followed where the decision was wrong … iterations = 3 with version control … feature engineering … citation and heatmap" | Tree-only engine and rubric; fishbone and EDA tabs; feature engineering; wrong-decision panel; three attempts with saved versions | New verified check: counting blank KPIs lowers validation RMSE to 8.82 (from 9.00). Tests extended for versions and the Back button. |
| 15 | "Responsive Ishikawa … add real company information from the BRSR reports … view till the leaf node for 7 depth … statements for executive summary … flip the bar chart … colour change when shock is applied … what-if responsive" | Responsive fishbone; 5 real BRSR filers with links in Round 1; tree to 7 levels; plain-English executive rules; shock colours | Real figures are for comparison only, not training. Screenshots taken on laptop and phone sizes. |
| 16 | "Replace made-up companies with BRSR filers" (separate thread) | Checked NSE as a data source; drafted a data request to NSE | NSE's terms forbid automated download and use for simulation, so the AI stopped and offered three options; the instructor chose to ask NSE for permission. |
| 17 | "Package it for now with our plan to scale to real companies when data is received from the NSE"; "yes she is a co-creator"; "get the prompt log and token usage from this chat" | This refreshed package: scale-up plan, co-creator credit, recorded token usage | Usage taken from each session's own record, with gaps stated rather than estimated. |

## 3. How outputs were checked
- **Single source of numbers.** `scripts/verify_numbers.py` writes every figure to `docs/verified_numbers.md/.json`.
- **63 automated tests**, including headless walkthroughs: careful path 12/12, careless path 3 or fewer.
- **Screenshot review** of every screen after each phase.
- **Human judgement.** The instructor chose the context, approved each phase, picked the BRSR scope, the login model and the fund name, and merged every pull request.
- **AI flagged honestly** where results did not match the plan (for example, sliders that could not move a tree built on other columns) instead of tuning them away.

## 4. Reflection
Building with an AI coding agent was fastest when each phase had written acceptance checks. The checks turned vague goals ("the leak should be tempting") into numbers the AI could test. Next steps: real BRSR filers once NSE grants permission or supplies data, a classroom pilot, and a database so classes survive restarts.
