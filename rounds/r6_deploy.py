import pandas as pd
import streamlit as st

import config as C
from content import code_snippets as S, debriefs as D
from engine import notebook, rules, scoring
from rounds import charts, common as U

SLIDES = {"shortlist_errors": "A. Next year's shortlist, with wrongly included and excluded companies",
          "rater_overlap": "B. Rater A vs Rater B: how many companies both would shortlist",
          "rules_depth3": "C. The tree's rules, first three levels",
          "rmse_by_depth": "D. Error by tree depth"}


def render(s):
    d = s.decisions
    _, nxt = U.load()
    U.header(6, "Deploy on next year's filers",
             f"**{len(nxt)} new filers** have published their BRSR. Your model scores them and the fund "
             f"shortlists every company predicted at **{d['cutoff']} or more**. Rater A has now scored them too.")
    r = U.run(d)
    v, n = r.metrics("valid", d["cutoff"]), r.metrics("next", d["cutoff"])
    acc = scoring.shortlist_accuracy(nxt[C.TARGET], r.next_p, d["cutoff"])
    c = st.columns(4)
    c[0].metric("Next-year RMSE", f"{n['rmse']:.2f}", f"{n['rmse'] - v['rmse']:+.2f} vs validation",
                delta_color="inverse")
    c[1].metric("Next-year R²", f"{n['r2']:.3f}", f"{n['r2'] - v['r2']:+.3f} vs validation")
    c[2].metric("Shortlist accuracy", f"{acc:.1%}")
    c[3].metric("Shortlisted by your model", n["shortlisted"])
    if C.LEAK_COL in d["features"]:
        st.error(D.R6_LEAK.format(val_r2=v["r2"], next_r2=n["r2"], acc=acc), icon=":material/warning:")
    else:
        st.success(D.R6_CLEAN.format(val_r2=v["r2"], next_r2=n["r2"]))

    ex, ov = r.extrapolation(), r.rater_overlap()
    c1, c2 = st.columns([3, 2])
    c1.plotly_chart(charts.extrapolation(r.frame("next")), width="stretch")
    c2.plotly_chart(charts.overlap_bars(ov), width="stretch")
    note = ("A linear model extends its slope past 60%, so its gap is smaller."
            if d["model"] == "linear" else "")
    if C.LEAK_COL in d["features"]:
        note += (" With the leak kept, most of these errors come from the blank leak column, not from "
                 "renewables. Start again without it to see the extrapolation effect alone.")
    U.debrief(D.R6_EXTRA.format(n_above=ex["n_above"], err_above=ex["mean_error_above"],
                                err_rest=ex["mean_error_rest"], model_note=note,
                                a=ov["rater_a"], b=ov["rater_b"], ab=ov["a_and_b"]))
    U.show_code(S.r6(d["cutoff"]))

    st.subheader("One slide for the investment committee")
    st.markdown("The committee has five minutes and one question: *can we trust this shortlist?* "
                "Pick the slide you would show.")
    curve = U.depth_curve(d)
    a, b = st.columns(2)
    a.markdown(f"**{SLIDES['shortlist_errors']}**")
    a.plotly_chart(charts.actual_vs_pred(r.frame("next"), d["cutoff"], "Next-year filers"), width="stretch",
                   key="slide_a")
    b.markdown(f"**{SLIDES['rater_overlap']}**")
    b.plotly_chart(charts.overlap_bars(ov), width="stretch", key="slide_b")
    a, b = st.columns(2)
    a.markdown(f"**{SLIDES['rules_depth3']}**")
    if d["model"] == "tree":
        a.code(rules.rules_text(r.model, max_depth=3), language="text", wrap_lines=True)
    else:
        a.info("Only a decision tree can be shown as rules.")
    b.markdown(f"**{SLIDES['rmse_by_depth']}**")
    b.plotly_chart(charts.depth_curve(curve), width="stretch", key="slide_d")
    locked = U.is_locked("r6")
    pick = st.radio("Your slide", list(SLIDES), format_func=SLIDES.get, key="r6_pick", disabled=locked, index=None)
    if not U.lock_button("r6", {"slide": pick}, disabled=pick is None, label="Lock and see my scorecard"):
        return

    st.divider()
    st.header("Your scorecard")
    parts, total = scoring.total(d, r.metrics("valid")["rmse"], curve["val_rmse"].min())
    a, b = st.columns(2)
    a.metric("Shortlist accuracy", f"{acc:.1%}", help="Share of next year's filers on the correct side of 60")
    b.metric("Decision quality", f"{total} / 12")
    st.dataframe(pd.DataFrame({"Round": list(parts), "Points (of 2)": list(parts.values())})
                 .set_index("Round").T, width="stretch")
    st.markdown("**Discuss:** where did your process and your accuracy disagree? Which single decision "
                "moved the shortlist most?")
    st.download_button("Download my decision notebook (.ipynb)", notebook.build(d), "my_esg_decisions.ipynb",
                       mime="application/x-ipynb+json", type="primary", icon=":material/download:")
    st.caption("Open it in Google Colab (File → Upload notebook). Fill in the 'Why' lines before class.")
    c1, c2 = st.columns(2)
    if c1.button("Try the what-if screen", key="to_whatif"):
        s.round = 7
        st.rerun()
    if c2.button("Start again", key="restart"):
        for k in list(st.session_state):
            del st.session_state[k]
        st.rerun()
