import pandas as pd
import streamlit as st

import config as C
from content import code_snippets as S, debriefs as D
from engine import notebook, rules, scoring, shocks as SH
from rounds import charts, common as U

SLIDES = {"shortlist_errors": "A. Next year's shortlist, with wrongly included and excluded companies",
          "rater_overlap": "B. Rater A vs Rater B: how many companies both would shortlist",
          "rules_depth3": "C. What the tree says, in plain words (executive summary)",
          "rmse_by_depth": "D. Error by tree depth"}


def render(s):
    d = s.decisions
    _, nxt = U.load()
    U.header(6, "Deploy on next year's filers",
             f"**{len(nxt)} new filers** have published their BRSR. Your model scores them and the fund "
             f"shortlists every company predicted at **{d['cutoff']} or more**. Rater A has now scored them too.")
    r = U.run(d)
    v, n = r.metrics("valid", d["cutoff"]), r.metrics("next", d["cutoff"])
    mandate = r.decisions["mandate"]
    acc = scoring.shortlist_accuracy(r.nxt[C.TARGET], r.next_p, d["cutoff"], mandate)
    calm = U.run(d, shocked=False) if U.active_shocks() else r
    n0 = calm.metrics("next", d["cutoff"])
    acc0 = scoring.shortlist_accuracy(calm.nxt[C.TARGET], calm.next_p, d["cutoff"])
    c = st.columns(4)
    U.metric(c[0], "Next-year RMSE", f"{n['rmse']:.2f}", f"{n0['rmse']:.2f}",
             f"{n['rmse'] - v['rmse']:+.2f} vs validation", delta_color="inverse")
    U.metric(c[1], "Next-year R²", f"{n['r2']:.3f}", f"{n0['r2']:.3f}", f"{n['r2'] - v['r2']:+.3f} vs validation")
    U.metric(c[2], "Shortlist accuracy", f"{acc:.1%}", f"{acc0:.1%}")
    U.metric(c[3], "Shortlisted by your model", n["shortlisted"], n0["shortlisted"])
    if U.active_shocks():
        with st.container(border=True):
            st.markdown(f":material/campaign: **This year's shocks ({len(U.active_shocks())})**: "
                        + "; ".join(SH.describe(x)[0] for x in U.active_shocks()) + ".")
            st.markdown(f"Without them, your shortlist accuracy would have been **{acc0:.1%}**; with them it is "
                        f"**{acc:.1%}** ({(acc - acc0) * 100:+.1f} points)."
                        + (f" Next-year RMSE moved from {calm.metrics('next')['rmse']:.2f} to {n['rmse']:.2f}."
                           if abs(calm.metrics('next')['rmse'] - n['rmse']) >= 0.005 else "")
                        + (f" Eligibility is now Rater A ≥ **{mandate}**, not {C.CUTOFF}." if mandate != C.CUTOFF else ""))
            st.caption("A model is fitted to the world as it was. Regulation, restatements and disclosure gaps "
                       "change the world it is used in (dataset shift).")
    if C.LEAK_COL in d["features"]:
        st.error(D.R6_LEAK.format(val_r2=v["r2"], next_r2=n["r2"], acc=acc), icon=":material/warning:")
    else:
        st.success(D.R6_CLEAN.format(val_r2=v["r2"], next_r2=n["r2"]))

    ex, ov = r.extrapolation(), r.rater_overlap()
    c1, c2 = st.columns([3, 2])
    c1.plotly_chart(charts.extrapolation(r.frame("next")), width="stretch")
    c2.plotly_chart(charts.overlap_bars(ov), width="stretch")
    note = ""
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
    with a.container(border=True, key="exec_rules_r6"):
        st.markdown("\n".join(f"- {x}" for x in rules.summary(r.model, cutoff=d["cutoff"])))
    b.markdown(f"**{SLIDES['rmse_by_depth']}**")
    b.plotly_chart(charts.depth_curve(curve), width="stretch", key="slide_d")
    U.locked_note("r6")
    locked = U.is_locked("r6")
    pick = st.radio("Your slide", list(SLIDES), format_func=SLIDES.get, key="r6_pick", disabled=locked, index=None)
    if not U.lock_button("r6", {"slide": pick}, disabled=pick is None, label="Lock and see my scorecard"):
        return

    st.divider()
    st.header("Your scorecard")
    parts, total = scoring.total(d, r.metrics("valid")["rmse"], curve["val_rmse"].min())
    record_version(s, d, parts, total, acc, v["rmse"], n["rmse"])
    if s.get("role") == "student":
        from rounds import classroom as CR
        top = best_version(s.versions)
        CR.report(s.class_code, s.student, round=6, accuracy=top["Shortlist accuracy"],
                  quality=top["Decision quality"], attempts=len(s.versions))
    a, b = st.columns(2)
    U.metric(a, "Shortlist accuracy", f"{acc:.1%}", f"{acc0:.1%}",
             help=f"Share of next year's filers on the correct side of {mandate}")
    b.metric("Decision quality", f"{total} / 12")
    st.dataframe(pd.DataFrame({"Round": list(parts), "Points (of 2)": list(parts.values())})
                 .set_index("Round").T, width="stretch")
    versions(s)
    if s.get("role") == "student":
        from rounds import leaderboard
        rank, n_done = leaderboard.rank_of(s.class_code, s.student)
        st.subheader(f"Class leaderboard: you are {rank} of {n_done} finished" if rank else "Class leaderboard")
        leaderboard.show(s.class_code, s.student)
    st.markdown("**Discuss:** where did your process and your accuracy disagree? Which single decision "
                "moved the shortlist most?")
    st.download_button("Download my decision notebook (.ipynb)", notebook.build(d), "my_esg_decisions.ipynb",
                       mime="application/x-ipynb+json", type="primary", icon=":material/download:")
    st.caption("Open it in Google Colab (File → Upload notebook). Fill in the 'Why' lines before class.")
    if s.get("role") == "solo":
        _practise_shock(s)
    st.button("Try the what-if screen", key="to_whatif", on_click=U.go, args=(7,))


def _summary(d):
    eng = ", ".join(d.get("engineered") or []) or "none"
    return {"Missing values": d["missing"], "Engineered": eng,
            "Columns kept": len(d["features"]) - (C.LEAK_COL in d["features"]),
            "Post-rating column kept": "yes" if C.LEAK_COL in d["features"] else "no",
            "Depth": d["depth"], "Min leaf": d["min_leaf"], "Cut-off": d["cutoff"], "Slide": d["slide"]}


def record_version(s, d, parts, total, acc, val_rmse, next_rmse):
    """One saved version per attempt: the decisions and both scores."""
    s.setdefault("versions", [])
    att = s.get("attempt", 1)
    row = {"Attempt": att, **_summary(d), "Validation RMSE": round(val_rmse, 2), "Next-year RMSE": round(next_rmse, 2),
           "Shortlist accuracy": acc, "Decision quality": total, **{f"{k} pts": v for k, v in parts.items()}}
    s.versions = [x for x in s.versions if x["Attempt"] != att] + [row]


def best_version(vs):
    return max(vs, key=lambda x: (x["Decision quality"], x["Shortlist accuracy"]))


def versions(s):
    """Version control across attempts: compare scores and see what changed."""
    vs = sorted(s.get("versions", []), key=lambda x: x["Attempt"])
    att, left = s.get("attempt", 1), U.MAX_ATTEMPTS - s.get("attempt", 1)
    st.subheader(f"Your versions ({len(vs)} of {U.MAX_ATTEMPTS} attempts)")
    tab = pd.DataFrame(vs).set_index("Attempt")
    st.dataframe(tab, width="stretch",
                 column_config={"Shortlist accuracy": st.column_config.NumberColumn(format="percent"),
                                "Decision quality": st.column_config.NumberColumn(format="%d / 12")})
    if len(vs) > 1:
        prev, cur = vs[-2], vs[-1]
        changed = [k for k in _summary_keys() if prev[k] != cur[k]]
        c = st.columns(3)
        c[0].metric("Decision quality", f"{cur['Decision quality']} / 12",
                    f"{cur['Decision quality'] - prev['Decision quality']:+d} vs attempt {prev['Attempt']}")
        c[1].metric("Shortlist accuracy", f"{cur['Shortlist accuracy']:.1%}",
                    f"{(cur['Shortlist accuracy'] - prev['Shortlist accuracy']) * 100:+.1f} pts")
        c[2].metric("Validation RMSE", f"{cur['Validation RMSE']:.2f}",
                    f"{cur['Validation RMSE'] - prev['Validation RMSE']:+.2f}", delta_color="inverse")
        st.markdown("**What you changed:** " + ("; ".join(f"{k} {prev[k]} → {cur[k]}" for k in changed)
                                                 if changed else "nothing"))
    top = best_version(vs)
    st.caption(f"Best so far: attempt {top['Attempt']} (ranked on decision quality, then accuracy)"
               + (", which the class leaderboard shows." if s.get("role") == "student" else "."))
    if left <= 0:
        st.info("You have used all three attempts.")
        return
    with st.container(border=True):
        st.markdown(f"**Improve your submission: attempt {att + 1} of {U.MAX_ATTEMPTS}.** Reopen a round; it and "
                    "every later round unlock, and earlier rounds keep their decisions.")
        st.caption("Careful: you have now seen next year's results. Changes made to chase them are tuned on the "
                   "test set, so the next-year score flatters you (Cawley & Talbot, 2010, *JMLR* 11, 2079–2107). "
                   "Justify each change with what you learned in Rounds 1–5.")
        r = st.selectbox("Reopen from", list(range(1, 7)), format_func=lambda i: f"Round {i}: {U.ROUND_NAMES[i]}",
                         key="reopen_from")
        st.button(f"Start attempt {att + 1}", type="primary", key="new_attempt", icon=":material/restart_alt:",
                  on_click=_new_attempt, args=(r,))


def _new_attempt(r):
    s = st.session_state
    for i in range(r, 7):
        s.locked.pop(f"r{i}", None)
    s.attempt = s.get("attempt", 1) + 1
    U.go(r)


def _summary_keys():
    return ["Missing values", "Engineered", "Columns kept", "Post-rating column kept", "Depth", "Min leaf",
            "Cut-off", "Slide"]


def _practise_shock(s):
    """Practise mode: no instructor, so the student can play one shock on their own model."""
    st.subheader("Practise: what if the world changes?")
    st.markdown("In a class, your instructor announces shocks. Here you can try one on your own model and see "
                "how your shortlist holds up.")
    kind = st.selectbox("Shock", list(SH.KINDS), format_func=lambda k: SH.KINDS[k][0], key="solo_kind")
    shock = {"kind": kind, **SH.KINDS[kind][2]}
    st.caption(SH.describe(shock)[1])
    a, b = st.columns(2)
    if a.button("Apply this shock", key="solo_apply"):
        s.shocks = [shock]
        st.rerun()
    if s.get("shocks") and b.button("Clear shocks", key="solo_clear"):
        s.shocks = []
        st.rerun()
