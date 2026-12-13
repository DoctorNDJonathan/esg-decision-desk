# ESG Rating Desk: build notes for Claude Code

Brief: docs/ESG_RATING_DESK_BRIEF.md (phases, acceptance checks, working rules). Rater method:
docs/rater_methodology.md. Every number shown must come from scripts/verify_numbers.py and be asserted in tests/.
engine/ is plain Python (no Streamlit); rounds/ are thin screens. Ask before deleting or overwriting files.
After each phase append to docs/prompt_log.md. Work happens on branch claude/project-thread-n7zuxo;
main is the live EV Decision Desk (PromptEd 2026 entry) until Nikhil approves a merge.

---

_Previous brief (EV Decision Desk), kept for reference:_

# EV Decision Desk — build brief for Claude Code

PromptEd 2026 entry (CSITM IIM Bangalore, Professional Track). Solo author: Nikhil, XIME Bengaluru.
Deadline 15 Dec 2026. Full plan: "EV Decision Desk — Build Runbook" (claude.ai doc).

## What to build
A public Streamlit app that teaches business-analyst decision making in Python on EV purchase data.
Students play a junior analyst at a Bengaluru EV dealership choosing which leads get a home test drive.
Seven rounds (CRISP-DM): R0 brief → R1 pick 3 of 8 charts → R2 missing-value choice → R3 feature
selection (leakage trap) → R4 model choice (accuracy paradox) → R5 threshold slider + profit curve
(Elkan threshold) → R6 call list, next-month reveal, CEO chart, notebook download.
Every choice is scored two ways: INR profit on held-back data and a decision-quality rubric.

## Hard rules
- Every number shown in the app or docs must come from code that was run; record them in
  docs/verified_numbers.md and assert them in tests/test_engine.py.
- No API keys, no login: judges must open the public link cold.
- Round files are thin UI; all logic lives in engine/ (plain Python, no Streamlit) so the
  "Show me the code" panel, notebook export and tests reuse the same functions.
- Ask before deleting or overwriting any file in this folder.
- After each phase, append to docs/prompt_log.md: date, model, prompt summary, output, what changed and why.

## Repo layout
app.py, config.py, engine/{data,models,business,scoring,notebook}.py,
rounds/r0_brief.py … r6_deploy.py, content/{debriefs.md,code_snippets.py},
data/{train.csv,next_month.csv,README.md}, notebooks/companion_colab.ipynb,
docs/, tests/test_engine.py, .streamlit/config.toml, requirements.txt, LICENSE (MIT), README.md

## Key decisions
- Python 3.11, scikit-learn >= 1.5, streamlit, pandas, numpy, matplotlib, seaborn, plotly, nbformat, pytest.
- config.py: SEED=42, MARGIN_PER_SALE=48_000, COST_PER_CALL=12_000 (ratio 0.25 — keep it in 0.2–0.35),
  BUDGET set so it covers ~15–20% of next-month leads. Label all as assumptions in the UI.
- Data: split raw EV CSV once (seed 42, by date if a date column exists) into train.csv (80%) and
  next_month.csv (20%). Plant LEAK_COL="followup_calls_logged": strongly tied to the target in train,
  blank in next_month (calls haven't happened at decision time). If no missing values exist,
  blank 8–10% of one plausible column, more among non-buyers.
- Profit = TP*(margin − cost) − FP*cost. Elkan threshold = cost / margin.
- Models: Dummy(most_frequent), LogisticRegression, DecisionTree(depth slider), RandomForest,
  each in a pipeline with StandardScaler + OneHotEncoder(handle_unknown="ignore").
- Notebook export via nbformat: one markdown cell ("I chose X. Why: ") + one code cell per round,
  data loaded from the public GitHub raw URL.
- Theme: Nikhil's design system colours in .streamlit/config.toml.

## Phase order (stop and report after each)
0 scaffold + blank deployable app → 1 profile, split, plant traps, verify numbers →
2 engine + tests → 3 rounds (build R5, R3, R4 first) → 4 notebook export, debriefs, theme →
5 local cold test. Pilot (7–9 Dec) and submission PDFs come after.

## Phase 1 acceptance checks
- With the leakage column: validation AUC very high, next-month AUC collapses.
- Majority baseline: high accuracy, zero profit.
- Profit-optimal threshold clearly different from 0.5 and close to the Elkan value.
If any check fails, adjust the planted column or the costs before writing app code.
