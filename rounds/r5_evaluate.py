import pandas as pd
import streamlit as st

import config as C
from content import code_snippets as S, debriefs as D
from engine import rules, scoring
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
    U.locked_note("r5")
    locked = U.is_locked("r5")
    s.setdefault("r5_cut", C.CUTOFF)
    cut = st.slider("Shortlist companies whose predicted score is at least", 45, 75, key="r5_cut",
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
    U.points(scoring.r5_cutoff(d["cutoff"], d.get("mandate", C.CUTOFF)))
    worst, best = tab["rmse"].idxmax(), tab["rmse"].idxmin()
    U.debrief(D.R5.format(rmse=m["rmse"], wi=m["wrongly_included"], we=m["wrongly_excluded"],
                          worst_rmse=tab.loc[worst, "rmse"], worst_sector=worst, best_rmse=tab.loc[best, "rmse"]))
    wrong_decisions(r, d)
    U.next_button()


def wrong_decisions(r, d):
    """For each wrongly included or excluded validation company: the rules the tree followed, and the
    changes (to the company's KPIs, or to the tree's settings) that would have put it right."""
    st.subheader("Where your tree got the decision wrong, and what would change it")
    f = r.frame("valid")
    f = f[f["In_by_model"] != f["In_by_rater_a"]].copy()
    if f.empty:
        st.success("Every validation company is on the correct side of the cut-off.")
        return
    f["Outcome"] = f["In_by_model"].map({True: "Wrongly included", False: "Wrongly excluded"})
    f["Gap to cut-off"] = (f["Predicted"] - d["cutoff"]).abs()
    f = f.sort_values("Gap to cut-off")
    st.dataframe(f[[C.ID_COL, "Sector", "Outcome", C.TARGET, "Predicted", "Gap to cut-off"]]
                 .rename(columns={C.TARGET: "Actual (Rater A)"}).round(1),
                 hide_index=True, width="stretch", height=min(400, 36 * (len(f) + 1)))
    cid = st.selectbox("Open a wrong decision", f[C.ID_COL], key="r5_wrong",
                       format_func=lambda c: f"{c} · {f.set_index(C.ID_COL).loc[c, 'Outcome'].lower()}")
    one = f.set_index(C.ID_COL).loc[cid]
    company = r.valid.loc[r.valid[C.ID_COL] == cid, r.features]
    actual, pred, mandate = float(one[C.TARGET]), float(one["Predicted"]), C.CUTOFF
    p = rules.path(r.model, company)
    a, b = st.columns(2)
    with a:
        st.markdown("**1. Why the tree scored it this way**")
        st.markdown(rules.path_summary(r.model, company))
        lines = []
        for i, step in enumerate(p["steps"]):
            raw = company[step["feature"]].iloc[0] if step["feature"] in company else None
            shown = ("blank" if raw is not None and pd.isna(raw) else
                     (f"{raw:,.3g}" if isinstance(raw, (int, float)) else str(raw)) if raw is not None else None)
            lines.append(f"{i + 1}. {step['test']}" + (f"  *(this company: {shown})*" if shown else ""))
        with st.expander("Each question the tree asked"):
            st.markdown("\n".join(lines))
        st.markdown(f"→ leaf of **{p['companies']} training companies**, average **{p['score']:.1f}** "
                    f"(their scores spread ± {p['spread']:.1f}).")
        if one["In_by_model"]:
            st.error(f"Predicted **{pred:.1f}** ≥ your cut-off {d['cutoff']}, so it was shortlisted. "
                     f"Rater A gave **{actual:.1f}**, below the mandate of {mandate}.", icon=":material/close:")
        else:
            st.warning(f"Predicted **{pred:.1f}** < your cut-off {d['cutoff']}, so it was left out. "
                       f"Rater A gave **{actual:.1f}**, which meets the mandate of {mandate}.",
                       icon=":material/close:")
    with b:
        st.markdown("**2. The smallest KPI change that flips this decision**")
        num = [c for c in r.features if pd.api.types.is_numeric_dtype(r.train[c]) and c != C.LEAK_COL]
        cf = rules.counterfactuals(r.model, company, d["cutoff"], r.train[num].std().to_dict(),
                                   r.train[num].median().to_dict(), allowed=num)
        if cf["changes"]:
            st.dataframe(pd.DataFrame([{"KPI": c["kpi"],
                                        "From": "blank" if c["disclose"] else round(c["from"], 3),
                                        "To": round(c["to"], 3), "New prediction": round(c["new_score"], 1),
                                        "Size (SD)": round(c["cost_sd"], 2)} for c in cf["changes"]]),
                         hide_index=True, width="stretch")
            st.caption("The decision hinged on these splits. A small 'Size' means the company sat right next "
                       "to one of the tree's thresholds: the rule is too coarse here, not the company wrong.")
        else:
            st.info("No single KPI change crosses your cut-off: the leaf average is far from it.")
        st.markdown("**3. Tree settings that would have got it right**")
        runs = {k: U.run({**d, "depth": k}).model for k in range(2, 11)}
        fx = rules.model_fixes(runs, company, actual, mandate, d["cutoff"])
        ok = fx[fx["right"]]["depth"].tolist()
        st.markdown((f"With your other settings, depth **{', '.join(map(str, ok))}** would have put it on the "
                     f"right side (yours: {d['depth']})." if ok else
                     "No depth from 2 to 10 puts it on the right side with your other settings.")
                    + (f" A cut-off of **{int(pred) + 1}** would have left it out." if one["In_by_model"] else
                       f" A cut-off of **{int(pred)}** would have included it."))
        st.caption("But each fix moves other companies too: judge a change on all validation companies, "
                   "never on one.")
    st.caption("*References:* Wachter, Mittelstadt & Russell (2018), *Harvard Journal of Law & Technology* 31(2); "
               "Rudin (2019), *Nature Machine Intelligence* 1, 206–215.")
