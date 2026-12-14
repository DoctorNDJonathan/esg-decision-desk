"""ESG Decision Desk: entry point. Run locally with:  streamlit run app.py"""
import streamlit as st

from rounds import common as U
from rounds import (r0_brief, r1_understand, r2_prepare, r3_features, r4_model, r5_evaluate, r6_deploy,
                    whatif)

SCREENS = [r0_brief, r1_understand, r2_prepare, r3_features, r4_model, r5_evaluate, r6_deploy, whatif]

st.set_page_config(page_title="ESG Decision Desk", page_icon=":material/eco:", layout="wide")
st.markdown(U.STYLE, unsafe_allow_html=True)

if "round" not in st.session_state:
    st.session_state.round = 0
    st.session_state.decisions = {}
    st.session_state.locked = {}

with st.sidebar:
    st.markdown("### ESG Decision Desk")
    st.caption("Decision-tree regression on BRSR Core disclosures")
    st.progress(min(st.session_state.round, 6) / 6)
    for i, name in enumerate(U.ROUND_NAMES):
        mark = "✓" if i < st.session_state.round else ("▶" if i == st.session_state.round else "·")
        st.markdown(f"{mark} {i}. {name}" if 0 < i < 7 else f"{mark} {name}")
    st.divider()
    st.caption("Companies and ratings are fictional. MIT licence · Nikhil D Jonathan, XIME Bengaluru")

SCREENS[st.session_state.round].render(st.session_state)
