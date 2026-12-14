import numpy as np
import streamlit as st

import config as C
from content import code_snippets as S, debriefs as D
from engine import scoring
from rounds import charts, common as U


def render(s):
    U.header(1, "Understand the data",
             "You have time for **three charts** before the morning meeting. Which three would you look at?")
    this, _ = U.load()
    locked = U.is_locked("r1")
    pick = st.multiselect("Pick exactly three charts", list(scoring.CHARTS),
                          format_func=lambda k: scoring.CHARTS[k][0], max_selections=3,
                          key="r1_pick", disabled=locked)
    if not U.lock_button("r1", {"charts": pick}, disabled=len(pick) != 3):
        return
    chosen = s.decisions["charts"]
    cols = st.columns(len(chosen))
    for c, k in zip(cols, chosen):
        c.plotly_chart(charts.r1(k, this), width="stretch", key=f"r1_{k}")
    U.show_code(S.setup() + "\n\n" + S.r1(chosen))
    U.points(scoring.r1_charts(chosen))
    a = this[C.TARGET]
    lg = np.log(this["GHG_Intensity"])
    pooled = np.corrcoef(lg, a)[0, 1] ** 2
    within = np.average([np.corrcoef(lg[g.index], a[g.index])[0, 1] ** 2 for _, g in this.groupby("Sector")],
                        weights=this.groupby("Sector").size())
    U.debrief(D.R1.format(share_above=(a >= C.CUTOFF).mean(), pooled_r2=pooled, within_r2=within))
    with st.expander("See the charts you skipped"):
        for k in scoring.CHARTS:
            if k not in chosen:
                st.plotly_chart(charts.r1(k, this), width="stretch", key=f"r1_skip_{k}")
    U.next_button()
