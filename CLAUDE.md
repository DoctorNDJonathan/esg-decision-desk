# ESG Decision Desk: build notes for Claude Code

A public Streamlit app that teaches decision-tree regression in Python on fictional BRSR Core disclosures:
students predict a rating provider's ESG score and shortlist companies for an ESG fund.

- Brief: docs/ESG_DECISION_DESK_BRIEF.md (phases, acceptance checks, working rules).
- Rater method: docs/rater_methodology.md. Column dictionary: data/README.md.
- Every number shown in the app or docs must come from scripts/verify_numbers.py and be asserted in tests/.
- engine/ is plain Python (no Streamlit); rounds/ are thin screens that call engine/.
- No API keys, no login. Companies and ratings are fictional; say so in the UI.
- Ask before deleting or overwriting files. After each phase append to docs/prompt_log.md.
- main deploys to Streamlit Community Cloud; work on a branch and open a PR.
