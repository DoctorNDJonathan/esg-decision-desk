import streamlit as st

import config as C
from content import code_snippets as S, debriefs as D
from engine import scoring
from rounds import charts, common as U


def render(s):
    mandate = U.mandate()
    U.header(5, "Evaluate against the fund's cut-off",
             f"The mandate shortlists companies scoring **{mandate} or more**. You may shortlist on a "
             "slightly different **predicted** score to allow for the model's error.")
    if mandate != C.CUTOFF:
        st.warning(f"Shock: the mandate moved from {C.CUTOFF} to {mandate}. Validation below still uses this "
                   f"year's rule of {C.CUTOFF}; Round 6 judges your shortlist against {mandate}.",
                   icon=":material/campaign:")
    locked = U.is_locked("r5")
    cut = st.slider("Shortlist companies whose predicted score is at least", 45, 75, C.CUTOFF, key="r5_cut",
                    disabled=locked)
    if not U.lock_button("r5", {"cutoff": cut, "mandate": mandate}):
        return
    d = s.decisions
    r = U.run(d)
    m = r.metrics("valid", d["cutoff"])
    c = st.columns(5)
    c[0].metric("RMSE", f"{m['rmse']:.2f}")
    c[1].metric("MAE", f"{m['mae']:.2f}")
    c[2].metric("R²", f"{m['r2']:.3f}")
    c[3].metric("Wrongly included", m["wrongly_included"])
    c[4].metric("Wrongly excluded", m["wrongly_excluded"])
    c1, c2 = st.columns([3, 2])
    c1.plotly_chart(charts.actual_vs_pred(r.frame("valid"), d["cutoff"], "Validation companies"), width="stretch")
    tab = r.error_by_sector("valid")
    c2.plotly_chart(charts.sector_errors(tab), width="stretch")
    U.show_code(S.r5(d["cutoff"]))
    U.points(scoring.r5_cutoff(d["cutoff"], d["model"], d.get("mandate", C.CUTOFF)))
    worst, best = tab["rmse"].idxmax(), tab["rmse"].idxmin()
    U.debrief(D.R5.format(rmse=m["rmse"], wi=m["wrongly_included"], we=m["wrongly_excluded"],
                          worst_rmse=tab.loc[worst, "rmse"], worst_sector=worst, best_rmse=tab.loc[best, "rmse"]))
    U.next_button()
