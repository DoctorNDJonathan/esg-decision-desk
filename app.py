"""ESG Rating Desk: entry point. Run locally with:  streamlit run app.py
Phase 2 placeholder: the round screens arrive in Phase 3."""
import streamlit as st

import config as C
from engine import data

st.set_page_config(page_title="ESG Rating Desk", page_icon=":material/eco:", layout="wide")
this, nxt = data.load()
st.title("ESG Rating Desk")
st.caption("A decision-tree regressor simulator on BRSR Core-style disclosures. "
           "Companies and ratings are fictional.")
st.info(f"Under construction. Data ready: {len(this)} companies this year, {len(nxt)} new filers next year, "
        f"fund cut-off {C.CUTOFF}. The seven round screens arrive in Phase 3.")
