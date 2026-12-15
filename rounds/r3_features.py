import pandas as pd
import streamlit as st
from sklearn.tree import DecisionTreeRegressor

import config as C
from content import code_snippets as S, data_dictionary as DD, debriefs as D
from engine import data, features as FE
from rounds import charts, common as U


@st.cache_data
def signal():
    """R² of a 2-level tree on each column alone (training rows), a quick univariate screen."""
    tr, _ = data.validation_split(U.load()[0])
    out = {}
    for f in U.all_features():
        x = tr[[f]]
        if pd.api.types.is_numeric_dtype(x[f]):
            x = x.fillna(x[f].median())
        else:
            x = pd.get_dummies(x[f].astype(str))
        out[f] = DecisionTreeRegressor(max_depth=2, random_state=C.SEED).fit(x, tr[C.TARGET]).score(x, tr[C.TARGET])
    return pd.Series(out, name="r2").rename_axis("feature").sort_values()


def render(s):
    U.header(3, "Choose the features",
             f"This year's file has **{len(U.all_features())} input columns**. The chart shows how much of the "
             "score each one explains on its own. Untick any column you don't want the model to use.")
    U.locked_note("r3")
    with st.expander("Data dictionary: what each column means", expanded=False):
        st.caption("Values are fictional. Definitions follow the public frameworks linked in each row.")
        st.markdown(DD.table(U.all_features()))
    with st.expander("Why these features? The evidence", expanded=True, icon=":material/menu_book:"):
        st.markdown("Each BRSR Core column is in the file because research links it to how ESG ratings are "
                    "built or to how investors use them. Check each claim at its source.")
        st.markdown(DD.citations_md())
    st.plotly_chart(charts.signal_bars(signal()), width="stretch")
    for x in U.active_shocks():
        if x["kind"] == "ban":
            st.warning(f"Shock: `{x['column']}` will be blank for next year's filers. A model that leans on it "
                       "will be guessing in Round 6.", icon=":material/campaign:")
    locked = U.is_locked("r3")
    s.setdefault("r3_feats", U.all_features())
    feats = st.multiselect("Columns the model may use", U.all_features(), key="r3_feats", disabled=locked)
    eng = s.decisions.get("engineered") or []
    if eng:
        st.caption("Engineered in Round 2 and added automatically: "
                   + "; ".join(f"`{FE.OPTIONS[k][1]}`" for k in eng) + ". Each needs the columns it is built from.")
    heatmap(feats)
    if not U.lock_button("r3", {"features": feats}, disabled=len(feats) == 0):
        return
    f = s.decisions["features"]
    U.show_code(S.r3(f))
    st.success(D.R3_LOCKED.format(n=len(f)))
    st.caption("Points for this round are revealed in Round 6.")
    U.next_button()


def heatmap(feats):
    st.subheader("Correlation heatmap of the columns you kept")
    this = U.load()[0]
    m = charts.corr_matrix(this, feats)
    if len(m) < 3:
        st.info("Keep at least two numeric columns to see a heatmap.")
        return
    st.plotly_chart(charts.corr_heatmap(m, f"Spearman correlation: {len(m) - 1} numeric columns you kept and "
                                           "the score"), width="stretch", key="r3_heat")
    pairs = charts.redundant_pairs(m)
    st.markdown(f"**{len(pairs)} pairs** of kept columns move together closely (|ρ| ≥ 0.7). A tree will use "
                "one and ignore the other, so a pair adds little except clutter. Columns that track the score "
                "almost perfectly are worth a second look: *when* was that number measured?")
    if len(pairs):
        with st.expander("See the closely related pairs"):
            st.dataframe(pairs, hide_index=True, width="stretch")
    st.caption("*References:* Guyon & Elisseeff (2003), *JMLR* 3, 1157–1182; Friendly (2002), "
               "*The American Statistician* 56(4), 316–324.")
