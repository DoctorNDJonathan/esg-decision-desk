import streamlit as st

import config as C
from content import code_snippets as S, debriefs as D
from engine import scoring
from rounds import charts, common as U

OPTIONS = {"drop": "Drop companies with a blank", "zero": "Fill blanks with 0",
           "median": "Fill blanks with the median", "median_flag": "Median + a \"was blank\" flag"}


def render(s):
    U.header(2, "Prepare the data",
             "Some companies left **water intensity** or **LTIFR** (injury rate) blank in their BRSR. "
             "How should the model treat a blank?")
    this, _ = U.load()
    st.dataframe(this[C.MISSING_COLS].isna().mean().rename("Share left blank").map("{:.1%}".format),
                 width="content")
    locked = U.is_locked("r2")
    choice = st.radio("Treatment", list(OPTIONS), format_func=OPTIONS.get, key="r2_choice",
                      disabled=locked, index=None)
    if not U.lock_button("r2", {"missing": choice}, disabled=choice is None):
        return
    d = s.decisions
    rows = [{"Option": OPTIONS[o], "RMSE": U.run({"missing": o, "model": "tree", "depth": 6,
                                                  "min_leaf": 1, "features": U.clean_features()})
             .metrics("valid")["rmse"]} for o in OPTIONS]
    st.plotly_chart(charts.rmse_bars(rows, "Validation error with a standard depth-6 tree",
                                     OPTIONS[d["missing"]]), width="stretch")
    U.show_code(S.r2(d["missing"]))
    U.points(scoring.r2_missing(d["missing"]))
    blank = this[C.MISSING_COLS].isna().any(axis=1)
    full = U.run({"missing": "median_flag", "features": U.clean_features()})
    dropped = len(full.train) - len(U.run({"missing": "drop", "features": U.clean_features()}).train)
    U.debrief(D.R2.format(blank_mean=this.loc[blank, C.TARGET].mean(),
                          report_mean=this.loc[~blank, C.TARGET].mean(), dropped=dropped))
    U.next_button()
