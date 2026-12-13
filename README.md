# ESG Rating Desk

> **Rebuild in progress (branch `claude/project-thread-n7zuxo`).** This repo is being changed from EV Decision Desk
> into ESG Rating Desk: a decision-tree regressor simulator that predicts a company's ESG score from BRSR Core-style
> disclosures. Brief: [docs/ESG_RATING_DESK_BRIEF.md](docs/ESG_RATING_DESK_BRIEF.md). Phase 1 numbers:
> [docs/verified_numbers_esg.md](docs/verified_numbers_esg.md). The EV Decision Desk text below is replaced in Phase 4.

---

## EV Decision Desk (previous app)

**A Python simulator that teaches business-analytics decision making, scored in rupees.**

Students play a junior analyst at an EV dealership in Bengaluru deciding which leads get a home test drive.
Across six CRISP-DM rounds they make the decisions a working analyst makes — which charts to study, how to treat
missing data, which features to trust, which model to use, where to set the decision threshold, and how to
present the result. Python runs every choice live on real data, and the payoff is revealed on next month's
held-back leads.

**Live app:** _link added after deployment_ · **Entry:** PromptEd 2026 (CSITM, IIM Bangalore), Professional Track

## What students learn
| Round | Decision | Planted lesson |
| --- | --- | --- |
| 1 Understand | Pick 3 of 8 charts | Start with the base rate; only 4 charts carry signal |
| 2 Prepare | Treat missing values | Income is missing *not at random*; a "was missing" flag adds ₹9.5 lakh |
| 3 Features | Choose columns | `Followup_Calls_Logged` is leakage: 98% validation accuracy, collapses next month |
| 4 Model | Choose a model | Accuracy paradox: "nobody buys" is 82.5% accurate and earns ₹0 |
| 5 Threshold | Set the cut-off | Profit peaks near cost ÷ margin = 0.25, not 0.5 (Elkan, 2001) |
| 6 Deploy | Reveal + CEO slide | Validation promise vs reality; choosing a chart for a decision-maker |

Every student gets two scores — **profit** on next month's leads and **decision quality** out of 12 — and
downloads a **Colab notebook of their own decision path**, with blank "Why:" lines to defend in class.

## Run it locally
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Tests (numbers, notebook/app agreement, full click-through): `python -m pytest -q`

## For instructors
- Instructor notes inside the app (Brief screen) use passcode `bana2026` — it hides spoilers, it is not security.
- Every figure the app shows is locked in [`docs/verified_numbers.md`](docs/verified_numbers.md).
- A sample completed notebook: [`notebooks/companion_colab.ipynb`](notebooks/companion_colab.ipynb).
- Change the business assumptions (margin, cost per lead) in `config.py`; keep cost ÷ margin between 0.2 and 0.35.

## How it is built
`engine/` is plain Python (no Streamlit): data, models, profit logic, scoring and notebook export. `rounds/` holds
one thin screen per round. The code shown in "Show me the code" and written to the notebook lives in
`content/code_snippets.py`, and a test checks it reproduces the app's rupee figures exactly.
`scripts/prepare_data.py` rebuilds the data; `scripts/verify_numbers.py` recomputes every quoted number.

## Data
A stratified 20,000-row sample of the Kaggle **Playground Series S6E9** EV purchase training data
(16,000 "this quarter" + 4,000 "next month"), shared with the author's permission. Two features are
instructor-planted for teaching: `Followup_Calls_Logged` (leakage) and blanks in `Annual_Income_USD`
(3% of buyers, 25% of non-buyers). Money values are illustrative assumptions.

## Built with generative AI
Designed, coded and tested with Claude (Anthropic) under the author's direction; see
[`docs/prompt_log.md`](docs/prompt_log.md) for prompts, models and refinements.

## Link to the deployed application
https://ev-decision-desk-busvfdtvo37dv2okyd9zjm.streamlit.app/

## References
- Elkan, C. (2001). The foundations of cost-sensitive learning. *IJCAI-01*, 973–977.
- Kaufman, S., Rosset, S., Perlich, C. & Stitelman, O. (2012). Leakage in data mining. *ACM TKDD*, 6(4).
- Chernikova, O. et al. (2020). Simulation-based learning in higher education: A meta-analysis. *Review of Educational Research*, 90(4), 499–541.
- Provost, F. & Fawcett, T. (2013). *Data Science for Business*. O'Reilly.

MIT licence · © 2026 Nikhil D Jonathan, XIME Bengaluru
