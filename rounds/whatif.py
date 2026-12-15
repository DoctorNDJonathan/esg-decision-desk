import pandas as pd
import streamlit as st

import config as C
from content import debriefs as D
from engine import rules
from rounds import common as U

SLIDERS = ["Renewable_Energy_Pct", "LTIFR", "Water_Intensity", "Women_Workforce_Pct", "Female_Wages_Pct",
           "Independent_Directors_Pct", "Related_Party_Share_Pct", "Controversies", "Fatalities",
           "Customer_Data_Breach_Pct", "Days_Payable", "Waste_Recycled_Pct"]


def render(s):
    d = s.decisions
    U.header(7, "What would it take?",
             "A company asks the fund: *what would we need to change to make your shortlist?* "
             "Pick a next-year filer and move its KPIs.")
    if d.get("model") != "tree":
        st.info("The what-if screen needs a decision tree. Start again and choose a tree in Round 4.")
        return
    r = U.run(d)
    nxt = r.nxt
    cid = st.selectbox("Company", nxt[C.ID_COL], key="wi_company")
    row = nxt.loc[nxt[C.ID_COL] == cid, r.features].copy()
    st.caption(f"Sector: {nxt.loc[nxt[C.ID_COL] == cid, 'Sector'].iloc[0]} · "
               f"actual Rater A score: {nxt.loc[nxt[C.ID_COL] == cid, C.TARGET].iloc[0]:.1f}")
    base = rules.path(r.model, row.copy())
    num = [c for c in r.features if pd.api.types.is_numeric_dtype(r.train[c])]
    used = [c for c in num if rules.split_points(r.model, c)]               # every KPI your tree splits on
    splits = {c: rules.split_points(r.model, c) for c in dict.fromkeys(used + [c for c in SLIDERS if c in num])}
    blank_gate = {c for c in splits if pd.isna(row[c].iloc[0])
                  and rules.split_points(r.model, f"missingindicator_{c}")}   # disclosing it can move the score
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
    m1, m2 = st.columns(2)
    m1.metric("Predicted score (as-is)", f"{base['score']:.1f}",
              help="Your tree's prediction for the company's KPIs as filed.")
    change = p["score"] - base["score"]
    m2.metric("Predicted score (what-if)", f"{p['score']:.1f}",
              delta=f"{change:+.1f} vs as-is" if abs(change) > 1e-9 else None,
              help="Your tree's prediction with the slider values. Updates as you move the sliders.")
    if p["score"] >= d["cutoff"]:
        st.success(f"On the shortlist (your cut-off is {d['cutoff']}).")
    else:
        st.warning(f"Not on the shortlist (your cut-off is {d['cutoff']}).")
    st.markdown("**Path through your tree**")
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
    if st.button("Back to my scorecard", key="wi_back"):
        s.round = 6
        st.rerun()
