"""ESG Decision Desk: entry point. Run locally with:  streamlit run app.py"""
import streamlit as st

from engine import shocks as SH
from rounds import classroom as CR, common as U, leaderboard
from rounds import (instructor, login, r0_brief, r1_understand, r2_prepare, r3_features, r4_model, r5_evaluate,
                    r6_deploy, whatif)

SCREENS = [r0_brief, r1_understand, r2_prepare, r3_features, r4_model, r5_evaluate, r6_deploy, whatif]

st.set_page_config(page_title="ESG Decision Desk", page_icon=":material/eco:", layout="wide")
st.markdown(U.STYLE, unsafe_allow_html=True)

s = st.session_state
if "round" not in s:
    s.round, s.decisions, s.locked = 0, {}, {}
    s.role, s.class_code, s.student, s.shocks, s.shock_ids, s.ack = None, None, None, [], [], set()


def sign_out():
    for k in list(s.keys()):
        del s[k]


@st.fragment(run_every=10)
def watch_shocks(code):
    """Re-runs the student's page when the instructor announces or withdraws a shock."""
    if [x["id"] for x in CR.shocks(code)] != s.shock_ids:
        st.rerun(scope="app")


if s.role is None:
    login.render(s)
    st.stop()

if s.role == "instructor":
    with st.sidebar:
        st.markdown("### ESG Decision Desk")
        st.caption("Instructor")
        st.button("Sign out", on_click=sign_out, key="signout")
    instructor.render(s)
    st.stop()

if s.role == "student":
    if CR.get(s.class_code) is None:
        st.warning("Your class has ended or the app restarted. You can carry on practising alone.")
        s.role, s.shocks = "solo", []
    else:
        live = CR.shocks(s.class_code)
        s.shock_ids, s.shocks = [x["id"] for x in live], CR.strip(live)
        CR.report(s.class_code, s.student, round=min(s.round, 6))
        for x in live:
            if x["id"] not in s.ack:
                title, text = SH.describe(x)
                with st.container(border=True):
                    st.markdown(f":material/campaign: **News from your instructor: {title}.** {text}")
                    st.caption("This changes next year's filers or the mandate. It shows up when you deploy in "
                               "Round 6. Rounds you have not locked yet can still take it into account.")
                    if st.button("Got it", key=f"ack_{x['id']}"):
                        s.ack.add(x["id"])
                        st.rerun()

with st.sidebar:
    st.markdown("### ESG Decision Desk")
    st.caption("Decision-tree regression on BRSR Core disclosures")
    if s.role == "student":
        st.caption(f"{s.student} · class `{s.class_code}`")
    else:
        st.caption("Practising alone")
    st.progress(min(s.round, 6) / 6)
    for i, name in enumerate(U.ROUND_NAMES):
        mark = "✓" if i < s.round else ("▶" if i == s.round else "·")
        st.markdown(f"{mark} {i}. {name}" if 0 < i < 7 else f"{mark} {name}")
    if s.role == "student":
        if s.shocks:
            st.divider()
            st.markdown(f"**Shocks announced ({len(s.shocks)})**")
            for x in s.shocks:
                st.caption("· " + SH.describe(x)[0])
        watch_shocks(s.class_code)
        if st.button("Class leaderboard", key="open_board", icon=":material/leaderboard:"):
            s.show_board = True
            st.rerun()
    st.divider()
    st.button("Sign out", on_click=sign_out, key="signout")
    st.caption("Companies and ratings are fictional. MIT licence · Nikhil D Jonathan, XIME Bengaluru")

if s.role == "student" and s.get("show_board"):
    leaderboard.render(s)
else:
    SCREENS[s.round].render(s)
