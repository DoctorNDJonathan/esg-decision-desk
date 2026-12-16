import numpy as np
import pandas as pd
import streamlit as st

import config as C
from content import code_snippets as S, data_dictionary as DD, debriefs as D, real_brsr as RB
from engine import raters as R, scoring
from rounds import charts, common as U


@st.cache_data
def _fishbone():
    w = R.A_WEIGHTS
    note = ("Rater A's pillar weights by sector (E · S · G): heavy industry "
            + " · ".join(f"{x:.0%}" for x in w["heavy"]) + "; banks and IT "
            + " · ".join(f"{x:.0%}" for x in w["light"]) + "; other sectors "
            + " · ".join(f"{x:.0%}" for x in w["other"]) + ". Context columns (not causes): "
            + ", ".join(DD.CONTEXT) + ".")
    return charts.fishbone_html(DD.BONES, note)


def render(s):
    U.header(1, "Understand the data",
             "Start with the problem, then the data. The fishbone below sorts every BRSR Core column into the "
             "**E, S and G causes** of the **effect** you will predict: Rater A's ESG score. Then you have time "
             "for **three charts** before the morning meeting. Which three would you look at?")
    this, _ = U.load()
    st.subheader("Cause and effect: an Ishikawa (fishbone) diagram")
    st.html(_fishbone())
    st.caption("Each bone is a group of causes under one pillar; the arrow points to the effect. "
               "Use it to ask *which causes could move the score, and for which sectors?* "
               "*References:* Ishikawa (1986), *Guide to Quality Control*, 2nd ed., Asian Productivity "
               "Organization; [ASQ: Fishbone diagram](https://asq.org/quality-resources/fishbone).")
    real_filings(this)
    locked = U.is_locked("r1")
    U.locked_note("r1")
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
    explore(this)
    U.next_button()


def explore(this):
    """Exploratory data analysis on any column: univariate, bivariate and a correlation heatmap."""
    st.subheader("Explore every feature")
    st.markdown("Now look at any column yourself (Tukey, 1977): its own spread (**univariate**), how it moves "
                "with the score (**bivariate**), and how all columns move together (**correlation heatmap**).")
    feats = U.all_features()
    t1, t2, t3 = st.tabs(["Univariate", "Bivariate", "Correlation heatmap"])
    with t1:
        col = st.selectbox("Column", feats, index=feats.index("Renewable_Energy_Pct"), key="eda_uni")
        st.plotly_chart(charts.univariate(this, col), width="stretch", key="eda_uni_chart")
        x = this[col]
        if pd.api.types.is_numeric_dtype(x):
            stats = {"Companies": len(x), "Left blank": f"{x.isna().mean():.1%}", "Mean": f"{x.mean():,.2f}",
                     "Median": f"{x.median():,.2f}", "SD": f"{x.std():,.2f}", "Skew": f"{x.skew():.2f}"}
            st.dataframe(pd.DataFrame([stats]), hide_index=True, width="stretch")
            if abs(x.skew()) > 2:
                st.caption("Strongly skewed: a few companies have very large values. A tree only uses the order "
                           "of values, so it is not thrown by this; a log scale helps your eyes, not the tree.")
    with t2:
        c1, c2, c3 = st.columns([3, 1, 1])
        col = c1.selectbox("Column", feats, index=feats.index("GHG_Intensity"), key="eda_bi")
        num = pd.api.types.is_numeric_dtype(this[col])
        by = c2.toggle("Colour by sector", True, key="eda_bi_sector", disabled=not num)
        logx = c3.toggle("Log scale", col.endswith(("Intensity", "tCO2e", "_GJ", "_KL", "_MT")), key="eda_bi_log",
                         disabled=not num)
        st.plotly_chart(charts.bivariate(this, col, by, logx and num and (this[col] > 0).all()), width="stretch",
                        key="eda_bi_chart")
        if num:
            rho = this[[col, C.TARGET]].corr(method="spearman").iloc[0, 1]
            within = np.average([g[[col, C.TARGET]].corr(method="spearman").iloc[0, 1] for _, g in
                                 this.groupby("Sector")], weights=this.groupby("Sector").size())
            st.markdown(f"Spearman rank correlation with the score: **{rho:+.2f}** across all companies, "
                        f"**{within:+.2f}** on average within a sector. A big gap means sector is doing the work.")
    with t3:
        m = charts.corr_matrix(this, feats)
        st.plotly_chart(charts.corr_heatmap(m, "Spearman correlation: every numeric column and the score"),
                        width="stretch", key="eda_heat")
        st.caption("Columns are ordered by how strongly they move with the score (first row). Teal = move "
                   "together, orange = move in opposite directions, grey = unrelated. Rank (Spearman) "
                   "correlation is used because many KPIs are skewed. Correlation is not causation, and a "
                   "column that tracks the score *too* closely deserves a question about when it was measured. "
                   "*References:* Friendly (2002), *The American Statistician* 56(4), 316–324; "
                   "Tukey (1977), *Exploratory Data Analysis*, Addison-Wesley.")


def real_filings(this):
    """Real BRSR figures for five listed companies, with links to each filing (not used for training)."""
    with st.expander("Real companies: what actual BRSR filings report", icon=":material/fact_check:"):
        st.markdown("The 600 companies you model are **fictional**. To see how they compare with the real world, "
                    "here are figures copied from five real **BRSR filings** (SEBI's mandatory report for the top "
                    "1,000 listed companies). Blank = not found in the filing, so not guessed.")
        st.dataframe(RB.table(), hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="localized") for c in
                                    ("Scope 1 (tCO2e)", "Scope 2 (tCO2e)", "Energy (GJ)", "Water consumed (KL)")})
        st.markdown("**Where would they sit in this simulator?** Percentile = share of fictional companies in "
                    "the same sector with a lower value.")
        st.dataframe(RB.compare(this), hide_index=True, width="stretch")
        st.caption("Note: Hindustan Unilever's renewable share (95.8%) is above anything in this year's fictional "
                   "data (at most 60%). A tree cannot predict beyond the range it was trained on; you will meet "
                   "this again in Round 6.")
        st.markdown("**Sources (company filings):**\n" + RB.sources_md())
        st.caption("Percentages are computed from the two reported figures (renewable GJ ÷ total GJ; women ÷ all "
                   "permanent employees). *Reference:* [SEBI BRSR circular, 10 May 2021]"
                   "(https://www.sebi.gov.in/legal/circulars/may-2021/business-responsibility-and-sustainability-"
                   "reporting-by-listed-entities_50096.html).")
