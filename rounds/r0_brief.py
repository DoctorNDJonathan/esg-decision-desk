import streamlit as st

import config as C
from rounds import classroom as CR, common as U


def render(s):
    this, nxt = U.load()
    st.caption("ESG DECISION DESK · A DECISION-TREE SIMULATOR FOR ESG INVESTING")
    st.title("Your first week as an ESG analyst")
    st.markdown(f"""
**Kaveri Asset Management** is launching an ESG fund. SEBI's rules for ESG schemes require at least
**65% of the fund** to sit in companies that report a full BRSR with assurance on BRSR Core
(SEBI circular, 20 July 2023).

The fund follows one rating provider, **Rater A**. Only companies scoring **{C.CUTOFF} or more** go on the
shortlist. Many new filers have no Rater A score yet. Your job: **build a decision tree that predicts the
Rater A score from a company's BRSR Core disclosures**, so the fund can shortlist new filers early.

You have this year's disclosures and scores for **{len(this):,} companies**. You will make six decisions,
the same ones a working analyst makes, and Python will run every choice for real. Next year's
**{len(nxt)} new filers** stay hidden until the end.
""")
    c1, c2, c3 = st.columns(3)
    c1.metric("Companies this year", f"{len(this):,}")
    c2.metric("Sectors", this["Sector"].nunique())
    c3.metric("Fund cut-off", f"{C.CUTOFF} / 100")
    st.caption("**All companies, KPIs and ratings are fictional.** Columns follow SEBI's BRSR Core "
               "(circular, 12 July 2023). Rater A's method is in docs/rater_methodology.md.")
    st.markdown("**The six rounds:** 1 Understand the data · 2 Prepare it · 3 Choose features · "
                "4 Choose and tune a model · 5 Evaluate against the fund's cut-off · 6 Deploy on next year's filers.")
    st.markdown("You get **two scores**: how accurately your shortlist matches Rater A next year, and a "
                "decision-quality score out of 12. A good process and a lucky outcome are not the same thing.")
    if s.get("role") == "student":
        st.markdown(f"Signed in as **{s.student}** in class `{s.class_code}`. Your instructor may announce "
                    "shocks during the class; they appear at the top of the page.")
    else:
        s.decisions["name"] = st.text_input("Your name or team (optional, appears on your notebook)", key="r0_name")

    with st.expander("Instructor notes"):
        if st.text_input("Passcode", type="password", key="instr") == CR.instructor_code():
            st.markdown(f"""Planted traps: (1) sector confound in raw GHG intensity; (2) water intensity and LTIFR
are missing not at random, and Rater A caps blank filers at 45; (3) `{C.LEAK_COL}` is leakage, blank next
year; (4) deep trees overfit; (5) renewables above 60% next year are outside the training range;
(6) Rater B disagrees with Rater A. Every number: docs/verified_numbers.md.""")
    U.next_button("Start Round 1")
