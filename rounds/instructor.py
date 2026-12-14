"""Instructor desk: open a class, watch progress, announce and withdraw shocks."""
import time

import pandas as pd
import streamlit as st

import config as C
from engine import data, scoring, shocks as SH
from rounds import classroom as CR, common as U

REFERENCE = {"missing": "median_flag", "model": "tree", "depth": 6, "min_leaf": 1}


def _pick_class(s):
    st.header("Instructor desk")
    st.caption("Classes are held in the app's memory and end when the app restarts or sleeps.")
    a, b = st.columns(2)
    with a.form("new_class"):
        title = st.text_input("New class name", placeholder="BANA Module 5, Section A", key="new_title")
        if st.form_submit_button("Open a new class", type="primary"):
            s.class_code = CR.create_class(title)
            st.rerun()
    running = CR.classes()
    if running:
        pick = b.selectbox("Or return to a running class", list(running),
                           format_func=lambda c: f"{c} · {running[c]}", key="pick_class")
        if b.button("Open", key="open_class"):
            s.class_code = pick
            st.rerun()


def _params(kind):
    _, _, default = SH.KINDS[kind]
    p = {}
    if "cutoff" in default:
        p["cutoff"] = st.slider("New mandate cut-off", 50, 80, default["cutoff"], key="sh_cutoff")
    if "column" in default:
        p["column"] = st.selectbox("Column withdrawn", data.all_features(),
                                   index=data.all_features().index(default["column"]), key="sh_column")
    if "sector" in default:
        p["sector"] = st.selectbox("Sector", SH.SECTORS, index=SH.SECTORS.index(default["sector"]), key="sh_sector")
    if "pct" in default:
        lo, hi = (-50, 100) if kind == "restate" else (5, 100)
        label = "Restatement (%)" if kind == "restate" else "Share of companies hit (%)"
        p["pct"] = st.slider(label, lo, hi, default["pct"], step=5, key="sh_pct")
    return p


def _impact(shock_list):
    """Reference model (clean features, median + flag, depth-6 tree): next-year accuracy without and with."""
    ref = {**REFERENCE, "features": data.clean_features(), "cutoff": C.CUTOFF}
    base = U._run(U._key(ref), C.CUTOFF, ())
    now = U._run(U._key(ref), C.CUTOFF, SH.key(CR.strip(shock_list)))
    acc = lambda r: scoring.shortlist_accuracy(r.nxt[C.TARGET], r.next_p, C.CUTOFF, r.decisions["mandate"])
    return acc(base), acc(now), base.metrics("next")["rmse"], now.metrics("next")["rmse"]


@st.fragment(run_every=10)
def _roster(code):
    cl = CR.get(code)
    if not cl:
        return
    rows = [{"Student": n, "Round": v.get("round", 0), "Shortlist accuracy": v.get("accuracy"),
             "Decision quality": v.get("quality"), "Last active (min ago)": round((time.time() - v["seen"]) / 60)}
            for n, v in cl["students"].items()]
    st.subheader(f"Students ({len(rows)})")
    if rows:
        st.dataframe(pd.DataFrame(rows).sort_values("Round", ascending=False), hide_index=True, width="stretch",
                     column_config={"Shortlist accuracy": st.column_config.NumberColumn(format="percent")})
    else:
        st.info(f"No one has joined yet. Students choose **Student** on the sign-in screen and enter **{code}**.")
    st.caption("Refreshes every 10 seconds.")


def render(s):
    if not s.get("class_code") or CR.get(s.class_code) is None:
        s.class_code = None
        return _pick_class(s)
    code = s.class_code
    cl = CR.get(code)
    st.caption("INSTRUCTOR DESK")
    st.header(cl["title"])
    st.markdown(f"Class code: **`{code}`**. Students enter it on the sign-in screen.")
    _roster(code)

    st.subheader("Announce a shock")
    st.markdown("A shock is news that lands mid-class. It changes **next year's filers** or the fund's mandate, "
                "so it shows up when students deploy in Round 6. Students see it as soon as it is announced, "
                "and can still change any round they have not locked.")
    kind = st.selectbox("Shock", list(SH.KINDS), format_func=lambda k: SH.KINDS[k][0], key="sh_kind")
    shock = {"kind": kind, **_params(kind)}
    st.info(SH.describe(shock)[1])
    if st.button("Announce to the class", type="primary", key="sh_add"):
        CR.add_shock(code, shock)
        st.toast("Announced.")
        st.rerun()

    current = CR.shocks(code)
    st.subheader(f"Announced shocks ({len(current)})")
    for sh in current:
        a, b = st.columns([6, 1])
        title, text = SH.describe(sh)
        a.markdown(f"**{title}.** {text}")
        if b.button("Withdraw", key=f"sh_del_{sh['id']}"):
            CR.withdraw_shock(code, sh["id"])
            st.rerun()
    if current:
        a0, a1, r0, r1 = _impact(current)
        st.markdown("**Effect on a reference model** (clean features, median + flag, depth-6 tree, cut-off 60):")
        c = st.columns(2)
        c[0].metric("Next-year shortlist accuracy", f"{a1:.1%}", f"{(a1 - a0) * 100:+.1f} points vs no shocks")
        c[1].metric("Next-year RMSE", f"{r1:.2f}", f"{r1 - r0:+.2f} vs no shocks", delta_color="inverse")

    st.divider()
    if st.button("Leave this class (it keeps running)", key="leave_class"):
        s.class_code = None
        st.rerun()
