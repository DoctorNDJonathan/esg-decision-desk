import pandas as pd
import streamlit as st

import config as C
from content import code_snippets as S, debriefs as D
from engine import features as FE, scoring
from rounds import charts, common as U

OPTIONS = {"drop": "Drop companies with a blank", "zero": "Fill blanks with 0",
           "median": "Fill blanks with the median", "median_flag": "Median + a \"was blank\" flag"}


def render(s):
    U.header(2, "Prepare the data",
             "Two jobs. First, some companies left **water intensity** or **LTIFR** (injury rate) blank in their "
             "BRSR: how should the model treat a blank? Second, **feature engineering**: build new columns that "
             "carry the signal more directly.")
    this, _ = U.load()
    U.locked_note("r2")
    st.subheader("A. Missing values")
    st.dataframe(this[C.MISSING_COLS].isna().mean().rename("Share left blank").map("{:.1%}".format),
                 width="content")
    locked = U.is_locked("r2")
    choice = st.radio("Treatment", list(OPTIONS), format_func=OPTIONS.get, key="r2_choice",
                      disabled=locked, index=None)
    st.subheader("B. Feature engineering")
    st.markdown("Tick any new columns to build. Each one is learnt from the training companies only and "
                "added to the columns you keep in Round 3. Leave all unticked to use the raw columns.")
    eng = st.multiselect("Engineered features", list(FE.OPTIONS), format_func=lambda k: FE.OPTIONS[k][0],
                         key="r2_eng", disabled=locked, placeholder="None: use the raw columns")
    with st.expander("What each engineered feature does", icon=":material/construction:"):
        st.markdown("\n".join(f"- **{FE.OPTIONS[k][0]}** → new column `{FE.OPTIONS[k][1]}`. {why}" for k, why in [
            ("blank_count", "Rater A caps any company that leaves a core KPI blank, so silence is a signal."),
            ("sector_relative", "Rater A judges intensity against the sector's median: cement and IT on one scale."),
            ("log_ghg", "Squeezes a very skewed KPI. Useful for your eyes; a tree only uses the order of values.")]))
    if not U.lock_button("r2", {"missing": choice, "engineered": list(eng)}, disabled=choice is None):
        return
    d = s.decisions
    rows = [{"Option": OPTIONS[o], "RMSE": U.run({"missing": o, "depth": 6, "min_leaf": 1,
                                                  "engineered": d.get("engineered", []),
                                                  "features": U.clean_features()}).metrics("valid")["rmse"]}
            for o in OPTIONS]
    st.plotly_chart(charts.rmse_bars(rows, "Validation error with a standard depth-6 tree",
                                     OPTIONS[d["missing"]]), width="stretch")
    U.points(scoring.r2_missing(d["missing"]))
    blank = this[C.MISSING_COLS].isna().any(axis=1)
    full = U.run({"missing": "median_flag", "features": U.clean_features()})
    dropped = len(full.train) - len(U.run({"missing": "drop", "features": U.clean_features()}).train)
    U.debrief(D.R2.format(blank_mean=this.loc[blank, C.TARGET].mean(),
                          report_mean=this.loc[~blank, C.TARGET].mean(), dropped=dropped))
    engineering_results(d)
    U.show_code(S.r2(d["missing"], d.get("engineered", ())))
    U.next_button()


def engineering_results(d):
    st.subheader("Did feature engineering help?")
    base = {"missing": d["missing"], "min_leaf": 1, "features": U.clean_features()}
    combos = [("Raw columns only", [])] + [(FE.OPTIONS[k][0], [k]) for k in FE.OPTIONS]
    if len(d.get("engineered") or []) > 1:
        combos.append(("Your combination", list(d["engineered"])))
    rows = []
    for name, eng in combos:
        curve = U.depth_curve({**base, "engineered": eng})
        best = curve.loc[curve["val_rmse"].idxmin()]
        rows.append({"Features": name + (" (yours)" if list(eng) == list(d.get("engineered") or []) else ""),
                     "Validation RMSE, depth 6": round(float(curve.loc[curve["depth"] == 6, "val_rmse"].iloc[0]), 2),
                     "Best depth": int(best["depth"]), "Validation RMSE, best depth": round(float(best["val_rmse"]), 2)})
    tab = pd.DataFrame(rows)
    fmt = st.column_config.NumberColumn(format="%.2f")
    st.dataframe(tab, hide_index=True, width="stretch",
                 column_config={"Validation RMSE, depth 6": fmt, "Validation RMSE, best depth": fmt})
    st.caption("Same missing-value choice, all columns except the one measured after the rating. RMSE is in "
               "score points; lower is better. 'Best depth' is the depth with the lowest validation error.")
    raw, cnt, rel, lg = (tab.iloc[i]["Validation RMSE, best depth"] for i in range(4))
    U.debrief(D.R2_FE.format(raw=raw, count=cnt, rel=rel, log=lg), part="_fe")
