import pandas as pd
import streamlit as st

import config as C
from content import debriefs as D
from engine import rules
from rounds import common as U

SLIDERS = ["Renewable_Energy_Pct", "LTIFR", "Water_Intensity", "Women_Workforce_Pct", "Female_Wages_Pct",
           "Independent_Directors_Pct", "Related_Party_Share_Pct", "Controversies", "Fatalities",
           "Customer_Data_Breach_Pct", "Days_Payable", "Waste_Recycled_Pct"]


STICKY = """<style>
[data-testid="stLayoutWrapper"]:has(> .st-key-wi_score) { position: sticky; top: 3.75rem; z-index: 50; }
@media (max-width: 640px) {   /* phones: keep the pinned panel short, show the live score only */
  .st-key-wi_score [data-testid="stColumn"]:nth-child(-n+2) { display: none; }
  .st-key-wi_score [data-testid="stMetricValue"] { font-size: 1.6rem; }
  .st-key-wi_score [data-testid="stAlert"] p { font-size: 0.85rem; }
  .st-key-wi_score [data-testid="stAlertContainer"] { padding: 4px 10px; }
}
.st-key-wi_score { background: #FFFDF9;
                   border: 1px solid #E3D6C1; border-radius: 10px; padding: 6px 12px;
                   box-shadow: 0 4px 12px rgba(34,27,21,0.08); }
</style>"""


def render(s):
    d = s.decisions
    U.header(7, "What would it take?",
             "A company asks the fund: *what would we need to change to make your shortlist?* "
             "Pick a next-year filer and move its KPIs. The predicted score updates as you move a slider "
             "and stays pinned at the top while you scroll.")
    r = U.run(d)
    nxt = r.nxt
    cid = st.selectbox("Company", nxt[C.ID_COL], key="wi_company")
    desk(d, cid)


@st.fragment
def desk(d, cid):
    """Sliders and the live score. A fragment: moving a slider reruns only this part of the page."""
    r = U.run(d)
    nxt = r.nxt
    calm = U.run(d, shocked=False) if U.active_shocks() else r
    row = nxt.loc[nxt[C.ID_COL] == cid, r.features].copy()
    calm_row = calm.nxt.loc[calm.nxt[C.ID_COL] == cid, r.features]
    actual = nxt.loc[nxt[C.ID_COL] == cid, C.TARGET].iloc[0]
    actual0 = calm.nxt.loc[calm.nxt[C.ID_COL] == cid, C.TARGET].iloc[0]
    st.markdown(STICKY, unsafe_allow_html=True)
    panel = st.container(key="wi_score")
    base = rules.path(r.model, row.copy())
    base0 = rules.path(r.model, calm_row.copy())
    num = [c for c in r.features if pd.api.types.is_numeric_dtype(r.train[c])]
    sector = nxt.loc[nxt[C.ID_COL] == cid, "Sector"].iloc[0]
    used = [c for c in num if rules.split_points(r.model, c, sector)]       # every KPI your tree splits on
    splits = {c: rules.split_points(r.model, c, sector) for c in dict.fromkeys(used + [c for c in SLIDERS if c in num])}
    blank_gate = {c for c in splits if pd.isna(row[c].iloc[0])
                  and (rules.split_points(r.model, f"missingindicator_{c}")
                       or (c in ("Water_Intensity", "LTIFR") and rules.split_points(r.model, "KPIs_Left_Blank")))}   # disclosing it can move the score
    use = sorted(splits, key=lambda c: not (splits[c] or c in blank_gate))          # KPIs your tree uses come first
    st.caption("A tree gives the same score to every company in a leaf, so the what-if score moves in steps: "
               "only when a slider crosses one of the tree's split points (shown under each slider). "
               "Sliders marked *not used by your tree* cannot change the score.")
    cols = st.columns(3)
    for i, c in enumerate(use):
        lo, hi = float(r.train[c].min()), float(r.train[c].max()) * (1.5 if c == "Renewable_Energy_Pct" else 1)
        cur = row[c].iloc[0]
        pts = [x for x in splits[c] if lo <= x <= max(hi, lo + 1)]
        label = c if splits[c] or c in blank_gate else f"{c} (not used by your tree)"
        val = cols[i % 3].slider(label, lo, max(hi, lo + 1), float(r.train[c].median() if pd.isna(cur) else cur),
                                 key=f"wi_{cid}_{c}")
        if c in blank_gate:
            cols[i % 3].caption("Blank in the filing: moving this slider means disclosing it.")
        if pts:
            cols[i % 3].caption("Splits at: " + ", ".join(f"{x:.3g}" for x in pts[:6]) +
                                (" …" if len(pts) > 6 else ""))
        if not (pd.isna(cur) and val == float(r.train[c].median())):
            row[c] = val
    p = rules.path(r.model, row)
    change = p["score"] - base["score"]
    with panel:
        st.caption(f"{cid} · {sector}")
        m0, m1, m2 = st.columns(3)
        U.metric(m0, "Actual Rater A score", f"{actual:.1f}", f"{actual0:.1f}",
                 help="Rater A's score for next year (after any shock).")
        U.metric(m1, "Predicted score (as-is)", f"{base['score']:.1f}", f"{base0['score']:.1f}",
                 help="Your tree's prediction for the company's KPIs as filed.")
        m2.metric("Predicted score (what-if)", f"{p['score']:.1f}",
                  delta=f"{change:+.1f} vs as-is ({base['score']:.1f})" if abs(change) > 1e-9 else None,
                  help="Your tree's prediction with the slider values. Updates as you move a slider.")
        if p["score"] >= d["cutoff"]:
            st.success(f"On the shortlist (your cut-off is {d['cutoff']}).")
        else:
            st.warning(f"Not on the shortlist (your cut-off is {d['cutoff']}).")
    st.markdown("**Why your tree gives this score**")
    st.markdown(rules.path_summary(r.model, row))
    with st.expander("Each question the tree asked"):
        st.markdown("\n".join(f"{i + 1}. {st_['test']}" for i, st_ in enumerate(p["steps"])) +
                    f"\n\n→ leaf of **{p['companies']} training companies**, score **{p['score']:.1f}**")
    kpis = [c for c in num if c != C.LEAK_COL]
    cf = rules.counterfactuals(r.model, row, d["cutoff"], r.train[kpis].std().to_dict(),
                               r.train[kpis].median().to_dict(), allowed=kpis)
    st.markdown("**Cheapest single changes that cross your cut-off**")
    if cf["changes"]:
        st.dataframe(pd.DataFrame([{"KPI": c["kpi"],
                                    "From": "blank (disclose it)" if c["disclose"] else round(c["from"], 2),
                                    "To": round(c["to"], 2), "New score": round(c["new_score"], 1),
                                    "Size of change (SD)": round(c["cost_sd"], 2)} for c in cf["changes"]]),
                     width="stretch", hide_index=True)
    else:
        st.info("No single change crosses the cut-off. The company needs several changes at once.")
    U.debrief(D.WHATIF)
